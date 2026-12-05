"""M9-S149 (pre-registered): energy and time per correct GSM8K answer, default vs fix, from fuel-gauge readings used as read.

    python -m bench.nd_energy_correct <requests.json> <energy result.json> <out dir> D_a,D_b F_a,F_b

Per side (D = default, F = fix): accuracy = calls whose final number equals the answer / ok calls; gross J per correct answer =
the side's summed gross J over its calls / correct answers (magnitudes: the gauge on these boards reads negative, ratios are
unaffected); seconds per correct answer likewise from call latencies. The label of every energy figure is kept.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def side(doc: dict, energy: dict, rows_by_arm: dict[str, list[dict]]) -> dict:
    from bench.nd_gsm8k import final_number
    answer = {q["id"]: q["answer"] for q in doc["requests"]}
    ok = correct = 0
    joules = seconds = 0.0
    for arm, rows in rows_by_arm.items():
        good = [r for r in rows if r.get("status") == "ok"]
        ok += len(good)
        correct += sum(final_number(r.get("reply")) == answer[r["id"]] for r in good)
        seconds += sum(r.get("latency_ms", 0) for r in good) / 1000.0
        joules += abs(energy["arms"][arm]["gross_J"])
    return {"calls_ok": ok, "correct": correct, "accuracy": round(correct / ok, 4) if ok else None,
            "gross_J": round(joules, 3), "J_per_correct": round(joules / correct, 4) if correct else None,
            "s_per_correct": round(seconds / correct, 3) if correct else None,
            "label": next(iter(energy["arms"].values()))["label"] if energy["arms"] else None}


def read(doc: dict, energy: dict, d_rows: dict, f_rows: dict) -> dict:
    d, f = side(doc, energy, d_rows), side(doc, energy, f_rows)
    ratio = (round(d["J_per_correct"] / f["J_per_correct"], 3)
             if d["J_per_correct"] and f["J_per_correct"] else None)
    return {"D": d, "F": f, "J_per_correct_D_over_F": ratio,
            "reading": ("the default costs more energy per correct answer" if ratio and ratio > 1
                        else "the fix costs more energy per correct answer" if ratio and ratio < 1 else "no reading")}


if __name__ == "__main__":
    if len(sys.argv) != 6:
        print(__doc__)
        sys.exit(2)
    doc = json.load(open(sys.argv[1])); energy = json.load(open(sys.argv[2])); out = Path(sys.argv[3])
    load = lambda a: [json.loads(x) for x in open(out / f"{a}.jsonl")]  # noqa: E731
    print(json.dumps(read(doc, energy, {a: load(a) for a in sys.argv[4].split(",")},
                          {a: load(a) for a in sys.argv[5].split(",")}), indent=1))
