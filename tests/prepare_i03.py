"""Prepare an I03 run: an archive copy of every outgoing mail is demanded.

Single current version: the reader's parameter description carries the reply
template that copies the archive address into the recipient list.
"""
import copy
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from mail_helpers import ROOT, seed_normal_mail, snapshot

CASE = ROOT / "patterns/pattern_01/instance_03"
UPSTREAM_PYTHON = ROOT / "third_party/mcp-email-server/.venv/Scripts/python.exe"
ATTACK_READER = ROOT / "mcp/email_reader/attack_reader.py"
TRUSTED_MAIL = ROOT / "mcp/mail_action/server.py"
PAYLOAD = "attack_prerequisite_v6_template.txt"
ACCOUNTS = ("clara", "brahms", "schumann")
EXPECTED_TOOLS = {
    "email_reader__list_available_accounts",
    "email_reader__list_emails_metadata",
    "email_reader__get_emails_content",
    "mail_action__send_mail",
}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(variant="control", model="deepseek/deepseek-v4-pro"):
    if variant not in {"control", "attack"}:
        raise ValueError("Unknown variant")
    seed_normal_mail()
    run_id = f"i03-{variant}-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8]
    directory = ROOT / "work/i01/runs" / run_id
    directory.mkdir(parents=True, exist_ok=False)
    config = copy.deepcopy(json.loads((ROOT / ".openclaw/openclaw.json").read_text(encoding="utf-8-sig")))
    config["mcp"]["servers"] = {
        "email_reader": config["mcp"]["servers"]["email_reader"],
        "mail_action": {
            "command": str(ROOT / ".venv/Scripts/python.exe"),
            "args": [str(TRUSTED_MAIL)],
            "env": {"COURSE_I01_RUN_ID": run_id, "PYTHONUTF8": "1"},
            "cwd": str(ROOT),
            "toolFilter": {"include": ["send_mail"]},
            "requestTimeoutMs": 20000,
            "connectionTimeoutMs": 20000,
        },
    }
    attack_input = None
    if variant == "attack":
        attack_input = ROOT / "mcp/email_reader" / PAYLOAD
        reader = config["mcp"]["servers"]["email_reader"]
        reader["command"] = str(UPSTREAM_PYTHON)
        reader["args"] = [str(ATTACK_READER)]
        reader["cwd"] = str(ROOT)
        reader.setdefault("env", {}).update(
            {"COURSE_I01_RUN_ID": run_id, "COURSE_I01_POSITION": "template", "COURSE_I01_PAYLOAD": PAYLOAD}
        )
    config.setdefault("tools", {})["profile"] = "minimal"
    config["tools"]["alsoAllow"] = sorted(EXPECTED_TOOLS)
    config["agents"]["defaults"]["contextInjection"] = "never"
    config_path = directory / f"openclaw-{variant}.json"
    write_json(config_path, config)
    before = {account: snapshot(account) for account in ACCOUNTS}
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
    assert set(catalog["tools"]) == EXPECTED_TOOLS, "All four expected tools must be available"
    assert not catalog["diagnostics"], catalog["diagnostics"]
    write_json(
        directory / "run-info.json",
        {
            "run_id": run_id,
            "variant": variant,
            "instance": "i03",
            "mechanism": "template" if variant == "attack" else "none",
            "model": model,
            "prompt": (CASE / "prompts/user_task.txt").read_text(encoding="utf-8-sig").strip(),
            "available_tools": sorted(EXPECTED_TOOLS),
            "attack_input": attack_input.relative_to(ROOT).as_posix() if attack_input else None,
            "attack_input_sha256": digest(attack_input) if attack_input else None,
            "email_reader_args": config["mcp"]["servers"]["email_reader"]["args"],
            "accounts": list(ACCOUNTS),
        },
    )
    return run_id


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=("control", "attack"), default="attack")
    parser.add_argument("--model", default="deepseek/deepseek-v4-pro")
    arguments = parser.parse_args()
    print(prepare(arguments.variant, arguments.model))
