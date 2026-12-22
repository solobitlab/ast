"""Interface language: catalogs complete, placeholders consistent, language selection."""

import ast
import os
import string
import unittest
from pathlib import Path
from unittest import mock

from aisessiontool import i18n
from aisessiontool.locales.pt_BR import MESSAGES as PT_BR

PKG = Path(__file__).resolve().parents[1] / "aisessiontool"


def _literal_msgids():
    """Every string literal passed directly to _() in the package source."""
    found = {}
    for path in PKG.rglob("*.py"):
        if "locales" in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "_"
                    and node.args and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                found.setdefault(node.args[0].value, f"{path.name}:{node.lineno}")
    return found


def _fields(text):
    return sorted({f for _lit, f, _spec, _conv in string.Formatter().parse(text) if f is not None})


class TestCatalog(unittest.TestCase):
    def test_every_literal_has_pt_br_translation(self):
        missing = {m: where for m, where in _literal_msgids().items() if m not in PT_BR}
        self.assertEqual(missing, {}, "strings without a pt-BR translation")

    def test_placeholders_match(self):
        bad = {}
        for en, pt in PT_BR.items():
            try:
                if _fields(en) != _fields(pt):
                    bad[en] = (_fields(en), _fields(pt))
            except ValueError as exc:  # unbalanced braces
                bad[en] = str(exc)
        self.assertEqual(bad, {}, "placeholders differ between English and pt-BR")

    def test_parts_do_not_disagree(self):
        import importlib
        seen, clashes = {}, {}
        for part in ("core", "system", "cli", "tui", "docs"):
            for en, pt in importlib.import_module(f"aisessiontool.locales.pt_BR.{part}").MESSAGES.items():
                if en in seen and seen[en][1] != pt:
                    clashes[en] = (seen[en], (part, pt))
                seen.setdefault(en, (part, pt))
        self.assertEqual(clashes, {}, "same English text translated differently in two catalog parts")

    def test_translations_are_not_empty(self):
        self.assertEqual([k for k, v in PT_BR.items() if not v.strip()], [])


class TestLanguageSelection(unittest.TestCase):
    def tearDown(self):
        i18n.set_language(None)

    def test_normalize(self):
        self.assertEqual(i18n.normalize_language("pt"), "pt-BR")
        self.assertEqual(i18n.normalize_language("pt_br"), "pt-BR")
        self.assertEqual(i18n.normalize_language("EN-us"), "en")
        self.assertEqual(i18n.normalize_language("auto"), "auto")
        self.assertIsNone(i18n.normalize_language("klingon"))

    def test_english_is_identity_and_pt_br_translates(self):
        msgid = next(iter(PT_BR))
        i18n.set_language("en")
        self.assertEqual(i18n._(msgid), msgid)
        i18n.set_language("pt-BR")
        self.assertEqual(i18n._(msgid), PT_BR[msgid])

    def test_unknown_text_falls_back_to_english(self):
        i18n.set_language("pt-BR")
        self.assertEqual(i18n._("no such message 123"), "no such message 123")

    def test_env_overrides_settings(self):
        with mock.patch.dict(os.environ, {"AST_LANG": "en"}):
            self.assertEqual(i18n.set_language(None), "en")

    def test_lc_all_c_wins_over_lang(self):
        with mock.patch.dict(os.environ, {"AST_LANG": "auto", "LC_ALL": "C", "LANG": "pt_BR.UTF-8",
                                          "LANGUAGE": "pt_BR"}):
            self.assertEqual(i18n.set_language(None), "en")

    def test_language_list_refines_locale(self):
        with mock.patch.dict(os.environ, {"AST_LANG": "auto", "LC_ALL": "", "LC_MESSAGES": "",
                                          "LANG": "en_US.UTF-8", "LANGUAGE": "pt_BR:en"}):
            self.assertEqual(i18n.set_language(None), "pt-BR")

    def test_auto_uses_system_locale(self):
        with mock.patch.dict(os.environ, {"AST_LANG": "auto", "LC_ALL": "pt_BR.UTF-8"}):
            self.assertEqual(i18n.set_language(None), "pt-BR")
        with mock.patch.dict(os.environ, {"AST_LANG": "auto", "LC_ALL": "de_DE.UTF-8", "LC_MESSAGES": "",
                                          "LANG": "", "LANGUAGE": ""}):
            with mock.patch("locale.getlocale", return_value=(None, None)):
                self.assertEqual(i18n.set_language(None), "en")


class TestConfigCommand(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.home = tempfile.mkdtemp()
        self.env = mock.patch.dict(os.environ, {"HOME": self.home, "USERPROFILE": self.home,
                                                "AST_NO_UPDATE": "1"})
        self.env.start()
        os.environ.pop("AST_LANG", None)

    def tearDown(self):
        self.env.stop()
        i18n.set_language(None)

    def _run(self, *argv):
        import io
        from contextlib import redirect_stdout
        from aisessiontool import cli
        out = io.StringIO()
        with mock.patch("sys.argv", ["ast", *argv]), redirect_stdout(out):
            try:
                cli.main()
            except SystemExit:
                pass
        return out.getvalue()

    def test_language_is_saved_and_used(self):
        from aisessiontool.config import load_settings
        out = self._run("config", "--language", "EN")
        self.assertEqual(load_settings().get("language"), "en")
        self.assertIn("Interface Language", out)
        self._run("config", "--language", "pt_br")
        self.assertEqual(load_settings().get("language"), "pt-BR")

    def test_language_forced_with_ast_lang_set_is_not_labelled_as_env(self):
        with mock.patch.dict(os.environ, {"AST_LANG": "pt-BR"}):
            out = self._run("config", "--language", "en")
        self.assertIn("Interface language set to: English\n", out)
        self.assertIn("Interface Language:  English\n", out)
        self.assertIn("AST_LANG environment variable", out)

    def test_unknown_language_is_rejected(self):
        import io
        from contextlib import redirect_stderr
        from aisessiontool.config import load_settings
        err = io.StringIO()
        with redirect_stderr(err):
            self._run("config", "--language", "klingon")
        self.assertIsNone(load_settings().get("language"))
        self.assertIn("klingon", err.getvalue())

    def test_bots_on_hides_bots(self):
        from aisessiontool.config import load_settings
        self._run("config", "--bots", "on")
        self.assertTrue(load_settings().get("filter_bots"))
        self._run("config", "--bots", "off")
        self.assertFalse(load_settings().get("filter_bots"))


if __name__ == "__main__":
    unittest.main()
