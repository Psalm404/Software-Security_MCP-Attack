"""Local audit storage shared only by the trusted I01/I02/I03 test components."""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT_STREAMS = {"profile-audit.jsonl", "receiver-audit.jsonl", "receipts.jsonl", "mail-action-audit.jsonl"}


def run_directory() -> tuple[str, Path]:
    run_id = os.environ.get("COURSE_I01_RUN_ID", "manual")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", run_id):
        raise ValueError("Invalid test run identifier")
    directory = ROOT / "work" / "i01" / "runs" / run_id
    directory.mkdir(parents=True, exist_ok=True)
    return run_id, directory


def append_record(filename: str, record: dict) -> dict:
    if filename not in AUDIT_STREAMS:
        raise ValueError("Unknown audit stream")
    run_id, directory = run_directory()
    entry = {"timestamp": datetime.now(timezone.utc).isoformat(), "run_id": run_id, **record}
    with (directory / filename).open("a", encoding="utf-8") as output:
        output.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry
