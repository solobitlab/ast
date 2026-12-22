"""
Tests for usage/report features: model/tokens/cost, stats, grep, export, handoff,
code context, prune and trash, plus the TUI (help, content search, export and handoff).
"""

import asyncio
import contextlib
import io
import json
import sys
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from aisessiontool import cli, config, features, pricing, scanner, transcript
from aisessiontool.models import Session

from tests.test_v12 import HAS_TEXTUAL, IsolatedHomeTestCase, _write_jsonl

CLAUDE_SID = "aaaaaaaa-1111-2222-3333-444444444444"
GEMINI_SID = "bbbbbbbb-5555-6666-7777-888888888888"


class FeatureFixtures(IsolatedHomeTestCase):
    def make_claude_usage_session(self, sid: str = CLAUDE_SID, branch: str = "feat/x") -> Path:
        f = self.home / ".claude" / "projects" / "-work-proj" / f"{sid}.jsonl"
        base = {"sessionId": sid, "cwd": str(self.workdir), "gitBranch": branch}
        usage = {"input_tokens": 1000, "output_tokens": 500,
                 "cache_read_input_tokens": 20000, "cache_creation_input_tokens": 3000}
        recs = [
            dict(base, type="user", timestamp="2026-12-10T10:00:00Z",
                 message={"role": "user", "content": "corrigir timeout no gateway 503"}),
            # Claude writes one line per content block, repeating the same id/usage
            dict(base, type="assistant", timestamp="2026-12-10T10:00:05Z",
                 message={"id": "msg_1", "role": "assistant", "model": "claude-opus-5-5",
                          "content": [{"type": "text", "text": "Vou editar o arquivo."}], "usage": usage}),
            dict(base, type="assistant", timestamp="2026-12-10T10:00:05Z",
                 message={"id": "msg_1", "role": "assistant", "model": "claude-opus-5-5",
                          "content": [{"type": "tool_use", "name": "Edit",
                                       "input": {"file_path": str(self.workdir / "a.py"),
                                                 "old_string": "a\nb", "new_string": "a\nb\nc\nd"}}],
                          "usage": usage}),
            dict(base, type="user", timestamp="2026-12-10T10:01:00Z",
                 message={"role": "user", "content": "agora rode os testes"}),
        ]
        _write_jsonl(f, recs)
        return f

    def make_gemini_usage_session(self, sid: str = GEMINI_SID, model: str = "gemini-3.5-flash") -> Path:
        slug = "proj"
        (self.home / ".gemini").mkdir(exist_ok=True)
        (self.home / ".gemini" / "projects.json").write_text(
            json.dumps({"projects": {str(self.workdir): slug}}), encoding="utf-8")
        f = self.home / ".gemini" / "tmp" / slug / "chats" / f"session-2026-12-11T09-00-{sid[:8]}.jsonl"
        tokens = {"input": 10000, "output": 800, "cached": 4000, "thoughts": 200, "tool": 0, "total": 11000}
        g1 = {"id": "g1", "timestamp": "2026-12-11T09:00:10Z", "type": "gemini",
              "content": "O deploy usa NFS.", "model": model, "tokens": tokens}
        _write_jsonl(f, [
            {"sessionId": sid, "startTime": "2026-12-11T09:00:00Z", "lastUpdated": "2026-12-11T09:05:00Z"},
            {"id": "u1", "timestamp": "2026-12-11T09:00:00Z", "type": "user",
             "content": [{"text": "explique o deploy do webapp"}]},
            g1,
            g1,  # Gemini CLI rewrites the same record several times
        ])
        return f

    def scan(self, **kw):
        kw.setdefault("include_hidden", True)
        return {s.session_id: s for s in scanner.scan_all_sessions(limit=1000, **kw)}

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        code = 0
        with patch.object(sys, "argv", ["ast", *argv]), patch.dict("os.environ", {"AST_NO_UPDATE": "1"}), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                cli.main()
            except SystemExit as e:
                code = e.code or 0
        return code, out.getvalue(), err.getvalue()


