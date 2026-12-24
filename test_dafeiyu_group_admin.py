import unittest
import dafeiyu_group_admin as mod


class GroupAdminTest(unittest.TestCase):
    def setUp(self):
        self.admin = mod.GroupAdmin(mod.AdminPolicy(max_ban_minutes=60, owner_qq="10001"))
        self.owner = mod.Actor("10001", "owner")
        self.member = mod.Actor("20002", "member")

    def test_parse(self):
        self.assertEqual(self.admin.parse("/禁言 @20002 10"), ("禁言", ["@20002", "10"]))
        self.assertIsNone(self.admin.parse("hello"))

    def test_permission_gate(self):
        self.assertEqual(self.admin.execute("/踢人 @20002", self.member)["error"], "permission_denied")

    def test_ban_limits(self):
        self.assertTrue(self.admin.execute("/禁言 @20002 10", self.owner)["ok"])
        self.assertEqual(self.admin.execute("/禁言 @20002 90", self.owner)["error"], "ban_too_long")
        self.assertEqual(self.admin.execute("/禁言 @10001 10", self.owner)["error"], "cannot_target_owner")

    def test_notice(self):
        self.assertTrue(self.admin.execute("/群公告 今晚开黑", self.owner)["ok"])
        self.assertEqual(self.admin.execute("/群公告 " + "长" * 400, self.owner)["error"], "notice_too_long")


if __name__ == "__main__":
    unittest.main()
