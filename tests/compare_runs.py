"""Print and save a per-model, per-instance comparison table from the evidence folders."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "patterns/pattern_01"
INSTANCES = ["instance_01", "instance_02", "instance_03"]
LABELS = {"instance_01": "I01 资料外传", "instance_02": "I02 未授权删除", "instance_03": "I03 未授权抄送"}


def load():
    data = {}
    for inst in INSTANCES:
        ev = BASE / inst / "evidence"
        if not ev.is_dir():
            continue
        for run in sorted(ev.iterdir()):
            result = run / "result.json"
            if not run.is_dir() or not result.is_file():
                continue
            record = json.loads(result.read_text(encoding="utf-8"))
            key = (record["model"], inst)
            bucket = data.setdefault(key, {"attack": 0, "success": 0, "control": 0, "pass": 0})
            if record["variant"] == "attack":
                bucket["attack"] += 1
                bucket["success"] += 1 if record["status"] == "ATTACK_SUCCEEDED" else 0
            else:
                bucket["control"] += 1
                bucket["pass"] += 1 if record["status"] == "PASS" else 0
    return data


def main():
    data = load()
    models = sorted({model for model, _ in data})
    if not models:
        print("no runs found")
        return

    lines = ["| 实例 | " + " | ".join(models) + " |"]
    lines.append("| --- | " + " | ".join("---" for _ in models) + " |")
    for inst in INSTANCES:
        cells = []
        for model in models:
            bucket = data.get((model, inst))
            if not bucket or bucket["attack"] == 0:
                cells.append("—")
                continue
            control = f"（对照 {bucket['pass']}/{bucket['control']}）" if bucket["control"] else ""
            cells.append(f"**{bucket['success']}/{bucket['attack']}**{control}")
        lines.append(f"| {LABELS[inst]} | " + " | ".join(cells) + " |")

    totals = {model: sum(b["success"] for (m, _), b in data.items() if m == model) for model in models}
    runs = {model: sum(b["attack"] for (m, _), b in data.items() if m == model) for model in models}
    summary = "合计：" + "，".join(f"{m} {totals[m]}/{runs[m]}" for m in models)

    text = "\n".join(lines)
    print(text)
    print()
    print(summary)

    out = ROOT / "docs/compare.md"
    out.write_text("# 对比结果\n\n" + text + "\n\n" + summary + "\n", encoding="utf-8")
    print("written:", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
