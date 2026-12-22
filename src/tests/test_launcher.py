import unittest
from unittest.mock import patch
from aisessiontool.models import Session
from aisessiontool.launcher import get_command_for_session


class TestLauncher(unittest.TestCase):
    def test_gemini_command_generation(self):
        sess = Session(session_id="abc-123", tool="gemini")
        cmd, tool_name = get_command_for_session(sess)
        self.assertEqual(tool_name, "gemini")
        self.assertIn("-r", cmd)
        self.assertIn("abc-123", cmd)

    def test_agy_command_generation(self):
        sess = Session(session_id="xyz-789", tool="agy")
        cmd, tool_name = get_command_for_session(sess)
        self.assertEqual(tool_name, "agy")
        self.assertIn("--conversation", cmd)
        self.assertIn("xyz-789", cmd)

    def test_override_tool(self):
        sess = Session(session_id="custom-456", tool="gemini")
        cmd, tool_name = get_command_for_session(sess, override_tool="agy")
        self.assertEqual(tool_name, "agy")
        self.assertIn("--conversation", cmd)


if __name__ == "__main__":
    unittest.main()
