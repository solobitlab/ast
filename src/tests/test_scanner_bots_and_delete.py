import unittest
import tempfile
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

from aisessiontool.models import Session
from aisessiontool.scanner import (
    is_bot_session,
    delete_session_from_disk,
    scan_all_sessions,
)
from aisessiontool import config


class TestScannerBotsAndDelete(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.mock_dir = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_bot_workspace_detection(self):
        with patch.object(config, "get_config_dir", return_value=self.mock_dir):
            # No bot workspaces by default: they come from settings (or a team package's defaults)
            self.assertFalse(is_bot_session(project_name="nightly_agent"))
            config.save_settings({"bot_workspaces": ["nightly_agent", "auto-triage-tool"]})
            self.assertTrue(is_bot_session(project_name="nightly_agent"))
            self.assertTrue(is_bot_session(project_name="auto-triage-tool"))
            self.assertTrue(is_bot_session(project_dir="/home/user/workspace/nightly_agent"))
            self.assertTrue(is_bot_session(project_dir="/home/buildserver/auto-triage-tool/src"))

            # Human sessions must not be flagged as bots by default
            self.assertFalse(is_bot_session(project_name="meu-app-react", project_dir="/home/user/meu-app-react"))
            self.assertFalse(is_bot_session(project_name="backend-api", project_dir="/home/user/backend-api"))
            self.assertFalse(is_bot_session(project_name="AppConfig", project_dir="/home/user/AppConfig"))

    def test_bot_keyword_detection(self):
        self.assertTrue(is_bot_session(prompt_text="Cron Automated Run"))
        self.assertTrue(is_bot_session(prompt_text="Nightly triage agent: starting",
                                       bot_keywords=["Nightly triage agent"]))
        self.assertFalse(is_bot_session(prompt_text="Olá, por favor refatore a função de busca"))

    def test_workspace_hiding_functions(self):
        with patch.object(config, "get_config_dir", return_value=self.mock_dir):
            self.assertEqual(config.get_hidden_workspaces(), [])
            self.assertFalse(config.is_workspace_hidden("meu-projeto", "/path/to/meu-projeto"))

            # Oculta workspace
            self.assertTrue(config.hide_workspace("meu-projeto"))
            self.assertIn("meu-projeto", config.get_hidden_workspaces())
            self.assertTrue(config.is_workspace_hidden("meu-projeto", "/path/to/meu-projeto"))

            # Hidden by partial directory
            self.assertTrue(config.hide_workspace("AppConfig"))
            self.assertTrue(config.is_workspace_hidden("qualquer", "/home/user/work/components/app_workspace/AppConfig"))

            # Desoculta workspace
            self.assertTrue(config.unhide_workspace("meu-projeto"))
            self.assertFalse(config.is_workspace_hidden("meu-projeto", "/path/to/meu-projeto"))

    def test_delete_session_from_disk(self):
        fake_home = self.mock_dir / "home"
        chats = fake_home / ".gemini" / "tmp" / "proj" / "chats"
        chats.mkdir(parents=True)
        with patch.object(config, "get_config_dir", return_value=self.mock_dir), \
                patch.dict("os.environ", {"HOME": str(fake_home), "USERPROFILE": str(fake_home)}):
            chat_file = chats / "session-temp-1234.jsonl"
            chat_file.write_text('{"sessionId": "test-delete-123"}\n', encoding="utf-8")
            self.assertTrue(chat_file.is_file())

            sess = Session(
                session_id="test-delete-123",
                tool="gemini",
                alias="Para Deletar",
                chat_file_path=str(chat_file),
            )
            config.save_session(sess)
            config.hide_session("test-delete-123")

            self.assertIn("test-delete-123", config.load_saved_sessions())
            self.assertTrue(config.is_session_hidden("test-delete-123"))

            # Delete from disk
            success, msg = delete_session_from_disk(sess)
            self.assertTrue(success)
            self.assertFalse(chat_file.is_file())
            self.assertNotIn("test-delete-123", config.load_saved_sessions())
            self.assertFalse(config.is_session_hidden("test-delete-123"))

    def test_scan_all_sessions_hidden_filtering(self):
        with patch.object(config, "get_config_dir", return_value=self.mock_dir):
            sess1 = Session(session_id="active-1", is_saved=True, alias="Ativa", project_name="projA")
            sess2 = Session(session_id="hidden-2", is_saved=True, alias="Oculta", project_name="projB")
            sess3 = Session(session_id="ws-hidden-3", is_saved=True, alias="WSOculto", project_name="workspace-ocultado")

            config.save_session(sess1)
            config.save_session(sess2)
            config.save_session(sess3)

            config.hide_session("hidden-2")
            config.hide_workspace("workspace-ocultado")

            # 1. By default, hidden sessions (by id or workspace) must NOT show up
            visible = scan_all_sessions(saved_only=True, include_hidden=False)
            visible_ids = [s.session_id for s in visible]
            self.assertIn("active-1", visible_ids)
            self.assertNotIn("hidden-2", visible_ids)
            self.assertNotIn("ws-hidden-3", visible_ids)

            # 2. With include_hidden=True and hidden_only=True, only hidden sessions show up
            hidden_list = scan_all_sessions(saved_only=True, include_hidden=True, hidden_only=True)
            hidden_ids = [s.session_id for s in hidden_list]
            self.assertNotIn("active-1", hidden_ids)
            self.assertIn("hidden-2", hidden_ids)
            self.assertIn("ws-hidden-3", hidden_ids)

if __name__ == "__main__":
    unittest.main()
