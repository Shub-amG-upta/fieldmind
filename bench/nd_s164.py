"""M9-S164 (11.18 redo, hot perplexity on the SM8650; pre-registered in reports/nd/m9_cause_prereg.md, "Amendment M9-S164").
Runs C_a H_a HF_a H_b C_b: llama-perplexity (wikitext-2 test, -c 512, 100 chunks), C after cooling, H / HF right after a generation
heat phase. Reads <run>.log (llama-perplexity output) and <run>.start_c (cpu_max_c at the run's start).
    python -m bench.nd_s164 read <out dir>
Reading: "heat moves perplexity" if a valid H run's PPL differs from the mean of the C runs by >= 1 % (ASSUMED edge, range 0.5-2 %,
as M9-S108) or a valid H run has a non-finite chunk; else "no perplexity change when hot". An H / HF run is valid only if it started at
cpu_max_c >= 65.5 C (the lower of the median H-block start temperatures of M9-S130, 65.5, and M9-S150, 66.3, on this chip) and
shows its thread count (H 4, HF 1); C runs must show 4. No reading if no H run is valid or a C run is missing.
Reported, not part of the reading: per run, chunks whose value differs from C_a's.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HOT_C, EDGE = 65.5, 0.01
RUNS = ("C_a", "H_a", "HF_a", "H_b", "C_b")
WANT_THREADS = {"C": 4, "H": 4, "HF": 1}


def parse(log: str) -> dict:
    fin = re.search(r"Final estimate: PPL = ([0-9.]+|nan|inf|-nan)", log)
    ch = re.findall(r"\[(\d+)\]([0-9.]+|nan|inf|-nan)", log)
    hw = re.search(r"hwinfo: threads (\d+)", log)
    return {"ppl": float(fin.group(1)) if fin and fin.group(1)[0].isdigit() else None,
            "chunks": [v for _, v in ch], "nonfinite": sum(v in ("nan", "inf", "-nan") for _, v in ch),
            "threads": int(hw.group(1)) if hw else None}


def read(runs: dict[str, dict]) -> dict:
    """runs: name -> {"ppl", "chunks", "nonfinite", "threads", "start_c"}."""
    out: dict = {"runs": {}}
    for name, r in runs.items():
        kind = name.split("_")[0]
        ok = r["threads"] == WANT_THREADS[kind] and r["ppl"] is not None or (kind != "C" and r["nonfinite"] > 0)
        if kind in ("H", "HF"):
            ok = ok and r["start_c"] is not None and r["start_c"] >= HOT_C
        ref = runs.get("C_a", {}).get("chunks") or []
        out["runs"][name] = {"ppl": r["ppl"], "start_c": r["start_c"], "valid": bool(ok),
                             "chunks_differing_from_C_a": sum(a != b for a, b in zip(r["chunks"], ref))}
    cs = [runs[c]["ppl"] for c in ("C_a", "C_b") if c in runs and out["runs"][c]["valid"]]
    hs = [n for n in ("H_a", "H_b") if n in runs and out["runs"][n]["valid"]]
    if len(cs) < 2 or not hs:
        out["reading"] = "no reading: " + ("a cool run is missing or invalid" if len(cs) < 2 else "no H run started hot")
        return out
    c_mean = sum(cs) / len(cs)
    out["c_mean"] = c_mean
    moved = [n for n in hs if runs[n]["nonfinite"] > 0 or runs[n]["ppl"] is None or abs(runs[n]["ppl"] - c_mean) / c_mean >= EDGE]
    out["reading"] = "heat moves perplexity" if moved else "no perplexity change when hot"
    out["moved"] = moved
    return out


def read_dir(d: Path) -> dict:
    runs = {}
    for n in RUNS:
        f = d / f"3B_{n}.log"
        if not f.exists():
            continue
        r = parse(f.read_text(errors="replace"))
        s = d / f"3B_{n}.start_c"
        r["start_c"] = float(s.read_text().split()[0]) if s.exists() and s.read_text().split() else None
        runs[n] = r
    return read(runs)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2])), indent=1))
    else:
        print(__doc__)
