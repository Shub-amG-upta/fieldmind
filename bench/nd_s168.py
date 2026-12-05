"""M9-S168 (SM8650) / M9-S169 (SM8750) (pre-registered, reports/nd/m9_cause_prereg.md; prediction option 2, weakness #7):
forward test of the size law (task 11.29, `reports/nd/handoff_sizelaw_2026-11-23.md`) on models never run on these boards.

    python -m bench.nd_s168 predict <params> [<name>]       # the registered band for a model of that size, both chips
    python -m bench.nd_s168 predictions <build-record dir>   # bands for every built model -> predictions.json (commit before calls)
    python -m bench.nd_s168 read <out dir> <chip> <predictions.json>

Rule (fixed at registration, before any build or call): a new model's parameter count P (sum of tensor elements in its GGUF,
as `bench/nd_handoff.py params`) falls between two fitted models of that chip; its predicted clean share is the closed interval
between those two models' clean shares, widened by MARGIN on each side and clipped to [0, 1]. Outside the fitted size range
-> no prediction (cell not tested). Measured clean share: M9-S46's measure, `bench.nd_clean.signature` with no reference (the
mode method), over one default-thread arm of 20 agent prompts x 5, first 2 calls set aside.
Per cell: "holds" if the measured share lies in the band, else "fails (above | below)". Overall per run: "holds forward" if every
tested cell holds, "fails forward" if at least half fail, else "mixed".
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# Fitted points, copied from handoff_sizelaw_2026-11-23.md (Results table): (model, params, clean share). Mode-method values,
# except Llama-3.2-3B on the 8 Gen 3 and Llama-3.1-8B on the 8 Elite (fix reference) and Qwen2.5-3B (a lower bound, used as is).
FITTED = {
    "sm8650": [("Qwen3-0.6B", 0.75e9, 1.000), ("Llama-3.2-1B", 1.24e9, 1.000), ("Qwen2.5-1.5B", 1.54e9, 1.000),
               ("SmolLM2-1.7B", 1.71e9, 0.980), ("gemma-2-2b", 2.61e9, 0.837), ("Qwen2.5-3B", 3.09e9, 0.337),
               ("Llama-3.2-3B", 3.21e9, 0.173)],
    "sm8750": [("Qwen3-0.6B", 0.75e9, 1.000), ("Llama-3.2-1B", 1.24e9, 0.939), ("Qwen2.5-1.5B", 1.54e9, 0.854),
               ("SmolLM2-1.7B", 1.71e9, 0.449), ("gemma-2-2b", 2.61e9, 0.633), ("Qwen2.5-3B", 3.09e9, 0.484),
               ("Llama-3.1-8B", 8.03e9, 0.000)],
}
MARGIN = 0.10   # a choice, not derived: about the spread of the mode method's lower bound vs the fix method (report, reference check)


def band(params: float, chip: str) -> dict | None:
    pts = sorted(FITTED[chip], key=lambda t: t[1])
    if not pts[0][1] <= params <= pts[-1][1]:
        return None
    lo = max((p for p in pts if p[1] <= params), key=lambda t: t[1])
    hi = min((p for p in pts if p[1] >= params), key=lambda t: t[1])
    a, b = sorted((lo[2], hi[2]))
    return {"between": [lo[0], hi[0]], "low": round(max(0.0, a - MARGIN), 3), "high": round(min(1.0, b + MARGIN), 3)}


def predict(params: float) -> dict:
    return {chip: band(params, chip) for chip in FITTED}


def cell(measured: float | None, b: dict | None) -> str:
    if b is None:
        return "not tested (outside the fitted size range)"
    if measured is None:
        return "no measurement"
    if b["low"] <= measured <= b["high"]:
        return "holds"
    return "fails (above)" if measured > b["high"] else "fails (below)"


def overall(cells: list[str]) -> str:
    tested = [c for c in cells if c == "holds" or c.startswith("fails")]
    if not tested:
        return "no reading"
    n_fail = sum(c.startswith("fails") for c in tested)
    if n_fail == 0:
        return "holds forward"
    return "fails forward" if 2 * n_fail >= len(tested) else "mixed"


def clean_share(rows: list[dict]) -> float | None:
    """Exactly bench/nd_handoff.py clean(): nd_clean.signature on the whole file (it sets the first 2 calls aside itself)."""
    from bench import nd_clean
    return nd_clean.signature(rows)["clean_share"]


def read(out: Path, chip: str, preds: dict) -> dict:
    res = {}
    for name, p in preds.items():
        f = out / f"D_{name}.jsonl"
        m = clean_share([json.loads(x) for x in open(f)]) if f.exists() else None
        res[name] = {"params": p["params"], "band": p["bands"][chip], "measured": m, "cell": cell(m, p["bands"][chip])}
    return {"cells": res, "reading": overall([v["cell"] for v in res.values()])}


def params_of(gguf: Path) -> int:
    sys.path.insert(0, str(Path.home() / "fieldmind-build/llama.cpp/gguf-py"))
    from gguf import GGUFReader
    return sum(int(t.n_elements) for t in GGUFReader(str(gguf)).tensors)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["predict"]:
        print(json.dumps(predict(float(a[1])), indent=1))
    elif a[:1] == ["predictions"]:
        gg = Path.home() / "fieldmind-build/gguf"
        out = {}
        for j in sorted(Path(a[1]).glob("*.json")):
            if j.name == "predictions.json":
                continue
            rec = json.load(open(j))
            p = params_of(gg / rec["file"])
            out[rec["name"]] = {"file": rec["file"], "sha256": rec["sha256"], "params": p, "bands": predict(p)}
        (Path(a[1]) / "predictions.json").write_text(json.dumps(out, indent=1))
        print(json.dumps(out, indent=1))
    elif a[:1] == ["read"]:
        print(json.dumps(read(Path(a[1]), a[2], json.load(open(a[3]))), indent=1))
    else:
        print(__doc__)