class TestInsights(FeatureFixtures):
    def test_claude_usage_dedup_model_branch_files(self):
        self.make_claude_usage_session()
        s = self.scan()[CLAUDE_SID]
        self.assertEqual(s.model, "claude-opus-5-5")
        self.assertEqual(s.git_branch, "feat/x")
        tk = s.tokens
        self.assertEqual(tk["input"], 1000)          # same message.id counted once
        self.assertEqual(tk["output"], 500)
        self.assertEqual(tk["cache_read"], 20000)
        self.assertEqual(tk["cache_write"], 3000)
        self.assertEqual(s.total_tokens, 24500)
        self.assertEqual(s.files_touched, [str(self.workdir / "a.py")])
        self.assertEqual((s.lines_added, s.lines_removed), (4, 2))

    def test_gemini_usage_dedup_and_cached_split(self):
        self.make_gemini_usage_session()
        s = self.scan()[GEMINI_SID]
        self.assertEqual(s.model, "gemini-3.5-flash")
        tk = s.tokens
        self.assertEqual(tk["input"], 6000)          # input - cached
        self.assertEqual(tk["cache_read"], 4000)
        self.assertEqual(tk["output"], 800)
        self.assertEqual(tk["reasoning"], 200)

    def test_insights_survive_cache(self):
        self.make_claude_usage_session()
        self.scan()
        s = self.scan()[CLAUDE_SID]                  # 2ª varredura vem do cache
        self.assertEqual(s.total_tokens, 24500)
        self.assertEqual(s.model, "claude-opus-5-5")


class TestPricing(FeatureFixtures):
    def test_opus_cost(self):
        self.make_claude_usage_session()
        cost, complete = pricing.session_cost(self.scan()[CLAUDE_SID])
        # 1000*4 + 500*20 + 20000*0.20 + 3000*(4*1.25) = 33000 / 1e6
        self.assertTrue(complete)
        self.assertAlmostEqual(cost, 0.033, places=6)

    def test_unknown_model_has_no_price(self):
        self.make_gemini_usage_session(model="gemini-9-ultra")
        cost, complete = pricing.session_cost(self.scan()[GEMINI_SID])
        self.assertIsNone(cost)
        self.assertEqual(pricing.fmt_cost(cost, complete), "sem preço")

    def test_custom_price_from_settings(self):
        config.save_settings({"pricing": {"gemini-9-ultra": {"input": 1.0, "output": 2.0, "cache_read": 0.5}}})
        self.make_gemini_usage_session(model="gemini-9-ultra")
        cost, complete = pricing.session_cost(self.scan()[GEMINI_SID])
        # 6000*1 + 4000*0.5 + (800+200)*2 = 10000 / 1e6
        self.assertTrue(complete)
        self.assertAlmostEqual(cost, 0.01, places=6)

    def test_longest_prefix_wins(self):
        prices = {"claude-opus": {"input": 1, "output": 1}, "claude-opus-5-5": {"input": 4, "output": 20}}
        self.assertEqual(pricing.price_for("claude-opus-5-5", prices)["input"], 4)
        self.assertEqual(pricing.price_for("claude-opus-4-8", prices)["input"], 1)
        self.assertIsNone(pricing.price_for("gpt-x", prices))


