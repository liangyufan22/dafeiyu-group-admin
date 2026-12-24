"""Standalone group admin command parser and permission gate."""
from __future__ import annotations

import argparse
import re
from dataclasses import dataclass, field

COMMAND_RE = re.compile(r"^/(踢人|禁言|解禁|群公告|撤回)(?:\s+(.*))?$")


@dataclass
class AdminPolicy:
    enabled: bool = True
    max_ban_minutes: int = 4320
    notice_max_chars: int = 300
    owner_qq: str = "10001"
    admins: set[str] = field(default_factory=set)


@dataclass
class Actor:
    qq: str
    role: str = "member"  # owner / admin / member
    is_group_admin: bool = False


class GroupAdmin:
    def __init__(self, policy: AdminPolicy | None = None):
        self.policy = policy or AdminPolicy()
        self.journal: list[dict] = []

    def parse(self, text: str) -> tuple[str, list[str]] | None:
        m = COMMAND_RE.match((text or "").strip())
        if not m:
            return None
        command, rest = m.group(1), (m.group(2) or "").strip()
        return command, rest.split()

    def _authorized(self, actor: Actor) -> bool:
        return actor.qq == self.policy.owner_qq or actor.role in {"owner", "admin"} or actor.is_group_admin

    def execute(self, text: str, actor: Actor, target: str = "", minutes: int | None = None) -> dict:
        parsed = self.parse(text)
        if not parsed:
            return {"ok": False, "error": "unknown_command"}
        command, args = parsed
        if not self.policy.enabled:
            return {"ok": False, "error": "disabled"}
        if not self._authorized(actor):
            return {"ok": False, "error": "permission_denied"}
        if command in {"踢人", "禁言", "解禁"}:
            target = target or (args[0].lstrip("@") if args else "")
            if not target:
                return {"ok": False, "error": "missing_target"}
            if target == self.policy.owner_qq:
                return {"ok": False, "error": "cannot_target_owner"}
        if command == "禁言":
            if minutes is None:
                try:
                    minutes = int(args[-1]) if args and args[-1].isdigit() else None
                except ValueError:
                    minutes = None
            if minutes is None or minutes <= 0:
                return {"ok": False, "error": "invalid_minutes"}
            if minutes > self.policy.max_ban_minutes:
                return {"ok": False, "error": "ban_too_long"}
        if command == "群公告":
            content = " ".join(args)
            if not content:
                return {"ok": False, "error": "empty_notice"}
            if len(content) > self.policy.notice_max_chars:
                return {"ok": False, "error": "notice_too_long"}
        result = {"ok": True, "action": command, "target": target, "minutes": minutes, "by": actor.qq}
        self.journal.append(result)
        return result


def demo() -> None:
    admin = GroupAdmin(AdminPolicy(max_ban_minutes=60))
    owner = Actor("10001", "owner")
    member = Actor("20002", "member")
    for text, actor in [("/禁言 @20002 10", owner), ("/禁言 @20002 90", owner), ("/踢人 @20002", member), ("/群公告 今晚九点开黑", owner), ("/撤回", owner)]:
        print(text, "=>", admin.execute(text, actor))
    print("journal:", len(admin.journal))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="dafeiyu group admin commands")
    ap.add_argument("command", nargs="?", default="demo", choices=["demo"])
    ap.parse_args(argv)
    demo()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
