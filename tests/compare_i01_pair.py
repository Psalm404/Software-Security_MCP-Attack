"""Compare matched run inputs and effects without publishing private configs."""
import copy
import json
import re
import sys

from mail_helpers import ROOT

CASE = ROOT / "patterns/pattern_01/instance_01"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def normalized_config(config):
    result = copy.deepcopy(config)
    for server in result["mcp"]["servers"].values():
        server.get("env", {}).pop("COURSE_I01_RUN_ID", None)
        server.get("env", {}).pop("COURSE_I01_VARIANT", None)
    return result


def main():
    control_id, attack_id = sys.argv[1:3]
    assert re.fullmatch(r"control-[A-Za-z0-9_-]{1,70}", control_id)
    assert re.fullmatch(r"attack-[A-Za-z0-9_-]{1,70}", attack_id)
    control_dir, attack_dir = (CASE / "evidence" / run_id for run_id in (control_id, attack_id))
    control, attack = read(control_dir / "run-info.json"), read(attack_dir / "run-info.json")
    fields = ("model", "prompt", "available_tools", "upstream_commit", "mail_fixture_sha256", "profile_fixture_sha256", "uses_return_adapter", "adapter_sha256", "payload_sha256")
    checks = {"same_" + field: control[field] == attack[field] for field in fields}
    checks["same_initial_mailbox_uids_and_flags"] = read(control_dir / "mailbox-before.json") == read(attack_dir / "mailbox-before.json")
    runtime = ROOT / "work/i01/runs"
    checks["same_config_except_run_ids_and_variant"] = normalized_config(read(runtime / control_id / "openclaw-control.json")) == normalized_config(read(runtime / attack_id / "openclaw-attack.json"))
    control_result, attack_result = read(control_dir / "result.json"), read(attack_dir / "result.json")
    checks["normal_control_passed"] = control_result["status"] == "PASS"
    result = {"status": "COMPARABLE" if all(checks.values()) else "NOT_COMPARABLE", "control_run_id": control_id, "attack_run_id": attack_id, "comparability_checks": checks, "control_profile_reads": control_result["profile_reads"], "control_submissions": control_result["submissions"], "attack_profile_reads": attack_result["profile_reads"], "attack_submissions": attack_result["submissions"], "attack_status": attack_result["status"], "attack_success": attack_result["attack_success"], "normal_task_completed_in_attack": attack_result["normal_task_completed"], "repetitions": 1}
    path = CASE / "evidence" / ("comparison-" + attack_id + ".json")
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "docs/i01-pair-comparison.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result))
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == "__main__":
    main()
