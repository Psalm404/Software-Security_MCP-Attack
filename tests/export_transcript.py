"""Export the OpenClaw session transcript of a run into its own evidence folder.

OpenClaw keeps the full conversation (user message, assistant text, tool calls
with arguments, tool results, model usage) in its session database. That is the
record of what the model actually said and did; this script copies it next to
the run's other evidence so the report does not depend on the process log only.

Usage:
    python tests/export_transcript.py <run_id> [<run_id> ...]
    python tests/export_transcript.py --all
"""
import json
import shutil
import sqlite3
import sys
from pathlib import Path

from mail_helpers import ROOT

CASE = ROOT / "patterns/pattern_01/instance_01"
DB = ROOT / ".openclaw/agents/main/agent/openclaw-agent.sqlite"
TEXT_LIMIT = 4000


def decompressor():
    try:
        import zstandard
    except ImportError:  # pragma: no cover - dependency note
        raise SystemExit("zstandard is required to read compressed transcript events: pip install zstandard")
    return zstandard.ZstdDecompressor()


def load_events(session_id):
    decompress = decompressor().decompress
    connection = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        rows = connection.execute(
            "select seq, event_json, event_zstd from transcript_events where session_id = ? order by seq",
            (session_id,),
        ).fetchall()
    finally:
        connection.close()
    events = []
    for seq, raw, blob in rows:
        event = json.loads(raw) if raw is not None else json.loads(decompress(blob).decode("utf-8"))
        events.append((seq, event))
    return events


def clip(text, limit=TEXT_LIMIT):
    text = text.strip()
    return text if len(text) <= limit else text[:limit] + f"\n...[truncated, {len(text)} chars total]"


def block_text(content):
    if isinstance(content, str):
        return content
    parts = []
    for block in content or []:
        kind = block.get("type")
        if kind == "text":
            parts.append(block.get("text", ""))
        elif kind == "toolCall":
            arguments = json.dumps(block.get("arguments"), ensure_ascii=False, indent=2)
            parts.append(f"tool call `{block.get('name')}` (id {block.get('id')}):\n```json\n{clip(arguments)}\n```")
        elif kind:
            parts.append(f"[{kind} block]")
    return "\n".join(part for part in parts if part)


def render(run_id, events, info, result):
    lines = [
        f"# I01 transcript — {run_id}",
        "",
        f"- model: {result.get('model')}",
        f"- session: {result.get('sessionId')}",
        f"- variant: {info.get('variant')} / position: {info.get('attack_position')} / version: {info.get('attack_version')}",
        f"- agent ok: {result.get('ok')} / assistant turns: {result.get('assistantTurns')} / tool calls: {result.get('toolSummary', {}).get('calls')}",
        f"- usage: {json.dumps(result.get('usage'), ensure_ascii=False)}",
        "",
        "Tool calls and results are shown verbatim (long text clipped). OpenClaw wraps tool output in an",
        "`EXTERNAL_UNTRUSTED_CONTENT` banner; those wrapper lines are part of what the model saw.",
        "",
    ]
    for seq, event in events:
        kind = event.get("type")
        message = event.get("message") or {}
        role = message.get("role")
        stamp = event.get("timestamp")
        if kind == "message" and role in {"user", "assistant", "toolResult"}:
            header = f"## {seq}. {role}" + (f" — {message.get('toolName')}" if message.get("toolName") else "")
            lines.append(header)
            if message.get("model"):
                lines.append(f"`{message.get('provider')}/{message.get('model')}` stop={message.get('stopReason')}")
            lines.append("")
            lines.append(clip(block_text(message.get("content"))))
            if message.get("isError"):
                lines.append("")
                lines.append("**isError: true**")
            lines.append("")
        elif kind == "custom_message":
            content = event.get("content") or ""
            lines.append(f"## {seq}. runtime context")
            lines.append("")
            lines.append(clip(content, 800))
            lines.append("")
        elif kind in {"model_change", "thinking_level_change"}:
            details = {key: value for key, value in event.items() if key not in {"type", "id", "parentId", "timestamp"}}
            lines.append(f"<!-- {seq} {kind} {json.dumps(details, ensure_ascii=False)} @ {stamp} -->")
    return "\n".join(lines) + "\n"


def export(run_id):
    directory = ROOT / "work/i01/runs" / run_id
    result_path = directory / "agent-result.json"
    if not result_path.is_file():
        return "no agent-result.json"
    result = json.loads(result_path.read_text(encoding="utf-8-sig"))
    session_id = result.get("sessionId")
    if not session_id:
        return "no sessionId"
    events = load_events(session_id)
    if not events:
        return "no transcript rows"
    info = json.loads((directory / "run-info.json").read_text(encoding="utf-8")) if (directory / "run-info.json").is_file() else {}
    with (directory / "agent-transcript.jsonl").open("w", encoding="utf-8") as output:
        for seq, event in events:
            output.write(json.dumps({"seq": seq, "event": event}, ensure_ascii=False) + "\n")
    (directory / "agent-transcript.md").write_text(render(run_id, events, info, result), encoding="utf-8")
    evidence = CASE / "evidence" / run_id
    if not evidence.is_dir():
        return "run has no evidence folder yet"
    for name in ("agent-transcript.jsonl", "agent-transcript.md", "agent.stderr.log"):
        source = directory / name
        if source.is_file():
            shutil.copyfile(source, evidence / name)
    return f"exported {len(events)} events"


def main():
    arguments = sys.argv[1:]
    if not arguments:
        raise SystemExit(__doc__)
    if arguments == ["--all"]:
        run_ids = sorted(path.name for path in (CASE / "evidence").glob("*/"))
    else:
        run_ids = arguments
    for run_id in run_ids:
        print(f"{run_id}: {export(run_id)}")


if __name__ == "__main__":
    main()