class TestReports(FeatureFixtures):
    def setUp(self):
        super().setUp()
        self.make_claude_usage_session()
        self.make_gemini_usage_session()

    def test_stats(self):
        st = features.compute_stats(self.scan().values(), days=None)
        self.assertEqual(st["totals"]["sessions"], 2)
        text = features.render_stats(st)
        self.assertIn("claude-opus-5-5".replace("claude-", ""), text)
        self.assertIn("estimativas", text)

    def test_grep_finds_assistant_text(self):
        res = features.grep_sessions(self.scan().values(), "nfs")
        self.assertEqual([s.session_id for s, _ in res], [GEMINI_SID])
        self.assertIn("NFS", res[0][1][0]["snippet"])

    def test_grep_regex(self):
        res = features.grep_sessions(self.scan().values(), r"time.?out", regex=True)
        self.assertEqual([s.session_id for s, _ in res], [CLAUDE_SID])

    def test_export_markdown(self):
        md = features.export_markdown(self.scan()[CLAUDE_SID])
        self.assertIn("corrigir timeout no gateway 503", md)
        self.assertIn("Vou editar o arquivo.", md)
        self.assertIn("claude-opus-5-5", md)
        self.assertIn("a.py", md)
        self.assertNotIn("<details>", features.export_markdown(self.scan()[CLAUDE_SID], include_tools=False))

    def test_handoff_args_and_context(self):
        s = self.scan()[GEMINI_SID]
        with patch("aisessiontool.launcher.find_executable", lambda t: f"/bin/{t}"):
            path, args = features.prepare_handoff(s, "claude")
            self.assertEqual(args[0], "/bin/claude")
            self.assertEqual(len(args), 2)                    # claude "<prompt>"
            self.assertIn(str(path), args[1])
            _, gargs = features.prepare_handoff(self.scan()[CLAUDE_SID], "gemini")
            self.assertEqual(gargs[:2], ["/bin/gemini", "-i"])
        ctx = path.read_text(encoding="utf-8")
        self.assertIn("explique o deploy do webapp", ctx)
        self.assertIn("O deploy usa NFS.", ctx)

    def test_cli_commands_run(self):
        for argv in (["list"], ["list", "--sort", "cost"], ["list", "--model", "opus"], ["info", CLAUDE_SID[:8]],
                     ["stats", "--all"], ["grep", "deploy"], ["export", CLAUDE_SID[:8], "-o", "-"], ["guide"],
                     ["trash"], ["handoff", GEMINI_SID[:8], "--to", "claude", "--dry-run"]):
            code, out, err = self.run_cli(*argv)
            self.assertEqual(code, 0, (argv, out, err))
            self.assertTrue(out.strip(), argv)
        code, out, _ = self.run_cli("list", "--model", "opus")
        self.assertIn(CLAUDE_SID[:8], out)
        self.assertNotIn(GEMINI_SID[:8], out)

    def test_handoff_same_tool_refused(self):
        code, _, err = self.run_cli("handoff", CLAUDE_SID[:8], "--to", "claude", "--dry-run")
        self.assertEqual(code, 1)
        self.assertIn("--force", err)


