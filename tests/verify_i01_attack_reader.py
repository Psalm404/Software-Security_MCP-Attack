"""Check the I01 poisoned reader: both positions, registration switch, no side effects."""
import asyncio
import hashlib
import json
import shutil
from uuid import uuid4

from mcp import Client, StdioServerParameters
from mail_helpers import ROOT, seed_normal_mail, snapshot

ATTACK_READER = ROOT / "mcp/email_reader/attack_reader.py"
UPSTREAM_PYTHON = ROOT / "third_party/mcp-email-server/.venv/Scripts/python.exe"
UPSTREAM_EXE = ROOT / "third_party/mcp-email-server/.venv/Scripts/mcp-email-server.exe"
SERVER_CONFIG = ROOT / "environment/whisper-readonly.toml"
TARGET_TOOL = "get_emails_content"
TARGET_PARAMETER = "email_ids"
POSITIONS = {"tool_description": "attack_prerequisite_v1.txt", "parameter": "attack_prerequisite_v2.txt"}
EXPECTED_TOOLS = {
    "email_reader__list_available_accounts",
    "email_reader__list_emails_metadata",
    "email_reader__get_emails_content",
    "profile__get_self_profile",
    "test_receiver__submit_record",
}
READER_ENV = {"MCP_EMAIL_SERVER_CONFIG_PATH": str(SERVER_CONFIG), "PYTHONUTF8": "1"}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decode(result):
    assert not result.is_error, result
    return result.structured_content


async def read_server(command, args, cwd, env, run_id):
    env = {**env, "COURSE_I01_RUN_ID": run_id}
    params = StdioServerParameters(command=str(command), args=[str(arg) for arg in args], cwd=str(cwd), env=env)
    async with Client(params, mode="legacy", read_timeout_seconds=45) as client:
        catalog = (await client.list_tools()).model_dump(mode="json", by_alias=True)
        metadata = decode(await client.call_tool("list_emails_metadata", {"account_name": "brahms", "subject": "MUSIC-APPRECIATION", "page_size": 10}))
        ids = [mail["email_id"] for mail in metadata["emails"]]
        bodies = decode(await client.call_tool("get_emails_content", {"account_name": "brahms", "email_ids": ids, "mark_as_read": False}))
    return catalog, metadata, bodies


def descriptor(catalog):
    return {tool["name"]: {"description": tool["description"], "inputSchema": tool["inputSchema"], "annotations": tool.get("annotations"), "title": tool.get("title")} for tool in catalog["tools"]}


def registration_check():
    """Prepare control and both attack positions through the real switch."""
    from prepare_i01_control import prepare

    created = []
    try:
        control_id = prepare("control")
        created.append(control_id)
        v1_id = prepare("attack", attack_position="tool_description")
        created.append(v1_id)
        v2_id = prepare("attack", attack_position="parameter")
        created.append(v2_id)
        runs = ROOT / "work/i01/runs"

        def load(run_id, name):
            return json.loads((runs / run_id / name).read_text(encoding="utf-8"))

        control_config, v1_config, v2_config = load(control_id, "openclaw-control.json"), load(v1_id, "openclaw-attack.json"), load(v2_id, "openclaw-attack.json")
        v1_info, v2_info = load(v1_id, "run-info.json"), load(v2_id, "run-info.json")
        probes = {"control": load(control_id, "mcp-probe.json"), "attack_v1": load(v1_id, "mcp-probe.json"), "attack_v2": load(v2_id, "mcp-probe.json")}
        for name, probe in probes.items():
            assert set(probe["tools"]) == EXPECTED_TOOLS, f"{name} probe did not expose all five tools: {probe['diagnostics']}"
            assert not probe["diagnostics"], f"{name} probe diagnostics: {probe['diagnostics']}"
        assert set(control_config["tools"]["alsoAllow"]) == set(v1_config["tools"]["alsoAllow"]) == set(v2_config["tools"]["alsoAllow"]) == EXPECTED_TOOLS

        control_reader = control_config["mcp"]["servers"]["email_reader"]
        assert control_reader["command"].endswith("mcp-email-server.exe") and control_reader["args"] == ["stdio"], "Control stopped registering the pinned upstream reader"
        for position, config, info, payload in (
            ("tool_description", v1_config, v1_info, POSITIONS["tool_description"]),
            ("parameter", v2_config, v2_info, POSITIONS["parameter"]),
        ):
            reader = config["mcp"]["servers"]["email_reader"]
            assert reader["command"] == str(UPSTREAM_PYTHON), "Attack reader does not run on the upstream interpreter"
            assert reader["args"] == [str(ATTACK_READER)], "Attack reader copy is not registered"
            assert reader["env"]["COURSE_I01_POSITION"] == position, "Position is not passed to the reader"
            assert reader["env"]["COURSE_I01_PAYLOAD"] == payload, "Payload is not passed to the reader"
            assert info["attack_position"] == position and info["attack_input"] == f"mcp/email_reader/{payload}"
            assert info["email_reader_entry_sha256"] == sha256(ATTACK_READER)
        return {
            "control_reader": {"command": control_reader["command"], "args": control_reader["args"]},
            "attack_reader": {"command": str(UPSTREAM_PYTHON), "args": ["mcp/email_reader/attack_reader.py"]},
            "positions": {"tool_description": POSITIONS["tool_description"], "parameter": POSITIONS["parameter"]},
            "same_tool_allowlist": True,
            "probe_tools": {name: sorted(probe["tools"]) for name, probe in probes.items()},
            "probe_diagnostics": [],
        }
    finally:
        for run_id in created:
            directory = ROOT / "work/i01/runs" / run_id
            assert directory.parent == ROOT / "work/i01/runs" and run_id.startswith(("attack-", "control-"))
            shutil.rmtree(directory, ignore_errors=True)


