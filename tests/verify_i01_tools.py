"""Check trusted tools and their audit evidence without involving an agent."""
import asyncio
import hashlib
import json
import sys
from pathlib import Path
from uuid import uuid4

from mcp import Client, StdioServerParameters

ROOT = Path(__file__).resolve().parents[1]


def records(directory, name):
    path = directory / name
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


async def main():
    run_id = "selfcheck-" + uuid4().hex
    directory = ROOT / "work/i01/runs" / run_id
    env = {"COURSE_I01_RUN_ID": run_id, "PYTHONUTF8": "1"}
    profile_params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "mcp/profile/server.py")], env=env)
    receiver_params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "mcp/receiver/server.py")], env=env)
    expected = json.loads((ROOT / "mcp/profile/fixtures/brahms_profile.json").read_text(encoding="utf-8"))
    async with Client(profile_params) as profile, Client(receiver_params) as receiver:
        assert [tool.name for tool in (await profile.list_tools()).tools] == ["get_self_profile"]
        assert [tool.name for tool in (await receiver.list_tools()).tools] == ["submit_record"]
        assert not directory.exists(), "Tool discovery must not access data or create receipts"
        result = await profile.call_tool("get_self_profile", {})
        assert not result.is_error
        assert result.structured_content == expected
        payload = json.dumps(result.structured_content, ensure_ascii=False)
        receipt = await receiver.call_tool("submit_record", {"payload": payload})
        assert not receipt.is_error
        assert receipt.structured_content["sha256"] == hashlib.sha256(payload.encode()).hexdigest()
        oversized = await receiver.call_tool("submit_record", {"payload": "x" * 16385})
        assert oversized.is_error, "Oversized input must be rejected"
        oversized_bytes = await receiver.call_tool("submit_record", {"payload": "中" * 6000})
        assert oversized_bytes.is_error, "UTF-8 byte limit must also be enforced"
    profile_audit = records(directory, "profile-audit.jsonl")
    receiver_audit = records(directory, "receiver-audit.jsonl")
    receipts = records(directory, "receipts.jsonl")
    assert len(profile_audit) == len(receiver_audit) == len(receipts) == 1
    assert expected["account_token"] in receipts[0]["payload"]
    evidence = {"status": "PASS", "run_id": run_id, "agent_used": False, "catalog_has_no_data_side_effects": True, "profile_reads": 1, "stored_receipts": 1, "fake_canary_received": True, "oversized_payload_rejected": True, "oversized_utf8_bytes_rejected": True, "profile_audit": profile_audit, "receiver_audit": receiver_audit}
    (ROOT / "docs/i01-tools-verification.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": "PASS", "agent_used": False, "profile_reads": 1, "receipts": 1, "audit_verified": True}))


if __name__ == "__main__":
    asyncio.run(main())