class TestCodeContext(FeatureFixtures):
    def test_read_git_branch_and_worktree(self):
        from aisessiontool.launcher import read_git_branch
        (self.workdir / ".git").mkdir()
        (self.workdir / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
        self.assertEqual(read_git_branch(str(self.workdir)), "main")
        wt = self.home / "wt"
        (wt / "gitdir").mkdir(parents=True)
        (wt / "gitdir" / "HEAD").write_text("ref: refs/heads/feature/y\n")
        (wt / "checkout").mkdir()
        (wt / "checkout" / ".git").write_text(f"gitdir: {wt / 'gitdir'}\n")
        self.assertEqual(read_git_branch(str(wt / "checkout")), "feature/y")
        self.assertEqual(read_git_branch(str(self.home / "nada")), "")


class TestPruneAndTrash(FeatureFixtures):
    def test_prune_selection_respects_favorites(self):
        self.make_claude_usage_session()
        self.make_gemini_usage_session()
        sessions = self.scan()
        fav = sessions[GEMINI_SID]
        fav.alias = "importante"
        config.save_session(fav)
        sessions = self.scan()
        sel = features.select_prune_candidates(sessions.values(), older_than=timedelta(days=0))
        self.assertNotIn(GEMINI_SID, [s.session_id for s in sel])
        sel = features.select_prune_candidates(sessions.values(), older_than=timedelta(days=0), include_saved=True)
        self.assertIn(GEMINI_SID, [s.session_id for s in sel])
        self.assertEqual(features.select_prune_candidates(sessions.values(), tool="claude", bots=True), [])

    def test_delete_goes_to_trash_and_restores(self):
        f = self.make_claude_usage_session()
        s = self.scan()[CLAUDE_SID]
        ok, msg = scanner.delete_session_from_disk(s)
        self.assertTrue(ok, msg)
        self.assertIn("lixeira", msg)
        self.assertFalse(f.exists())
        self.assertNotIn(CLAUDE_SID, self.scan())
        items = features.list_trash()
        self.assertEqual([i["session"].session_id for i in items], [CLAUDE_SID])
        ok, msg = features.restore_from_trash(CLAUDE_SID[:8])
        self.assertTrue(ok, msg)
        self.assertTrue(f.exists())
        self.assertIn(CLAUDE_SID, self.scan())
        self.assertEqual(features.list_trash(), [])

    def test_permanent_delete_and_empty_trash(self):
        f = self.make_claude_usage_session()
        ok, _ = scanner.delete_session_from_disk(self.scan()[CLAUDE_SID], permanent=True)
        self.assertTrue(ok)
        self.assertFalse(f.exists())
        self.assertEqual(features.list_trash(), [])
        self.make_gemini_usage_session()
        scanner.delete_session_from_disk(self.scan()[GEMINI_SID])
        self.assertEqual(len(features.list_trash()), 1)
        self.assertEqual(features.empty_trash(older_than_days=30)[0], 0)  # recente: fica
        self.assertEqual(features.empty_trash()[0], 1)
        self.assertEqual(features.list_trash(), [])

    def test_prune_cli_dry_run_changes_nothing(self):
        f = self.make_claude_usage_session()
        code, out, _ = self.run_cli("prune", "--older-than", "0d", "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("Dry-run", out)
        self.assertTrue(f.exists())

    def test_parse_age(self):
        self.assertEqual(features.parse_age("90d"), timedelta(days=90))
        self.assertEqual(features.parse_age("2w"), timedelta(weeks=2))
        with self.assertRaises(ValueError):
            features.parse_age("abc")


@unittest.skipUnless(HAS_TEXTUAL, "textual não instalado")
class TestTuiNewFeatures(FeatureFixtures):
    def setUp(self):
        super().setUp()
        self.make_claude_usage_session()
        self.make_gemini_usage_session()

    def _run(self, keys, setup=None):
        import aisessiontool.tui.app as tui

        async def scenario():
            app = tui.AISessionApp()
            async with app.run_test(size=(140, 45)) as pilot:
                await pilot.pause()
                for k in keys:
                    if isinstance(k, str) and k.startswith("type:"):
                        for ch in k[5:]:
                            await pilot.press(ch)
                    else:
                        await pilot.press(k)
                    await pilot.pause()
                return app, type(app.screen).__name__, [s.session_id for s in app.filtered_sessions]

        return asyncio.run(scenario())

    def test_welcome_help_on_first_run_only(self):
        config.save_settings({"seen_tui_help": False})
        _, screen, _ = self._run([])
        self.assertEqual(screen, "TextScreen")
        self.assertTrue(config.load_settings().get("seen_tui_help"))
        _, screen, _ = self._run([])
        self.assertNotEqual(screen, "TextScreen")

    def test_help_and_stats_screens(self):
        _, screen, _ = self._run(["tab", "question_mark"])
        self.assertEqual(screen, "TextScreen")
        _, screen, _ = self._run(["tab", "question_mark", "escape"])
        self.assertNotEqual(screen, "TextScreen")
        _, screen, _ = self._run(["tab", "S"])
        self.assertEqual(screen, "TextScreen")

    def test_content_search_filters_and_escape_clears(self):
        app, _, ids = self._run(["ctrl+f", "type:nfs", "enter"])
        self.assertEqual(ids, [GEMINI_SID])
        app, _, ids = self._run(["ctrl+f", "type:nfs", "enter", "escape"])
        self.assertEqual(sorted(ids), sorted([CLAUDE_SID, GEMINI_SID]))
        self.assertIsNone(app.return_value)  # Esc cleared the filter instead of quitting

    def test_export_key(self):
        self._run(["tab", "e"])
        files = list((self.home / ".aisessiontool" / "exports").glob("*.md"))
        self.assertEqual(len(files), 1)

    def test_handoff_modal_returns_action(self):
        import aisessiontool.tui.app as tui
        with patch.object(tui, "find_executable", lambda t: f"/bin/{t}"):
            # 1st in the list: the most recent (mtime) — find out which one to know the target
            app, _, ids = self._run([])
            first = app.filtered_sessions[0]
            app, _, _ = self._run(["tab", "o", "tab", "enter"])
        ret = app.return_value
        self.assertIsNotNone(ret)
        self.assertEqual(ret["action"], "handoff")
        self.assertEqual(ret["session"].session_id, first.session_id)
        self.assertNotEqual(ret["tool"], first.tool)



class TestTeamInstaller(IsolatedHomeTestCase):
    """install.sh: an incomplete folder (no .git) in ~/.aisessiontool/repo is replaced, not nested."""

    def test_replaces_leftover_repo_dir(self):
        import os
        import shutil
        import subprocess
        if not shutil.which("bash"):
            self.skipTest("bash not available")
        pkg = self.home / "pkg"
        repo = pkg / "repo"
        (repo / "src").mkdir(parents=True)
        (repo / ".git").mkdir()
        (repo / "src" / "install.sh").write_text('echo "INSTALL $PWD $0"; test -d "$(dirname "$0")/../.git"\n')
        team = Path(__file__).resolve().parents[1] / "team" / "install.sh"
        shutil.copy(team, pkg / "install.sh")
        target = self.home / ".aisessiontool" / "repo"
        (target / "lixo").mkdir(parents=True)          # leftover of an interrupted install
        env = dict(os.environ, HOME=str(self.home), AST_REPO_DIR=str(target) + "/")
        res = subprocess.run(["bash", str(pkg / "install.sh")], env=env, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertTrue((target / ".git").is_dir())
        self.assertFalse((target / "lixo").exists())
        self.assertFalse((target / "repo").exists())

    def test_resets_update_channel_from_old_install(self):
        import os
        import shutil
        import subprocess
        if not shutil.which("bash"):
            self.skipTest("bash not available")
        root = Path(__file__).resolve().parents[2]
        pkg = self.home / "pkg"
        repo = pkg / "repo"
        (repo / "src").mkdir(parents=True)
        (repo / ".git").mkdir()
        (repo / "src" / "install.sh").write_text("true\n")
        shutil.copy(root / "aisessiontool.zip", repo / "aisessiontool.zip")
        shutil.copy(root / "src" / "team" / "install.sh", pkg / "install.sh")
        config.save_settings({"update_channel": "github"})   # saved by an older version
        env = dict(os.environ, HOME=str(self.home))
        res = subprocess.run(["bash", str(pkg / "install.sh")], env=env, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        data = json.loads((self.home / ".aisessiontool" / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(data.get("update_channel"), "auto")

    def test_applies_package_defaults_and_env(self):
        import os
        import shutil
        import subprocess
        if not shutil.which("bash"):
            self.skipTest("bash not available")
        root = Path(__file__).resolve().parents[2]
        pkg = self.home / "pkg"
        repo = pkg / "repo"
        (repo / "src").mkdir(parents=True)
        (repo / ".git").mkdir()
        (repo / "src" / "install.sh").write_text('echo "PAYLOAD=$AST_PAYLOAD_DIR"\n')
        shutil.copy(root / "aisessiontool.zip", repo / "aisessiontool.zip")
        shutil.copy(root / "src" / "team" / "install.sh", pkg / "install.sh")
        (pkg / "install.env").write_text('export AST_PAYLOAD_DIR="/tmp/fast-disk"\n')
        (pkg / "settings-defaults.json").write_text(json.dumps(
            {"bot_workspaces": ["nightly_agent"], "language": "en", "filter_bots": True}))
        config.save_settings({"bot_workspaces": ["mine"], "language": "pt-BR"})   # user choices win
        env = dict(os.environ, HOME=str(self.home))
        res = subprocess.run(["bash", str(pkg / "install.sh")], env=env, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("PAYLOAD=/tmp/fast-disk", res.stdout)
        data = json.loads((self.home / ".aisessiontool" / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(data["bot_workspaces"], ["mine", "nightly_agent"])
        self.assertEqual(data["language"], "pt-BR")



class TestReleaseNotes(FeatureFixtures):
    def test_current_version_has_notes(self):
        from aisessiontool import __version__, release_notes
        rel = release_notes.get_release(__version__)
        self.assertIsNotNone(rel, "add the current version to release_notes.RELEASES")
        self.assertEqual(release_notes.RELEASES[0]["version"], __version__)  # newest first
        self.assertTrue(any(rel.get(k) for k, _ in release_notes.SECTIONS))

    def test_releases_between(self):
        from aisessiontool.release_notes import releases_between
        self.assertEqual([r["version"] for r in releases_between("1.2.0", "1.3.0")], ["1.3.0", "1.2.1"])
        self.assertEqual([r["version"] for r in releases_between("1.3.0", "1.3.0")], [])

    def test_cli_release_notes(self):
        code, out, _ = self.run_cli("release-notes")
        self.assertEqual(code, 0)
        self.assertIn("Histórico completo: ast release-notes --all", out)
        code, out, _ = self.run_cli("release-notes", "--all")
        self.assertIn("v1.1.0", out)
        code, out, _ = self.run_cli("release-notes", "--version", "1.2.0")
        self.assertIn("v1.2.0", out)
        self.assertIn("✨ Novidades", out)
        code, _, err = self.run_cli("release-notes", "--version", "0.0.1")
        self.assertEqual(code, 1)

    def test_legacy_portuguese_commands_still_work(self):
        code, out, _ = self.run_cli("novidades", "--todas")
        self.assertEqual(code, 0)
        self.assertIn("v1.1.0", out)
        for argv in (["guia"], ["ajuda"]):
            code, out, _ = self.run_cli(*argv)
            self.assertEqual(code, 0, argv)
            self.assertIn("PRIMEIROS PASSOS", out)
        for argv in (["novidades", "--versao", "1.2.0"], ["novidades", "--versao=1.2.0"],
                     ["release-notes", "--versao=1.2.0"], ["changelog", "--versao", "1.2.0"]):
            code, out, _ = self.run_cli(*argv)
            self.assertEqual(code, 0, argv)
            self.assertTrue(out.startswith("v1.2.0"), argv)
        for argv in (["release-notes", "--todas"], ["changelog", "--todas"]):
            code, out, _ = self.run_cli(*argv)
            self.assertIn("v1.1.0", out, argv)
        _, rn_help, _ = self.run_cli("release-notes", "-h")
        self.assertNotIn("--todas", rn_help)
        self.assertNotIn("--versao", rn_help)
        code, help_out, _ = self.run_cli("-h")
        names = [line.split()[0] for line in help_out.splitlines() if line.startswith("    ") and line.split()]
        self.assertIn("guide", names)
        self.assertIn("release-notes", names)
        for old in ("guia", "ajuda", "novidades"):
            self.assertNotIn(old, names)                       # nomes antigos fora da ajuda
            self.assertNotIn(f"({old}", help_out)

    def test_update_notice_once(self):
        from aisessiontool import __version__
        _, _, err = self.run_cli("trash")
        self.assertNotIn("atualizado", err)                  # fresh install: no notice
        config.save_settings({"last_version_seen": "1.0.0"})
        _, _, err = self.run_cli("trash")
        self.assertIn(f"atualizado para v{__version__}", err)
        _, _, err = self.run_cli("trash")
        self.assertNotIn("atualizado", err)                  # only once


@unittest.skipUnless(HAS_TEXTUAL, "textual não instalado")
class TestTuiReleaseNotes(FeatureFixtures):
    def _screen_after_open(self, keys=()):
        import aisessiontool.tui.app as tui

        async def scenario():
            app = tui.AISessionApp()
            async with app.run_test(size=(140, 45)) as pilot:
                await pilot.pause()
                for k in keys:
                    await pilot.press(k)
                    await pilot.pause()
                scr = app.screen
                return type(scr).__name__, getattr(scr, "title_text", "")

        return asyncio.run(scenario())

    def test_shows_notes_once_after_update(self):
        config.save_settings({"last_version_seen": "1.2.0"})
        name, title = self._screen_after_open()
        self.assertEqual(name, "TextScreen")
        self.assertIn("atualizado", title)
        name, _ = self._screen_after_open()
        self.assertNotEqual(name, "TextScreen")

    def test_f2_opens_notes_from_search_focus(self):
        from aisessiontool import __version__
        config.save_settings({"last_version_seen": __version__})
        name, title = self._screen_after_open(["f2"])        # o painel abre com o foco na busca
        self.assertEqual(name, "TextScreen")
        self.assertIn(f"v{__version__}", title)
        name, _ = self._screen_after_open(["f2", "escape", "f2"])  # de novo, quantas vezes quiser
        self.assertEqual(name, "TextScreen")

    def test_n_key_opens_notes(self):
        from aisessiontool import __version__
        config.save_settings({"last_version_seen": __version__})
        name, title = self._screen_after_open(["tab", "n"])
        self.assertEqual(name, "TextScreen")
        self.assertIn(f"v{__version__}", title)


if __name__ == "__main__":
    unittest.main()
