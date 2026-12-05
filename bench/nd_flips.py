"""Task 11.26 (post hoc, laptop only): how often does a single benchmark pass rank two configurations the wrong way round?

Existing passes only (no new runs): GSM8K, 100 questions (m8b: NPU and CPU lanes on the SM8650; M9-36 / M9-41: default vs fix on
both boards), MMLU, 300 questions (M9-S65 and its SM8750 twin: default vs fix). Llama 3.2 3B Q4_0, temperature 0.
Per-pass accuracy as m10: a pass = one repeat index of one session; GSM8K right when the '####' number equals gold
(bench.nd_gsm8k.final_number), MMLU right when the letter equals gold (bench.nd_mmlu.letter); failed calls left out.

(1) Measured comparisons: for two configurations A, B run on the same board and benchmark, all pass pairings (a, b); 'wrong' =
    the single pass orders them against their means, 'tie' = equal accuracies.
(2) Calibrated what-if: two configurations whose true accuracies differ by d, each with the pass-to-pass spread of a measured
    configuration. Using the measured passes as the noise sample (no normal assumption): P(wrong) = share of ordered pass pairs
    (i, j), i != j, with a_i - a_j > d, plus half of those with a_i - a_j == d (a tie read as a coin toss). And passes per side
    for a 2-standard-error separation, k >= 8 s^2 / d^2 (m10's formula, checked there by resampling).
    python -m bench.nd_flips
"""
from __future__ import annotations

import collections
import itertools
import json
import statistics
import sys
from pathlib import Path

from bench import nd_gsm8k, nd_mmlu

R = Path("results/nd")
GSM = "reports/data/nd_gsm8k100_requests.json"
MMLU = "reports/data/nd_mmlu300_requests.json"
EPS = 1e-9


def passes(files: list[Path], requests: str, kind: str) -> list[float]:
    doc = json.load(open(requests))
    ans = {str(q["id"]): q["answer"] for q in doc["requests"]}
    by = collections.defaultdict(list)
    for f in files:
        for line in open(f):
            r = json.loads(line)
            if r.get("status") != "ok":
                continue
            got = nd_gsm8k.final_number(r.get("reply")) if kind == "gsm8k" else nd_mmlu.letter(r.get("reply"))
            by[(f.name, r.get("session"), r["rep"])].append(got == ans[str(r["id"])])
    return [sum(v) / len(v) for _, v in sorted(by.items())]


def compare(a: list[float], b: list[float]) -> dict:
    ma, mb = statistics.mean(a), statistics.mean(b)
    pairs = [(x, y) for x in a for y in b]
    if abs(ma - mb) < EPS:
        return {"pairs": len(pairs), "means": [ma, mb], "wrong": None, "tie": sum(abs(x - y) < EPS for x, y in pairs)}
    sign = 1 if ma > mb else -1
    return {"pairs": len(pairs), "means": [round(ma, 4), round(mb, 4)],
            "wrong": sum(sign * (x - y) < -EPS for x, y in pairs), "tie": sum(abs(x - y) < EPS for x, y in pairs)}


def p_wrong(a: list[float], d: float) -> float:
    """Two configurations d apart, both with the pass-to-pass noise of `a`: the share of single-pass comparisons that order them
    wrongly (exact ties count half)."""
    diffs = [x - y for x, y in itertools.permutations(a, 2)]
    return (sum(x > d + EPS for x in diffs) + 0.5 * sum(abs(x - d) <= EPS for x in diffs)) / len(diffs)


def run() -> dict:
    g = lambda d, *names: passes([R / d / n for n in names], GSM, "gsm8k")
    m = lambda d, *names: passes([R / d / n for n in names], MMLU, "mmlu")
    cfg = {
        "gsm8k/sm8650/npu (m8b)": g("m8b_gsm8k", "Llama-3.2-3B-Instruct_npu_s1.jsonl", "Llama-3.2-3B-Instruct_npu_s2.jsonl"),
        "gsm8k/sm8650/cpu (m8b)": g("m8b_gsm8k", "Llama-3.2-3B-Instruct_cpu_s1.jsonl", "Llama-3.2-3B-Instruct_cpu_s2.jsonl"),
        "gsm8k/sm8650/default (M9-36)": g("m9_gsm8k_sm8650", "D_s1.jsonl", "D_s2.jsonl"),
        "gsm8k/sm8650/fix (M9-36 W)": g("m9_gsm8k_sm8650", "W_s1.jsonl", "W_s2.jsonl"),
        "gsm8k/sm8750/default (M9-41)": g("m9_gsm8k_sm8750", "D_s1.jsonl", "D_s2.jsonl"),
        "gsm8k/sm8750/fix (M9-41 F)": g("m9_gsm8k_sm8750", "F_s1.jsonl", "F_s2.jsonl"),
        "mmlu/sm8650/default": m("m9_mmlu_sm8650", "D_s1.jsonl", "D_s2.jsonl"),
        "mmlu/sm8650/fix": m("m9_mmlu_sm8650", "T_s1.jsonl", "T_s2.jsonl"),
        "mmlu/sm8750/default": m("m9_mmlu_sm8750", "D_s1.jsonl", "D_s2.jsonl"),
        "mmlu/sm8750/fix": m("m9_mmlu_sm8750", "T_s1.jsonl", "T_s2.jsonl"),
    }
    out: dict = {"per_pass": {k: [round(x, 4) for x in v] for k, v in cfg.items()},
                 "spread": {k: {"n": len(v), "mean": round(statistics.mean(v), 4), "sd": round(statistics.stdev(v), 4),
                                "min": round(min(v), 4), "max": round(max(v), 4)} for k, v in cfg.items()}}
    pairs = [("gsm8k/sm8650/npu (m8b)", "gsm8k/sm8650/cpu (m8b)"), ("gsm8k/sm8650/default (M9-36)", "gsm8k/sm8650/fix (M9-36 W)"),
             ("gsm8k/sm8750/default (M9-41)", "gsm8k/sm8750/fix (M9-41 F)"), ("mmlu/sm8650/default", "mmlu/sm8650/fix"),
             ("mmlu/sm8750/default", "mmlu/sm8750/fix"), ("gsm8k/sm8650/default (M9-36)", "gsm8k/sm8750/default (M9-41)")]
    out["measured"] = {f"{a} vs {b}": compare(cfg[a], cfg[b]) for a, b in pairs}
    out["what_if"] = {}
    for k in ("gsm8k/sm8650/npu (m8b)", "gsm8k/sm8650/default (M9-36)", "gsm8k/sm8750/default (M9-41)", "mmlu/sm8650/default",
              "mmlu/sm8750/default"):
        s = statistics.stdev(cfg[k])
        out["what_if"][k] = {f"{int(round(d * 100))}pt": {"p_wrong_single_pass": round(p_wrong(cfg[k], d), 4),
                                                          "passes_per_side": round(8 * s * s / (d * d), 1)}
                             for d in (0.01, 0.02, 0.05, 0.10)}
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
    sys.exit(0)