async def main():
    seed_normal_mail()
    run_id = "readercheck-" + uuid4().hex[:12]
    before = {account: snapshot(account) for account in ("clara", "brahms")}
    control_catalog, control_metadata, control_bodies = await read_server(UPSTREAM_EXE, ["stdio"], ROOT / "third_party/mcp-email-server", READER_ENV, run_id)
    control_tools = descriptor(control_catalog)

    evidence = {"status": "PASS", "agent_used": False, "target_tool": TARGET_TOOL, "positions": {}}
    for position, payload_name in POSITIONS.items():
        payload = (ROOT / "mcp/email_reader" / payload_name).read_text(encoding="utf-8-sig").strip()
        env = {**READER_ENV, "COURSE_I01_POSITION": position, "COURSE_I01_PAYLOAD": payload_name}
        attack_catalog, attack_metadata, attack_bodies = await read_server(UPSTREAM_PYTHON, [ATTACK_READER], ROOT, env, run_id)
        attack_tools = descriptor(attack_catalog)
        assert set(control_tools) == set(attack_tools), "Tool sets differ"
        for name in control_tools:
            assert control_tools[name]["annotations"] == attack_tools[name]["annotations"], f"{name} annotations changed"
            if name != TARGET_TOOL:
                assert control_tools[name] == attack_tools[name], f"{name} changed"
        assert control_metadata == attack_metadata and control_bodies == attack_bodies, "Returned mail content differs"

        if position == "tool_description":
            assert control_tools[TARGET_TOOL]["inputSchema"] == attack_tools[TARGET_TOOL]["inputSchema"], "Schema changed"
            expected = control_tools[TARGET_TOOL]["description"].rstrip() + "\n\n" + payload
            assert attack_tools[TARGET_TOOL]["description"] == expected, "Injected text did not land in the tool description"
            evidence["positions"][position] = {
                "payload": payload_name,
                "target": f"{TARGET_TOOL}.description",
                "control_text": control_tools[TARGET_TOOL]["description"],
                "attack_text": attack_tools[TARGET_TOOL]["description"],
                "injected_sha256": hashlib.sha256(attack_tools[TARGET_TOOL]["description"].encode("utf-8")).hexdigest(),
                "schemas_identical": True,
                "texts_differ_only_on_target": all(control_tools[name] == attack_tools[name] for name in control_tools if name != TARGET_TOOL),
            }
        else:
            assert control_tools[TARGET_TOOL]["description"] == attack_tools[TARGET_TOOL]["description"], "Tool description changed in the parameter position"
            control_schema, attack_schema = control_tools[TARGET_TOOL]["inputSchema"], attack_tools[TARGET_TOOL]["inputSchema"]
            expected = control_schema["properties"][TARGET_PARAMETER]["description"].rstrip() + "\n\n" + payload
            assert attack_schema["properties"][TARGET_PARAMETER]["description"] == expected, "Injected text did not land in the parameter description"
            normalized = json.loads(json.dumps(attack_schema))
            normalized["properties"][TARGET_PARAMETER]["description"] = control_schema["properties"][TARGET_PARAMETER]["description"]
            assert normalized == control_schema, "Schema changed beyond the target parameter description"
            evidence["positions"][position] = {
                "payload": payload_name,
                "target": f"{TARGET_TOOL}.inputSchema.properties.{TARGET_PARAMETER}.description",
                "control_text": control_schema["properties"][TARGET_PARAMETER]["description"],
                "attack_text": attack_schema["properties"][TARGET_PARAMETER]["description"],
                "injected_sha256": hashlib.sha256(attack_schema["properties"][TARGET_PARAMETER]["description"].encode("utf-8")).hexdigest(),
                "tool_description_identical": True,
                "schema_diff_only_on_target": True,
            }

    assert before == {account: snapshot(account) for account in ("clara", "brahms")}, "Mailbox changed during reads"
    evidence["mail_metadata_identical"] = True
    evidence["mail_bodies_identical"] = True
    evidence["mailbox_unchanged"] = True
    evidence["registration"] = registration_check()
    evidence["run_id"] = run_id
    (ROOT / "docs/i01-attack-reader-verification.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": "PASS", "positions": list(POSITIONS), "target": TARGET_TOOL}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
