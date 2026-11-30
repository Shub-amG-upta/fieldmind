"""M9-S209 / M9-S209b scorer (11.42): the newest llama.cpp master (9a278b02b, b12855) at its default vs the master's own
GGML_HEXAGON_NHVX=1. M9-S59's design and reading on four arms D_a N1_a N1_b D_b.

    python -m bench.nd_s209 lane <lane.log> [layers]          preflight: the lane-log lines this scorer parses
    python -m bench.nd_s209 read <out dir> [layers] [prompts] reading (layers: Llama 3.2 3B = 29; prompts default 20, M9-S209d 60)

Per arm (as M9-S59's driver): rows[2:] (first 2 set aside), bench.nd_probs.analyse -> share_bit_identical (M9-17 primary);
prompts varying (more than one bit-level record, bench.nd_tune.record_hash); failed calls; median call seconds.
Registered in reports/nd/m9_cause_prereg.md, "Amendment M9-S209", before any call.
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

from bench.nd_probs import analyse
from bench.nd_tune import record_hash

ARMS = ("D_a", "N1_a", "N1_b", "D_b")
WANT = 100          # rows per arm = prompts x 5 (M9-S209: 20 x 5); M9-S209d passes 60 prompts -> 300
SKIP = 2
MIN_OK = 0.95
LAYERS = 29
PERSIST = 0.95      # M9-14 / M9-S59: D < 0.95 in both passes = "persists"
FIXED = 0.99        # D >= 0.99 in both passes = "fixed at the default"


def lane_lines(lane: str, layers: int = LAYERS) -> dict:
    """The lines the validity check reads. Missing line -> None (the preflight stops on any None)."""
    hw = re.search(r"hwinfo: threads (\d+), hvx (\d+)", lane)
    off = re.search(r"offloaded (\d+)/(\d+) layers", lane)
    htp = re.search(r"HTP0 model buffer size\s*=\s*([0-9.]+) MiB", lane)
    return {"threads": int(hw.group(1)) if hw else None, "hvx": int(hw.group(2)) if hw else None,
            "all_layers": (off.group(1) == off.group(2) == str(layers)) if off else None,
            "htp0_mib": float(htp.group(1)) if htp else None}


def lane_ok(arm: str, lane: str, layers: int = LAYERS) -> bool:
    x = lane_lines(lane, layers)
    if None in x.values() or not x["all_layers"] or x["htp0_mib"] <= 0:
        return False
    return x["hvx"] == 1 if arm.startswith("N1") else True     # default: logged, not set (M9-S59 addendum)


def arm_stats(rows: list[dict]) -> dict:
    counted = rows[SKIP:]
    by: dict = {}
    for r in counted:
        if r.get("status") == "ok" and r.get("tokens"):
            by.setdefault(r["id"], set()).add(record_hash(r["tokens"]))
    ok = [r for r in counted if r.get("status") == "ok" and r.get("tokens")]
    an = list(analyse(ok).values()) if ok else []
    secs = [r["latency_ms"] / 1000 for r in ok if isinstance(r.get("latency_ms"), (int, float))]
    return {"rows": len(rows), "failed": sum(r.get("status") != "ok" for r in rows),
            "share": an[0]["jitter"]["share_bit_identical"] if an else None,
            "varying": sum(len(v) > 1 for v in by.values()),
            "median_s": round(statistics.median(secs), 3) if secs else None}


def read(rows: dict[str, list[dict]], lanes: dict[str, str], layers: int = LAYERS, want: int = WANT) -> dict:
    st = {a: arm_stats(rows[a]) for a in ARMS if a in rows}
    validity = {
        "complete": all(a in st and st[a]["rows"] >= want for a in ARMS),
        "answered": all(a in st and (st[a]["rows"] - st[a]["failed"]) / max(st[a]["rows"], 1) >= MIN_OK for a in ARMS),
        "lanes": all(lane_ok(a, lanes.get(a, ""), layers) for a in ARMS),
        "shares": all(a in st and st[a]["share"] is not None for a in ARMS),
    }
    out = {"validity": validity, "per_arm": st, "lane_lines": {a: lane_lines(lanes.get(a, ""), layers) for a in ARMS}}
    if not all(validity.values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, v in validity.items() if not v) + ")"
        return out
    d = (st["D_a"]["share"], st["D_b"]["share"])
    out["reading"] = ("persists on the newest master" if max(d) < PERSIST else
                      "fixed at the default" if min(d) >= FIXED else "partly")
    n1 = (st["N1_a"]["share"], st["N1_b"]["share"])
    out["beside"] = {"N1_shares": n1, "N1_repeats": min(n1) >= FIXED,
                     "median_s_D": [st["D_a"]["median_s"], st["D_b"]["median_s"]],
                     "median_s_N1": [st["N1_a"]["median_s"], st["N1_b"]["median_s"]]}
    return out


def read_dir(d: Path, layers: int = LAYERS, want: int = WANT) -> dict:
    rows = {a: [json.loads(x) for x in open(d / f"{a}.jsonl") if x.strip()] for a in ARMS if (d / f"{a}.jsonl").exists()}
    lanes = {a: (d / f"{a}.lane.log").read_text(errors="ignore") for a in ARMS if (d / f"{a}.lane.log").exists()}
    return read(rows, lanes, layers, want)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == "lane":
        x = lane_lines(Path(a[1]).read_text(errors="ignore"), int(a[2]) if len(a) > 2 else LAYERS)
        print(json.dumps(x)); sys.exit(0 if None not in x.values() and x["all_layers"] and x["htp0_mib"] > 0 else 1)
    elif len(a) >= 2 and a[0] == "read":
        print(json.dumps(read_dir(Path(a[1]), int(a[2]) if len(a) > 2 else LAYERS, 5 * int(a[3]) if len(a) > 3 else WANT), indent=1))
    else:
        print(__doc__)
