"""
Tests for version 1.2.0: Claude Code, tool-independent deletion, session cache,
target resolution and auto-update via Git + zip.
Everything runs in a temporary HOME with local Git repositories (no network).
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from aisessiontool import config, scanner, updater
from aisessiontool.models import Session

try:
    import textual  # noqa: F401
    HAS_TEXTUAL = True
except ImportError:
    HAS_TEXTUAL = False


def _write_jsonl(path: Path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")


class IsolatedHomeTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name) / "home"
        self.home.mkdir()
        env = {"HOME": str(self.home), "USERPROFILE": str(self.home)}
        self._env = patch.dict(os.environ, env)
        self._env.start()
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
        os.environ.pop("AST_REPO", None)
        # Keep the updater from finding the real repository from this source path
        self._file = patch.object(updater, "__file__", str(self.home / "fake" / "src" / "aisessiontool" / "updater.py"))
        self._file.start()
        self.workdir = self.home / "work" / "proj"
        self.workdir.mkdir(parents=True)
        # The TUI welcome screen (first run) is tested separately.
        from aisessiontool import __version__
        config.save_settings({"seen_tui_help": True, "last_version_seen": __version__})

    def tearDown(self):
        self._file.stop()
        self._env.stop()
        self._tmp.cleanup()

    # --- fixtures ---------------------------------------------------------
    def make_gemini_session(self, sid: str, text: str = "olá gemini") -> Path:
        slug = "proj"
        (self.home / ".gemini").mkdir(exist_ok=True)
        (self.home / ".gemini" / "projects.json").write_text(
            json.dumps({"projects": {str(self.workdir): slug}}), encoding="utf-8"
        )
        f = self.home / ".gemini" / "tmp" / slug / "chats" / f"session-2026-12-01T10-00-{sid[:8]}.jsonl"
        _write_jsonl(f, [
            {"sessionId": sid, "startTime": "2026-12-01T10:00:00Z", "lastUpdated": "2026-12-01T10:00:00Z"},
            {"type": "user", "content": text},
        ])
        return f

    def make_claude_session(self, sid: str, text: str = "refatore o parser", title: str = "Refatorar parser",
                            entrypoint: str = "cli") -> Path:
        f = self.home / ".claude" / "projects" / "-work-proj" / f"{sid}.jsonl"
        _write_jsonl(f, [
            {"type": "mode", "mode": "normal", "sessionId": sid},
            {"type": "user", "message": {"role": "user", "content": "<command-name>/clear</command-name>"},
             "cwd": str(self.workdir), "sessionId": sid, "timestamp": "2026-12-02T10:00:00Z", "entrypoint": entrypoint},
            {"type": "user", "message": {"role": "user", "content": text},
             "cwd": str(self.workdir), "sessionId": sid, "timestamp": "2026-12-02T10:00:01Z", "entrypoint": entrypoint},
            {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "x", "content": "ok"}]},
             "cwd": str(self.workdir), "sessionId": sid},
            {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": "agora rode os testes"}]},
             "cwd": str(self.workdir), "sessionId": sid},
            {"type": "ai-title", "aiTitle": title, "sessionId": sid},
        ])
        (f.parent / sid / "subagents").mkdir(parents=True)
        (f.parent / sid / "subagents" / "agent-1.jsonl").write_text("{}\n", encoding="utf-8")
        (self.home / ".claude" / "session-env" / sid).mkdir(parents=True)
        return f


class TestClaudeSupport(IsolatedHomeTestCase):
    def test_parse_claude_session(self):
        sid = "11111111-aaaa-bbbb-cccc-000000000001"
        self.make_claude_session(sid)
        sessions = scanner.scan_all_sessions(tool_filter="claude")
        self.assertEqual(len(sessions), 1)
        s = sessions[0]
        self.assertEqual(s.session_id, sid)
        self.assertEqual(s.tool, "claude")
        self.assertEqual(s.alias, "Refatorar parser")
        self.assertEqual(s.project_dir, str(self.workdir))
        self.assertEqual(s.first_message, "refatore o parser")
        self.assertEqual(s.last_message, "agora rode os testes")
        self.assertEqual(s.message_count, 2)  # skips commands and tool results
        self.assertNotIn("#bot", s.tags)

    def test_sdk_sessions_are_bots(self):
        self.make_claude_session("22222222-aaaa-bbbb-cccc-000000000002", entrypoint="sdk-cli")
        self.assertEqual(scanner.scan_all_sessions(tool_filter="claude", filter_bots=True), [])
        self.assertEqual(len(scanner.scan_all_sessions(tool_filter="claude", filter_bots=False)), 1)

    def test_resume_command(self):
        from aisessiontool.launcher import build_resume_args
        self.assertEqual(build_resume_args("claude", "abc"), ["claude", "--resume", "abc"])
        self.assertEqual(build_resume_args("gemini", "abc"), ["gemini", "-r", "abc"])
        self.assertEqual(build_resume_args("agy", "abc"), ["agy", "--conversation", "abc"])

    def test_claude_config_dir_env(self):
        custom = self.home / "custom-claude"
        os.environ["CLAUDE_CONFIG_DIR"] = str(custom)
        self.assertEqual(scanner.get_claude_dir(), custom)


class TestDeleteFromDisk(IsolatedHomeTestCase):
    def test_delete_claude_session_removes_all_artifacts(self):
        sid = "33333333-aaaa-bbbb-cccc-000000000003"
        f = self.make_claude_session(sid)
        sess = scanner.find_session_by_id_or_alias(sid)
        ok, msg = scanner.delete_session_from_disk(sess)
        self.assertTrue(ok, msg)
        self.assertFalse(f.exists())
        self.assertFalse((f.parent / sid).exists())
        self.assertFalse((self.home / ".claude" / "session-env" / sid).exists())
        self.assertEqual(scanner.scan_all_sessions(tool_filter="all"), [])

    def test_delete_ignores_wrong_tool_label(self):
        """Bug: a Gemini session saved with tool='agy' was not deleted from disk."""
        sid = "44444444-aaaa-bbbb-cccc-000000000004"
        f = self.make_gemini_session(sid)
        config.save_session(Session(session_id=sid, tool="agy", alias="marcada errado"))
        sess = scanner.find_session_by_id_or_alias(sid)
        self.assertEqual(sess.tool, "agy")
        ok, msg = scanner.delete_session_from_disk(sess)
        self.assertTrue(ok, msg)
        self.assertFalse(f.exists())
        self.assertEqual(scanner.scan_all_sessions(tool_filter="all"), [])

    def test_delete_gemini_duplicates_and_subagents(self):
        sid = "55555555-aaaa-bbbb-cccc-000000000005"
        f1 = self.make_gemini_session(sid)
        f2 = f1.with_name(f"session-2026-12-01T12-00-{sid[:8]}.jsonl")
        shutil.copy(f1, f2)
        sub = f1.parent / sid
        sub.mkdir()
        (sub / "child.jsonl").write_text("{}\n", encoding="utf-8")
        # Another session with the same 8-character prefix must NOT be deleted
        other = f1.with_name(f"session-2026-12-01T13-00-{sid[:8]}.jsonl")
        _write_jsonl(other, [{"sessionId": sid[:8] + "-ffff-ffff-ffff-ffffffffffff"}])

        ok, msg = scanner.delete_session_from_disk(Session(session_id=sid, tool="gemini"))
        self.assertTrue(ok, msg)
        self.assertFalse(f1.exists())
        self.assertFalse(f2.exists())
        self.assertFalse(sub.exists())
        self.assertTrue(other.exists())

    def test_refuses_unsafe_ids_and_outside_paths(self):
        outside = Path(self._tmp.name) / "fora.jsonl"
        outside.write_text("{}", encoding="utf-8")
        ok, _ = scanner.delete_session_from_disk(Session(session_id="../../etc", tool="gemini"))
        self.assertFalse(ok)
        ok, _ = scanner.delete_session_from_disk(
            Session(session_id="abc12345", tool="gemini", chat_file_path=str(outside))
        )
        self.assertTrue(ok)
        self.assertTrue(outside.exists())


class TestCacheAndTargets(IsolatedHomeTestCase):
    def test_unfavorite_is_not_stuck_in_cache(self):
        """Bug: a session stayed favorite (★ + alias) after being removed from favorites."""
        sid = "66666666-aaaa-bbbb-cccc-000000000006"
        self.make_gemini_session(sid)
        config.save_session(Session(session_id=sid, tool="gemini", alias="fav", tags=["#x"]))
        s = scanner.scan_all_sessions()[0]
        self.assertTrue(s.is_saved)
        self.assertEqual(s.alias, "fav")
        config.delete_saved_session(sid)
        s = scanner.scan_all_sessions()[0]
        self.assertFalse(s.is_saved)
        self.assertEqual(s.alias, "")
        self.assertEqual(s.tags, [])

    def test_numeric_target_is_list_index_not_id_prefix(self):
        from aisessiontool.cli import resolve_target
        a = "3aaaaaaa-aaaa-bbbb-cccc-000000000007"
        b = "bbbbbbbb-aaaa-bbbb-cccc-000000000008"
        self.make_gemini_session(a, "primeira")
        self.make_claude_session(b, "segunda")
        listing = [s.session_id for s in scanner.scan_all_sessions(limit=50)]
        self.assertEqual(resolve_target("1").session_id, listing[0])
        self.assertEqual(resolve_target("2").session_id, listing[1])
        self.assertIsNone(resolve_target("3"))  # not in the list: does not match the '3aaa...' prefix
        self.assertEqual(resolve_target("3aaaaaaa").session_id, a)

    def test_saved_prefix_requires_unique_long_prefix(self):
        config.save_session(Session(session_id="abcdef11-1"))
        config.save_session(Session(session_id="abcdef22-2"))
        self.assertFalse(config.delete_saved_session("a"))
        self.assertFalse(config.delete_saved_session("abcdef"))  # ambiguous
        self.assertTrue(config.delete_saved_session("abcdef11"))
        self.assertEqual(list(config.load_saved_sessions()), ["abcdef22-2"])


class TestHiddenByWorkspace(IsolatedHomeTestCase):
    """Bug: a favorite hidden by the 'gerrit' workspace did not return to the active list with 'h'."""

    def setUp(self):
        super().setUp()
        self.sid = "88888888-aaaa-bbbb-cccc-000000000010"
        self.pdir = str(self.home / "work" / "components" / "gerrit" / "WebApp2")
        config.save_session(Session(session_id=self.sid, alias="WebApp", project_name="WebApp2", project_dir=self.pdir))
        config.hide_workspace("gerrit")

    def ids(self, **kw):
        return [s.session_id for s in scanner.scan_all_sessions(saved_only=True, **kw)]

    def test_matching_is_by_whole_folder_not_substring(self):
        self.assertTrue(config.is_workspace_hidden("WebApp2", self.pdir))
        self.assertFalse(config.is_workspace_hidden("gerrit-tools", "/home/u/gerrit-tools"))
        self.assertFalse(config.is_workspace_hidden("mygerrit", "/home/u/mygerrit"))
        config.hide_workspace(str(self.home / "work" / "hacka26"))
        self.assertTrue(config.is_workspace_hidden("x", str(self.home / "work" / "hacka26" / "sub")))
        self.assertFalse(config.is_workspace_hidden("hacka26-b", str(self.home / "work" / "hacka26-b")))

    def test_unhide_session_overrides_workspace(self):
        self.assertNotIn(self.sid, self.ids())
        self.assertIn(self.sid, self.ids(include_hidden=True, hidden_only=True))
        self.assertTrue(config.unhide_session_fully(self.sid, "WebApp2", self.pdir))
        self.assertIn(self.sid, self.ids())
        self.assertNotIn(self.sid, self.ids(include_hidden=True, hidden_only=True))
        # Hiding again removes the exception
        config.hide_session(self.sid)
        self.assertNotIn(self.sid, self.ids())
        self.assertTrue(config.unhide_session_fully(self.sid, "WebApp2", self.pdir))
        self.assertIn(self.sid, self.ids())

    def test_unhide_workspaces_of_removes_the_real_rule(self):
        self.assertEqual(config.unhide_workspaces_of("WebApp2", self.pdir), ["gerrit"])
        self.assertEqual(config.get_hidden_workspaces(), [])
        self.assertIn(self.sid, self.ids())

    def test_cli_unhide(self):
        from aisessiontool import cli
        import argparse
        cli.cmd_unhide(argparse.Namespace(all=False, workspace=None, target=self.sid[:8]))
        self.assertIn(self.sid, self.ids())

    @unittest.skipUnless(HAS_TEXTUAL, "textual não instalado")
    def test_tui_h_key_restores(self):
        import asyncio
        import aisessiontool.tui.app as tui

        async def scenario():
            app = tui.AISessionApp()
            async with app.run_test() as pilot:
                await pilot.press("tab", "H")   # foco na lista + modo ocultas
                await pilot.pause()
                before = [s.session_id for s in app.filtered_sessions]
                await pilot.press("h")          # desocultar a selecionada
                await pilot.pause()
                await pilot.press("H")          # back to the active list
                await pilot.pause()
                return before, [s.session_id for s in app.filtered_sessions]

        before, active = asyncio.run(scenario())
        self.assertIn(self.sid, before)
        self.assertIn(self.sid, active)


def _git(cwd: Path, *args: str) -> str:
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True, env=env).stdout


def _make_zip(path: Path, marker: str) -> None:
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("__main__.py", f"print({marker!r})\n")


@unittest.skipUnless(shutil.which("git"), "git não instalado")
class TestAutoUpdate(IsolatedHomeTestCase):
    def setUp(self):
        super().setUp()
        root = Path(self._tmp.name)
        self.remote = root / "remote.git"
        seed = root / "seed"
        _git(root, "init", "--bare", "-b", "main", str(self.remote))
        seed.mkdir()
        _git(seed, "init", "-b", "main")
        (seed / "src" / "aisessiontool").mkdir(parents=True)
        (seed / "src" / "aisessiontool" / "__init__.py").write_text("", encoding="utf-8")
        _make_zip(seed / "aisessiontool.zip", "v1")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "v1")
        _git(seed, "remote", "add", "origin", str(self.remote))
        _git(seed, "push", "origin", "main")
        self.seed = seed
        self.repo = self.home / "aisessiontool"
        _git(root, "clone", str(self.remote), str(self.repo))
        # "installed" zip (e.g. ~/.local/bin/ast or a payload dir on a local disk)
        self.installed = self.home / "fastdisk" / ".ast" / "ast.zip"
        self.installed.parent.mkdir(parents=True)
        shutil.copy(self.repo / "aisessiontool.zip", self.installed)

    def publish_v2(self):
        _make_zip(self.seed / "aisessiontool.zip", "v2")
        _git(self.seed, "commit", "-am", "v2")
        _git(self.seed, "push", "origin", "main")

    def test_finds_repo_and_github_channel_from_upstream(self):
        self.assertEqual(updater.find_git_repo_root(), self.repo.resolve())
        channel, remote, branch = updater.get_update_channel(self.repo)
        self.assertEqual((channel, remote, branch), ("github", "origin", "main"))

    def test_gerrit_channel_from_master_upstream(self):
        _git(self.repo, "remote", "add", "gerrit", "ssh://gerrit.example.com:29418/team/aisessiontool")
        _git(self.repo, "checkout", "-b", "master")
        _git(self.repo, "update-ref", "refs/remotes/gerrit/master", "HEAD")
        _git(self.repo, "branch", "--set-upstream-to=gerrit/master")
        self.assertEqual(updater.get_update_channel(self.repo), ("gerrit", "gerrit", "master"))
        config.save_settings({"update_channel": "github"})
        self.assertEqual(updater.get_update_channel(self.repo)[2], "main")

    def test_gerrit_remote_detected_by_host_or_port(self):
        self.assertEqual(updater._channel_of_remote("origin", "ssh://gerrit.example.com/x"), "gerrit")
        self.assertEqual(updater._channel_of_remote("origin", "ssh://user@review.example.com:29418/x"), "gerrit")
        self.assertEqual(updater._channel_of_remote("origin", "https://github.com/org/repo.git"), "github")
        self.assertEqual(updater._channel_of_remote("origin", "ssh://git.example.com/x"), "auto")

    def _slow_fetch(self):
        """Simula rede lenta: todo 'git fetch' em primeiro plano estoura o tempo limite."""
        real_git = updater._git

        def fake(repo_dir, *args, timeout=15.0):
            if args and args[0] == "fetch":
                raise subprocess.TimeoutExpired(["git", *args], timeout)
            return real_git(repo_dir, *args, timeout=timeout)

        return patch.object(updater, "_git", fake)

    def test_slow_network_fetches_in_background_and_applies_next_run(self):
        self.publish_v2()
        spawned = []
        with self._slow_fetch(), \
                patch.object(updater, "start_background_fetch", lambda *a: spawned.append(a) or True), \
                patch.object(updater, "running_zip_path", return_value=self.installed):
            self.assertFalse(updater.auto_update_on_start(timeout_sec=1))
        self.assertEqual(len(spawned), 1)                    # 1st run: does not block, downloads in the background
        _git(self.repo, "fetch", "--quiet", "origin", "main")  # o que o fetch em 2º plano faz
        with self._slow_fetch(), patch.object(updater, "running_zip_path", return_value=self.installed):
            self.assertTrue(updater.auto_update_on_start(timeout_sec=1))  # 2nd: applies without network
        with zipfile.ZipFile(self.installed) as z:
            self.assertIn("v2", z.read("__main__.py").decode())

    def test_immediate_fetch_failure_does_not_spawn_background_fetch(self):
        _git(self.repo, "remote", "set-url", "origin", str(self.home / "nao-existe.git"))
        spawned = []
        with patch.object(updater, "start_background_fetch", lambda *a: spawned.append(a) or True):
            self.assertFalse(updater.auto_update_on_start(timeout_sec=5))
        self.assertEqual(spawned, [])
        ok, msg = updater.check_for_git_updates(self.repo, timeout_sec=5)
        self.assertFalse(ok)
        self.assertIn("indisponível", msg)

    def _point_origin_main_to_empty_commit(self, repo):
        empty_tree = subprocess.run(["git", "mktree"], cwd=repo, input="", capture_output=True,
                                    text=True, check=True).stdout.strip()
        commit = _git(repo, "commit-tree", empty_tree, "-m", "Initial empty repository").strip()
        _git(repo, "update-ref", "refs/remotes/origin/main", commit)

    def test_never_updates_to_branch_without_ast(self):
        for repo in (self.repo, None):
            if repo is None:  # clone gerenciado (~/.aisessiontool/repo), que usa reset --hard
                repo = config.get_config_dir() / "repo"
                _git(self.home, "clone", "-q", str(self.remote), str(repo))
            head = _git(repo, "rev-parse", "HEAD").strip()
            self._point_origin_main_to_empty_commit(repo)
            ok, msg = updater.perform_git_update(repo)
            self.assertFalse(ok, repo)
            self.assertIn("não contém o aisessiontool", msg)
            self.assertEqual(_git(repo, "rev-parse", "HEAD").strip(), head)
            self.assertTrue((repo / "aisessiontool.zip").is_file())

    def test_background_fetch_is_throttled(self):
        with patch.object(updater.subprocess, "Popen") as popen:
            self.assertTrue(updater.start_background_fetch(self.repo, "origin", "main"))
            self.assertFalse(updater.start_background_fetch(self.repo, "origin", "main"))
        self.assertEqual(popen.call_count, 1)

    def test_full_update_flow_replaces_running_zip(self):
        self.publish_v2()
        with patch.object(updater, "running_zip_path", return_value=self.installed):
            should_restart = updater.auto_update_on_start(timeout_sec=20)
        self.assertTrue(should_restart)
        self.assertEqual(
            (self.repo / "aisessiontool.zip").read_bytes(), self.installed.read_bytes()
        )
        with zipfile.ZipFile(self.installed) as z:
            self.assertIn("v2", z.read("__main__.py").decode())
        # Second run: nothing to do
        with patch.object(updater, "running_zip_path", return_value=self.installed):
            self.assertFalse(updater.auto_update_on_start(timeout_sec=20))

    def test_syncs_zip_even_when_offline(self):
        """Repo already updated by hand (git pull) but the installed zip is old: sync without network."""
        _make_zip(self.installed, "antigo")
        _git(self.repo, "remote", "set-url", "origin", str(Path(self._tmp.name) / "nao-existe.git"))
        with patch.object(updater, "running_zip_path", return_value=self.installed):
            self.assertTrue(updater.auto_update_on_start(timeout_sec=5))
        self.assertEqual((self.repo / "aisessiontool.zip").read_bytes(), self.installed.read_bytes())

    def test_never_touches_dirty_or_other_branch(self):
        self.publish_v2()
        (self.repo / "src" / "aisessiontool" / "__init__.py").write_text("# local", encoding="utf-8")
        with patch.object(updater, "running_zip_path", return_value=self.installed):
            updater.auto_update_on_start(timeout_sec=20)
        self.assertIn("# local", (self.repo / "src" / "aisessiontool" / "__init__.py").read_text())
        with zipfile.ZipFile(self.repo / "aisessiontool.zip") as z:
            self.assertIn("v1", z.read("__main__.py").decode())

    def test_disabled_by_env_and_after_reload(self):
        self.publish_v2()
        for var in (updater.NO_UPDATE_ENV, updater.RELOAD_ENV):
            with patch.dict(os.environ, {var: "1"}), \
                    patch.object(updater, "running_zip_path", return_value=self.installed):
                self.assertFalse(updater.auto_update_on_start(timeout_sec=20))


@unittest.skipUnless(HAS_TEXTUAL, "textual não instalado")
class TestTuiDeleteModal(IsolatedHomeTestCase):
    """Bug: Enter in the permanent-delete modal resumed the session instead of deleting it."""

    def _run(self, keys):
        import asyncio
        import aisessiontool.tui.app as tui
        self.make_gemini_session("77777777-aaaa-bbbb-cccc-000000000009")
        calls = []

        async def scenario():
            app = tui.AISessionApp()
            async with app.run_test() as pilot:
                await pilot.press("tab", "x")
                await pilot.pause()
                for k in keys:
                    await pilot.press(k)
                    await pilot.pause()
                return app.return_value

        with patch.object(tui, "delete_session_from_disk", lambda s: (calls.append(s.session_id), (True, "ok"))[1]):
            ret = asyncio.run(scenario())
        return calls, ret

    def test_enter_on_cancel_does_not_resume(self):
        calls, ret = self._run(["enter"])
        self.assertEqual(calls, [])
        self.assertIsNone(ret)

    def test_tab_enter_deletes(self):
        calls, ret = self._run(["tab", "enter"])
        self.assertEqual(len(calls), 1)
        self.assertIsNone(ret)

    def test_escape_cancels(self):
        calls, _ = self._run(["escape"])
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
