"""M9-S139 / M9-S140 (pre-registered): a forward test of the per-token race hazard (reports/nd/clean_answer_2026-11-22.md §5).

    python -m bench.nd_s139 prepare results/nd/length_sm8650/ids.json --out reports/data/nd_s139_prompts.json
    python -m bench.nd_s139 run <prompts.json> --url U --session K_a --reps 5 --out K_a.jsonl --hold 45.0   # each call starts <= 45 C
    python -m bench.nd_s139 run <prompts.json> --url U --session W_a --reps 5 --out W_a.jsonl              # back to back, temp per call
    python -m bench.nd_s139 score <laws.json> <chip> R=<R.jsonl> K=<K_a.jsonl,K_b.jsonl> W=<W_a.jsonl,W_b.jsonl>

A call is "clean" if its full record equals the reference arm R's (HMX cap 1, never varies) for that prompt (bench.nd_clean).
Two laws are frozen before any call (laws.json): A, P(clean) = exp(-lam * L / 1000); B, P(clean) = exp(-a * L * 2^((T - 60) / d)),
T = the call's start temperature (npu_max_c, else cpu_max_c). Per cell (length x arm K / W) the law's prediction is the mean
over the cell's calls; a cell is "inside" if its clean count lies in the central 95 % binomial interval of that prediction.
Reading per law: "holds" if >= 7 of 8 cells are inside; else "ranks the cells" if Spearman(pred, obs) >= 0.8; else "fails".
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

LENGTHS = [250, 500, 1000, 2000]   # DESIGN (M9-S139): below, inside and above the agent prompts (630-815) and ST-1's 1,400
SKIP = 2
INSIDE_MIN, RHO_MIN = 7, 0.8       # DESIGN: 7 of 8 cells inside; rank correlation 0.8


def prepare(ids_doc: dict) -> dict:
    from bench import nd_stress
    d = nd_stress.prepare(ids_doc, LENGTHS)
    d["note"] = "M9-S139 prompts: M9-S38 token ids cut at " + ", ".join(map(str, LENGTHS))
    return d


def _temp():
    from bench.board import chip_temperature
    t = chip_temperature()
    return {"cpu_max_c": t.get("cpu_max_c"), "npu_max_c": t.get("npu_max_c")}


def run(doc: dict, url: str, session: str, reps: int, out_path: str, hold: float | None = None, caller=None,
        temp=_temp, sleep=time.sleep, max_wait_s: float = 900.0) -> dict:
    """Rep-major over the prompts; the chip temperature is read before EVERY call and stored in the row (start_c). With
    `hold`, a call starts only once cpu_max_c <= hold (polled every 5 s, at most max_wait_s; a call that waited longer is
    marked hold_timeout and still made)."""
    if caller is None:
        from bench import nd_shape_run
        caller = nd_shape_run.call
    n = 0
    with open(out_path, "a") as f:
        for rep in range(reps):
            for req in doc["requests"]:
                t = temp(); waited = 0.0; timeout = False
                if hold is not None:
                    while (t.get("cpu_max_c") is None or t["cpu_max_c"] > hold) and not timeout:
                        sleep(5); waited += 5; t = temp(); timeout = waited >= max_wait_s
                res = caller(url, req["ids"])
                f.write(json.dumps({"id": req["id"], "length": req["length"], "session": session, "rep": rep, "call": n,
                                    "start_c": t, "waited_s": waited, "hold_timeout": timeout} | res) + "\n")
                f.flush(); n += 1
    return {"calls": n}


def start_temp(r: dict) -> float | None:
    t = r.get("start_c") or {}
    return t.get("npu_max_c") if t.get("npu_max_c") is not None else t.get("cpu_max_c")


def predict(law: dict, L: int, T: float | None) -> float:
    if law["form"] == "A":
        return math.exp(-law["lam_per_1k"] * L / 1000.0)
    return math.exp(-law["a_per_token"] * L * 2 ** ((T - 60.0) / law["d_c"]))


def _binom_interval(n: int, p: float) -> tuple[int, int]:
    from scipy.stats import binom
    return int(binom.ppf(0.025, n, p)), int(binom.ppf(0.975, n, p))


def score(laws: dict, chip: str, ref_rows: list[dict], arms: dict[str, list[list[dict]]]) -> dict:
    from bench import nd_clean
    from scipy.stats import spearmanr
    ref = nd_clean.reference([ref_rows])
    cells = {}
    for arm, files in arms.items():
        for rows in files:
            for r in rows[SKIP:]:
                if r.get("status") != "ok" or not r.get("tokens") or r["id"] not in ref:
                    continue
                c = cells.setdefault((r["length"], arm), {"n": 0, "clean": 0, "temps": []})
                c["n"] += 1; c["clean"] += nd_clean.record(r) == ref[r["id"]]; c["temps"].append(start_temp(r))
    out = {"cells": {}, "laws": {}}
    for (L, arm), c in sorted(cells.items()):
        out["cells"][f"{arm}_L{L}"] = {"n": c["n"], "clean": c["clean"], "share": round(c["clean"] / c["n"], 4),
                                       "median_start_c": sorted(t for t in c["temps"] if t is not None)[len(c["temps"]) // 2]
                                       if any(t is not None for t in c["temps"]) else None}
    for name, law in laws[chip].items():
        inside, preds, obs = 0, [], []
        for (L, arm), c in sorted(cells.items()):
            ps = [predict(law, L, T) for T in c["temps"]] if law["form"] == "B" else [predict(law, L, None)]
            p = sum(ps) / len(ps)
            lo, hi = _binom_interval(c["n"], p)
            inside += lo <= c["clean"] <= hi
            preds.append(p); obs.append(c["clean"] / c["n"])
            out["cells"][f"{arm}_L{L}"][f"pred_{name}"] = round(p, 4)
        rho = float(spearmanr(preds, obs).correlation) if len(set(obs)) > 1 else float("nan")
        reading = ("holds" if inside >= INSIDE_MIN else "ranks the cells" if rho >= RHO_MIN else "fails")
        out["laws"][name] = {"inside": inside, "cells": len(cells), "spearman": round(rho, 3), "reading": reading}
    sh = {k: v["share"] for k, v in out["cells"].items()}
    out["P1_falls_with_length"] = {arm: all(sh[f"{arm}_L{a}"] >= sh[f"{arm}_L{b}"] for a, b in zip(LENGTHS, LENGTHS[1:]))
                                   for arm in arms}
    out["P2_warm_below_cool"] = all(sh[f"W_L{L}"] <= sh[f"K_L{L}"] for L in LENGTHS) if {"K", "W"} <= set(arms) else None
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    p = sub.add_parser("prepare"); p.add_argument("ids"); p.add_argument("--out", required=True)
    r = sub.add_parser("run"); r.add_argument("prompts"); r.add_argument("--url", required=True); r.add_argument("--session", required=True)
    r.add_argument("--reps", type=int, required=True); r.add_argument("--out", required=True); r.add_argument("--hold", type=float)
    s = sub.add_parser("score"); s.add_argument("laws"); s.add_argument("chip"); s.add_argument("arms", nargs="+")
    a = ap.parse_args(argv)
    if a.what == "prepare":
        json.dump(prepare(json.load(open(a.ids))), open(a.out, "w"))
        return 0
    if a.what == "run":
        print(json.dumps(run(json.load(open(a.prompts)), a.url, a.session, a.reps, a.out, a.hold)))
        return 0
    load = lambda p: [json.loads(x) for x in open(p)]  # noqa: E731
    spec = dict(x.split("=", 1) for x in a.arms)
    ref = load(spec.pop("R"))
    print(json.dumps(score(json.load(open(a.laws)), a.chip, ref, {k: [load(p) for p in v.split(",")] for k, v in spec.items()}),
                     indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
