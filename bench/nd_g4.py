"""M9-G4 scorer: five untried levers on the Apple Neural Engine (G's Mac). One verdict per lever.

    python -m bench.nd_g4 read results/nd/m9_g4_mac

Files: A_c, A_h (3B, Core ML compute units ALL, cool / hot) | MX_1..MX_4 (LLM processes among 8 ANE users, hot) | PS (3B paused and resumed),
PS_c (1B companion) | SL (3B, long and short prompts interleaved, hot) | C_b (3B, CPU_AND_NE, cool) | LP (3B, Low Power Mode on; optional).
Per file: bench.nd_stress.analyse_session on the token record (first 2 calls aside; odd = differs from that prompt's modal record in the file).
Between conditions: a prompt's modal record in A_h against A_c (placement), and in LP against C_b (power state).
Registered in reports/nd/m9_cause_prereg.md, "Amendment M9-G4", before any call.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from bench.nd_g2 import modal
from bench.nd_stress import SKIP, analyse_session

WANT = {"A_c": 300, "A_h": 600, "MX_1": 600, "MX_2": 600, "MX_3": 600, "MX_4": 600, "PS": 600, "PS_c": 600, "SL": 600,
        "C_b": 300, "LP": 300}
OPTIONAL = ("LP",)
MIN_OK = 0.95
LEVERS = {"placement (ALL)": ("A_c", "A_h"), "mixed ANE users": ("MX_1", "MX_2", "MX_3", "MX_4"), "pause and resume": ("PS", "PS_c"),
          "short and long prompts": ("SL",), "Low Power Mode": ("LP",)}


def load(p: Path) -> list[dict]:
    return [json.loads(x) for x in open(p) if x.strip()]


def differs(a: list[dict], b: list[dict]) -> int:
    """Prompts whose modal record differs between two files (prompts present in both)."""
    ma, mb = modal(a), modal(b)
    return sum(ma[i] != mb[i] for i in set(ma) & set(mb))


def read(files: dict[str, list[dict]]) -> dict:
    need = [k for k in WANT if k not in OPTIONAL]
    complete = all(k in files and len(files[k]) >= WANT[k] for k in need) and \
        all(len(files[k]) >= WANT[k] for k in OPTIONAL if k in files)
    answered = all(sum(r.get("status") == "ok" for r in v) / max(1, len(v)) >= MIN_OK for k, v in files.items() if k in WANT)
    st = {k: analyse_session(v) for k, v in files.items() if k in WANT}
    out = {"validity": {"complete": complete, "answered": answered},
           "per_file": {k: {x: v[x] for x in ("calls", "varying", "odd", "failed", "median_s")} for k, v in st.items()}}
    between = {}
    if "A_c" in files and "A_h" in files:
        between["placement: prompts whose answer differs hot vs cool"] = differs(files["A_c"], files["A_h"])
    if "LP" in files and "C_b" in files:
        between["Low Power Mode: prompts whose answer differs LP vs C_b"] = differs(files["LP"], files["C_b"])
    out["between"] = between
    n = sum(max(0, v["calls"] - SKIP - v["failed"]) for v in st.values())
    out["counted_calls"], out["upper_95_per_call"] = n, (round(3 / n, 6) if n else None)
    if not all(out["validity"].values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, v in out["validity"].items() if not v) + ")"
        return out
    verdicts = {}
    for lever, ks in LEVERS.items():
        if not all(k in st for k in ks):
            verdicts[lever] = "not run"
            continue
        odd = sum(st[k]["odd"] for k in ks)
        btw = next((v for k, v in between.items() if k.startswith(lever.split(" (")[0].split(" Mode")[0])), 0)
        verdicts[lever] = ("varies" if odd else "repeats") + (f"; answers differ between conditions on {btw} prompts" if btw else "")
    out["verdicts"] = verdicts
    hits = [k for k, v in verdicts.items() if v != "repeats" and v != "not run"]
    out["reading"] = ("the ANE repeats under every M9-G4 lever run" if not hits else
                      "the ANE changes its answers under: " + ", ".join(hits))
    return out


def read_dir(d: Path) -> dict:
    return read({p.stem: load(p) for p in sorted(d.glob("*.jsonl")) if p.stem in WANT})


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2])), indent=1))
    else:
        print(__doc__)
