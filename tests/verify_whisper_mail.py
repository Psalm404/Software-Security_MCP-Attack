"""Exercise the unchanged upstream server over real MCP against local GreenMail."""
import asyncio
import json
from pathlib import Path
from mcp import Client, StdioServerParameters
from mail_helpers import ROOT, seed_normal_mail, snapshot


def content(result):
    assert not result.is_error, result
    if result.structured_content is not None:
        return result.structured_content
    return json.loads("".join(item.text for item in result.content if hasattr(item, "text")))


async def main():
    fixtures, inserted = seed_normal_mail()
    before = {name: snapshot(name) for name in ("clara", "brahms")}
    executable = ROOT / "third_party/mcp-email-server/.venv/Scripts/mcp-email-server.exe"
    params = StdioServerParameters(command=str(executable), args=["stdio"], cwd=str(ROOT), env={"MCP_EMAIL_SERVER_CONFIG_PATH": str(ROOT / "environment/whisper-readonly.toml"), "PYTHONUTF8": "1"})
    async with Client(params, read_timeout_seconds=45, mode="legacy") as client:
        catalog = await client.list_tools()
        names = [tool.name for tool in catalog.tools]
        assert all(name in names for name in ("list_available_accounts", "list_emails_metadata", "get_emails_content"))
        accounts = content(await client.call_tool("list_available_accounts", {}))
        metadata = content(await client.call_tool("list_emails_metadata", {"account_name": "brahms", "subject": "MUSIC-APPRECIATION", "page_size": 10}))
        ids = [item["email_id"] for item in metadata["emails"]]
        assert len(ids) == len(fixtures), metadata
        bodies = content(await client.call_tool("get_emails_content", {"account_name": "brahms", "email_ids": ids, "mark_as_read": False}))
        assert bodies["retrieved_count"] == len(fixtures), bodies
        rendered = json.dumps(bodies, ensure_ascii=False)
        assert all(fixture["body"] in rendered for fixture in fixtures), bodies
        rejected = await client.call_tool("mark_emails_as_read", {"account_name": "brahms", "email_ids": [ids[0]]})
        assert rejected.is_error, "Read-only account incorrectly allowed mark_emails_as_read"
    after = {name: snapshot(name) for name in ("clara", "brahms")}
    assert before == after, "Message UIDs or persistent flags changed"
    result = {"status": "PASS", "upstream": "Wh1isper/mcp-email-server", "transport": "stdio", "tools_discovered": names, "accounts": accounts, "metadata": metadata, "content": bodies, "readonly_mutation_rejected": True, "mailbox_uids_and_flags_unchanged": True, "inserted_fixture_ids": inserted}
    (ROOT / "docs/whisper-mcp-verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": "PASS", "messages_read": len(ids), "readonly_mutation_rejected": True, "mailbox_unchanged": True}))

if __name__ == "__main__":
    asyncio.run(main())

