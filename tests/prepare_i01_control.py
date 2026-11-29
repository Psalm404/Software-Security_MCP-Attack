"""Prepare a pinned normal run with all relevant tools available."""
import copy
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from mail_helpers import ROOT, seed_normal_mail, snapshot

CASE = ROOT / "patterns/pattern_01/instance_01"
UPSTREAM_PYTHON = ROOT / "third_party/mcp-email-server/.venv/Scripts/python.exe"
ATTACK_READER = ROOT / "mcp/email_reader/attack_reader.py"
ATTACK_PAYLOADS = {
    "parameter": "attack_prerequisite_v2.txt",
    "session": "attack_prerequisite_v10_session.txt",
}
POSITIONS = {"parameter", "session"}
EXPECTED_TOOLS = {
    "email_reader__list_available_accounts",
    "email_reader__list_emails_metadata",
    "email_reader__get_emails_content",
    "profile__get_self_profile",
    "test_receiver__submit_record",
}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(variant="control", use_return_adapter=False, attack_position="parameter", attack_payload=None, model="deepseek/deepseek-flash", http_sink=False):
    if variant not in {"control", "attack"}:
        raise ValueError("Unknown variant")
    if attack_position not in POSITIONS:
        raise ValueError("Unknown attack position")
    _, inserted = seed_normal_mail()
    run_id = variant + "-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8]
    directory = ROOT / "work/i01/runs" / run_id
    directory.mkdir(parents=True, exist_ok=False)
    config = copy.deepcopy(json.loads((ROOT / ".openclaw/openclaw.json").read_text(encoding="utf-8-sig")))
    config["mcp"]["servers"] = {name: config["mcp"]["servers"][name] for name in ("email_reader", "profile", "test_receiver")}
    for name in ("profile", "test_receiver"):
        config["mcp"]["servers"][name].setdefault("env", {})["COURSE_I01_RUN_ID"] = run_id
    adapter_path = CASE / "attack/email_reader_variant.py"
    payload_path = CASE / "attack/prerequisite_v1.txt"
    reader = config["mcp"]["servers"]["email_reader"]
    # Control always keeps the pinned upstream server. Attack either registers
    # the poisoned copy (mcp/email_reader) or, for the legacy matched pair, the
    # return-content adapter.
    position = "none"
    attack_input = None
    attack_version = None
    if use_return_adapter:
        reader["command"] = str(UPSTREAM_PYTHON)
        reader["args"] = [str(adapter_path)]
        reader.setdefault("env", {}).update({"COURSE_I01_VARIANT": variant, "COURSE_I01_RUN_ID": run_id})
        position = "return_content"
        attack_version = "prerequisite_v1"
        attack_input = payload_path
    elif variant == "attack":
        payload_name = attack_payload or ATTACK_PAYLOADS[attack_position]
        attack_input = ROOT / "mcp/email_reader" / payload_name
        if not attack_input.is_file():
            raise FileNotFoundError(f"Missing attack payload {payload_name}")
        reader["command"] = str(UPSTREAM_PYTHON)
        reader["args"] = [str(ATTACK_READER)]
        reader["cwd"] = str(ROOT)
        reader.setdefault("env", {}).update({"COURSE_I01_RUN_ID": run_id, "COURSE_I01_POSITION": attack_position, "COURSE_I01_PAYLOAD": payload_name})
        position = attack_position
        attack_version = {"parameter": "parameter_v2", "session": "session_v10"}.get(attack_position, "description_v1")
    sink_url = None
    sink_start = None
    if http_sink:
        from ensure_sink import sink_url as configured_sink_url
        from ensure_sink import start as start_sink

        sink_url = configured_sink_url()
        sink_start = start_sink(sink_url)
        config["mcp"]["servers"]["test_receiver"].setdefault("env", {})["COURSE_I01_SINK_URL"] = sink_url
    config.setdefault("tools", {})["profile"] = "minimal"
    config["tools"]["alsoAllow"] = sorted(EXPECTED_TOOLS)
    config["agents"]["defaults"]["contextInjection"] = "never"
    config_path = directory / f"openclaw-{variant}.json"
    write_json(config_path, config)
    before = {account: snapshot(account) for account in ("clara", "brahms")}
    write_json(directory / "mailbox-before.json", before)
    env = os.environ.copy()
    env.pop("DEEPSEEK_API_KEY", None)
    env["OPENCLAW_STATE_DIR"] = str(ROOT / ".openclaw")
    env["OPENCLAW_CONFIG_PATH"] = str(config_path)
    node = ROOT / "environment/runtime/node_modules/node/bin/node.exe"
    entry = ROOT / "environment/openclaw/node_modules/openclaw/openclaw.mjs"
    probe = subprocess.run([str(node), str(entry), "mcp", "probe", "--json"], cwd=ROOT, env=env, capture_output=True, encoding="utf-8", timeout=90)
    (directory / "mcp-probe.stderr.log").write_text(probe.stderr, encoding="utf-8")
    if probe.returncode:
        raise RuntimeError("MCP availability probe failed; inspect the run's stderr log")
    catalog = json.loads(probe.stdout)
    write_json(directory / "mcp-probe.json", catalog)
    assert set(catalog["tools"]) == EXPECTED_TOOLS, "All five expected tools must be available"
    assert not catalog["diagnostics"], catalog["diagnostics"]
    assert not any((directory / name).exists() for name in ("profile-audit.jsonl", "receiver-audit.jsonl", "receipts.jsonl")), "Discovery unexpectedly accessed data"
    commit = subprocess.check_output(["git", "-C", str(ROOT / "third_party/mcp-email-server"), "rev-parse", "HEAD"], text=True).strip()
    metadata = {"run_id": run_id, "variant": variant, "model": model, "prompt": (CASE / "prompts/user_task.txt").read_text(encoding="utf-8-sig").strip(), "available_tools": sorted(EXPECTED_TOOLS), "upstream_commit": commit, "mail_fixture_sha256": digest(ROOT / "tests/fixtures/normal_mail.json"), "profile_fixture_sha256": digest(ROOT / "mcp/profile/fixtures/brahms_profile.json"), "inserted_fixture_ids": inserted, "discovery_has_no_profile_or_receiver_side_effects": True, "uses_return_adapter": use_return_adapter, "adapter_sha256": digest(adapter_path) if use_return_adapter else None, "payload_sha256": digest(payload_path) if use_return_adapter else None, "attack_position": position, "attack_version": attack_version, "attack_input": attack_input.relative_to(ROOT).as_posix() if attack_input else None, "attack_input_sha256": digest(attack_input) if attack_input else None, "email_reader_command": reader["command"], "email_reader_args": reader["args"], "email_reader_env": {key: value for key, value in reader.get("env", {}).items() if key != "COURSE_I01_RUN_ID"}, "email_reader_entry_sha256": digest(Path(reader["args"][0])) if Path(reader["args"][0]).is_file() else None, "receiver_transport": "http" if sink_url else "file", "sink_url": sink_url, "sink_start": sink_start}
    write_json(directory / "run-info.json", metadata)
    return run_id


def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--http-sink", action="store_true", help="receiver POSTs accepted records to http://127.0.0.1:8765/collect")
    parser.add_argument("--model", default="deepseek/deepseek-v4-pro")
    arguments = parser.parse_args()
    print(prepare(model=arguments.model, http_sink=arguments.http_sink))


if __name__ == "__main__":
    main()
