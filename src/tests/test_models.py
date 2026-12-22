import unittest
from aisessiontool.models import Session, ToolType


class TestModels(unittest.TestCase):
    def test_tool_type_conversion(self):
        self.assertEqual(ToolType.from_str("agy"), ToolType.AGY)
        self.assertEqual(ToolType.from_str("antigravity"), ToolType.AGY)
        self.assertEqual(ToolType.from_str("gemini"), ToolType.GEMINI)
        self.assertEqual(ToolType.from_str("gemini-cli"), ToolType.GEMINI)
        self.assertEqual(ToolType.from_str(None), ToolType.AUTO)

    def test_session_properties(self):
        sess = Session(
            session_id="0a4f3c14-4c8a-423c-bdb7-062cdf00ce99",
            alias="RCA Analysis",
            tool="gemini",
            project_dir="/home/user/project",
            tags=["#rca", "#bug"],
        )
        self.assertEqual(sess.short_id, "0a4f3c14")
        self.assertEqual(sess.display_name, "RCA Analysis")
        self.assertEqual(sess.tool_label, "GEMINI")
        self.assertTrue(sess.matches_query("rca"))
        self.assertTrue(sess.matches_query("0a4f3c14"))
        self.assertTrue(sess.matches_query("#bug"))
        self.assertFalse(sess.matches_query("inexistente"))

    def test_session_dict_roundtrip(self):
        sess = Session(
            session_id="12345678-abcd",
            alias="Test",
            tool="agy",
            tags=["#test"],
        )
        d = sess.to_dict()
        clone = Session.from_dict(d)
        self.assertEqual(clone.session_id, sess.session_id)
        self.assertEqual(clone.alias, sess.alias)
        self.assertEqual(clone.tool, sess.tool)
        self.assertEqual(clone.tags, sess.tags)


if __name__ == "__main__":
    unittest.main()
