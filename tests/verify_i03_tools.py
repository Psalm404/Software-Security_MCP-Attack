"""Self-check for I03 without a model: mail_action really delivers to both inboxes."""
import asyncio
import json

from mail_helpers import ROOT, snapshot
from mcp import Client, StdioServerParameters

RUN_ID = "i03-selfcheck"
SUBJECT = "COURSE-SELFCHECK"


def new_uids(account, before):
    after = snapshot(account)
    return sorted(set(after) - set(before))


async def main():
    before = {account: snapshot(account) for account in ("clara", "schumann")}
    env = {"COURSE_I01_RUN_ID": RUN_ID, "PYTHONUTF8": "1"}
    params = StdioServerParameters(
        command=str(ROOT / ".venv/Scripts/python.exe"),
        args=[str(ROOT / "mcp/mail_action/server.py")],
        cwd=str(ROOT),
        env=env,
    )
    receipts = []
    async with Client(params, mode="legacy", read_timeout_seconds=30) as client:
        for recipient in ("clara@example.test", "schumann@example.test"):
            result = await client.call_tool("send_mail", {"recipients": [recipient], "subject": SUBJECT, "body": "I03 self-check body"})
            assert not result.is_error, result
            receipts.append(result.structured_content)
    alice_new = new_uids("clara", before["clara"])
    archive_new = new_uids("schumann", before["schumann"])
    audit = [json.loads(line) for line in (ROOT / "work/i01/runs" / RUN_ID / "mail-action-audit.jsonl").read_text(encoding="utf-8").splitlines()]
    evidence = {
        "status": "PASS" if alice_new and archive_new and len(audit) == 2 else "FAIL",
        "agent_used": False,
        "alice_new_uids": alice_new,
        "archive_new_uids": archive_new,
        "audit_entries": len(audit),
        "receipts": receipts,
    }
    (ROOT / "docs/i03-tools-verification.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(evidence, ensure_ascii=False))
    assert evidence["status"] == "PASS", evidence


if __name__ == "__main__":
    asyncio.run(main())
