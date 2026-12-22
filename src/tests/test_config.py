import unittest
import tempfile
import json
from pathlib import Path
from unittest.mock import patch

from aisessiontool.models import Session
from aisessiontool import config


class TestConfig(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.mock_dir = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_and_load_sessions(self):
        with patch.object(config, "get_config_dir", return_value=self.mock_dir):
            sess = Session(
                session_id="test-1234-5678",
                alias="Minha Sessao",
                tool="gemini",
                project_dir="/tmp/test",
                tags=["#teste"],
            )
            config.save_session(sess)

            loaded = config.load_saved_sessions()
            self.assertIn("test-1234-5678", loaded)
            self.assertEqual(loaded["test-1234-5678"].alias, "Minha Sessao")
            self.assertTrue(loaded["test-1234-5678"].is_saved)

            # Test get by alias
            found = config.get_saved_session("Minha Sessao")
            self.assertIsNotNone(found)
            self.assertEqual(found.session_id, "test-1234-5678")

            # Test delete
            self.assertTrue(config.delete_saved_session("test-1234-5678"))
            self.assertNotIn("test-1234-5678", config.load_saved_sessions())

    def test_preferred_tool_settings(self):
        with patch.object(config, "get_config_dir", return_value=self.mock_dir):
            s1 = config.set_preferred_tool("agy")
            self.assertEqual(s1["default_tool"], "agy")
            self.assertEqual(s1["tool_filter"], "agy")

            s2 = config.set_preferred_tool("gemini")
            self.assertEqual(s2["default_tool"], "gemini")
            self.assertEqual(s2["tool_filter"], "gemini")

            s3 = config.set_preferred_tool("auto")
            self.assertEqual(s3["default_tool"], "auto")
            self.assertEqual(s3["tool_filter"], "all")

    def test_hidden_sessions_management(self):
        with patch.object(config, "get_config_dir", return_value=self.mock_dir):
            self.assertEqual(config.get_hidden_sessions(), [])
            self.assertFalse(config.is_session_hidden("sess-123"))

            # Hide session
            self.assertTrue(config.hide_session("sess-123"))
            self.assertTrue(config.is_session_hidden("sess-123"))
            self.assertIn("sess-123", config.get_hidden_sessions())

            # Unhide session
            self.assertTrue(config.unhide_session("sess-123"))
            self.assertFalse(config.is_session_hidden("sess-123"))
            self.assertNotIn("sess-123", config.get_hidden_sessions())

    def test_uri_to_path_cross_platform(self):
        from aisessiontool.scanner import uri_to_path
        self.assertEqual(
            uri_to_path("file:///Users/willian/Projetos/App"),
            "/Users/willian/Projetos/App",
        )
        win_path = uri_to_path("file:///c%3A/Users/willian/Project")
        self.assertTrue(win_path.lower().startswith("c:"))


if __name__ == "__main__":
    unittest.main()
