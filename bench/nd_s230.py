"""M9-S230 scorer: run-to-run change of the default under sustained (hot) use, next to M9-S226's quantization share.

Per model (Q4_0, pinned 99b95488c, default 4 HVX threads): one fresh server, the 80 prompts of reports/data/nd_s226_requests.json
x 4 reps back to back (320 calls, no cooling inside the arm). R_hot = share of prompts whose 4 answers are not all equal (answered
calls only), at the text and top levels (bench.nd_s226.answer). Q = M9-S226's Q4_0-vs-reference share on the SM8650 (its
reading.json, same prompts, race-free one-thread answers). Reading per model and level (M9-S226's rule):
  "the race changes more answers" if R_hot's Wilson 95 % interval lies wholly above Q's; "quantization changes more answers" if
  Q's lies wholly above R_hot's; "comparable" otherwise.
Validity per model: >= 95 % of 320 answered; lane log shows 4 HVX threads and every layer on the NPU (bench.nd_s209 lane).
Part B (date pinned): M9-S226 did not pin the chat template's date (Llama templates write the server date into the prompt).
Q_pinned = share of prompts whose one-thread (N1) modal answer differs between Q4_0 and the reference (llama1b: F16, llama3b: Q8_0),
80 prompts x 2 reps each. Reading per model and level: "S226's share holds with the date pinned" if Q_pinned's share lies inside
S226's Wilson 95 % interval for the same pair, else "S226's share differs with the date pinned".
    python -m bench.nd_s230 read <out dir> <s226 reading.json>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from bench.nd_s226 import by_prompt, compare, load, modal, wilson

MODELS = ("llama3b", "qwen3", "llama1b", "gemma1b", "qwen05")
LEVELS = ("text", "top")
CALLS = 320
ANSWERED = 0.95


def rerun_share(rows: list[dict], level: str) -> dict:
    by = by_prompt(rows, level)
    ps = [p for p, v in by.items() if len(v) >= 2]
    k = sum(len(set(by[p])) > 1 for p in ps)
    n = len(ps)
    return {"k": k, "n": n, "share": round(k / n, 4) if n else 0.0, "ci": wilson(k, n)}


def quant_of(s226: dict, m: str, level: str) -> dict | None:
    q = s226["models"].get(m, {}).get("quant", {})
    ref = s226["models"].get(m, {}).get("reading", {}).get("against")
    for key in (f"{ref}|Q4_0", f"Q4_0|{ref}"):
        if key in q:
            return q[key][level]
    return None


def read(out: Path, s226: dict, lane_ok=None) -> dict:
    res = {"models": {}}
    for m in MODELS:
        d = out / f"{m}__Q4_0"
        rows = load(d / "H.jsonl")
        ok = sum(r.get("status") == "ok" for r in rows)
        bad = [] if ok >= ANSWERED * CALLS else [f"{ok} of {CALLS} answered"]
        if lane_ok is not None and not lane_ok(m, d):
            bad.append("lane log not as registered")
        e = {"answered": ok, "invalid": bad, "levels": {}}
        for lv in LEVELS:
            r = rerun_share(rows, lv)
            q = quant_of(s226, m, lv)
            e["levels"][lv] = {"R_hot": r, "Q": q,
                               "reading": ("no reading: invalid (" + "; ".join(bad) + ")") if bad else
                               ("no reading: no S226 quantization share" if q is None else compare(r, q))}
        res["models"][m] = e
    res["part_b"] = part_b(out, s226)
    return res


PAIRS = {"llama1b": "F16", "llama3b": "Q8_0"}


def part_b(out: Path, s226: dict) -> dict:
    res = {}
    for m, ref in PAIRS.items():
        a, b = load(out / f"B_{m}__Q4_0" / "N1.jsonl"), load(out / f"B_{m}__{ref}" / "N1.jsonl")
        e = {"ref": ref, "levels": {}}
        for lv in LEVELS:
            ma, mb = by_prompt(a, lv), by_prompt(b, lv)
            ps = sorted(set(ma) & set(mb))
            k = sum(modal(ma[p]) != modal(mb[p]) for p in ps)
            n = len(ps)
            q = quant_of(s226, m, lv)
            share = k / n if n else 0.0
            if n < 0.95 * 80 or q is None:
                rd = "no reading: invalid (fewer than 76 prompts answered in both, or no S226 share)"
            else:
                rd = ("S226's share holds with the date pinned" if q["ci"][0] <= share <= q["ci"][1]
                      else "S226's share differs with the date pinned")
            e["levels"][lv] = {"Q_pinned": {"k": k, "n": n, "share": round(share, 4), "ci": wilson(k, n)}, "Q_s226": q,
                               "reading": rd}
        res[m] = e
    return res


def _lane_ok(m: str, d: Path) -> bool:
    import subprocess
    layers = {"llama3b": 29, "llama1b": 17, "qwen3": 29, "gemma1b": 27, "qwen05": 25}[m]
    p = subprocess.run([sys.executable, "-m", "bench.nd_s209", "lane", str(d / "H.lane.log"), str(layers)],
                       capture_output=True, text=True)
    try:
        j = json.loads(p.stdout)
    except ValueError:
        return False
    return j.get("hvx") == 4 and bool(j.get("all_layers"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "read":
        r = read(Path(a[1]), json.load(open(a[2])), _lane_ok)
        json.dump(r, open(Path(a[1]) / "reading.json", "w"), indent=1)
        print(json.dumps({m: {lv: e["levels"][lv]["reading"] for lv in LEVELS} for m, e in r["models"].items()}, indent=1))
        print(json.dumps({m: {lv: e["levels"][lv]["reading"] for lv in LEVELS} for m, e in r["part_b"].items()}, indent=1))
    else:
        print(__doc__)
