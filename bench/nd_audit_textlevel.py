"""Audit 21 Nov (S, post hoc): recount NPU variation at three levels, and re-check heat / cost claims, from raw data only.

    python -m bench.nd_audit_textlevel --root-local <S checkout> --root-g <checkout of origin/nd-paper>

Levels (first 2 calls of a session set aside; odd = differs from the prompt's most common value in the run):
  record   = token ids + log-probabilities (bench.nd_tune.record_hash; what `odd_calls` and ST-1 count for llama.cpp)
  ids      = generated token ids only (what OpenVINO / Intel NPU arms can be compared on)
  text     = reply text (what Genie arms, GSM8K, MMLU and the agent count)
"""
from __future__ import annotations

import argparse
import bisect
import collections
import hashlib
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_stress as NS  # noqa: E402
from bench.nd_posthoc_heat import pass_temps  # noqa: E402
from bench.nd_tune import record_hash  # noqa: E402

SKIP = 2


def rec(r):
    return record_hash(r["tokens"]) if r.get("status") == "ok" and r.get("tokens") else None


def ids(r):
    return hashlib.sha1(json.dumps([t.get("id") for t in r["tokens"]]).encode()).hexdigest() \
        if r.get("status") == "ok" and r.get("tokens") else None


def txt(r):
    return r.get("reply") if r.get("status") == "ok" and r.get("reply") is not None else None


def odd(rows, keyf):
    by = collections.defaultdict(list)
    for r in rows[SKIP:]:
        k = keyf(r)
        if k is not None:
            by[r["id"]].append(k)
    mode = {i: collections.Counter(v).most_common(1)[0][0] for i, v in by.items()}
    n = sum(len(v) for v in by.values())
    o = sum(sum(x != mode[i] for x in v) for i, v in by.items())
    return {"odd": o, "n": n, "prompts_varying": sum(len(set(v)) > 1 for v in by.values()), "prompts": len(by)}


def levels(path):
    rows = [json.loads(line) for line in open(path)]
    return {lv: odd(rows, f) for lv, f in (("record", rec), ("ids", ids), ("text", txt))} | {
        "failed": sum(r.get("status") != "ok" for r in rows)}


def heat_text(folder, edges):
    """Restart-design arms: reply-text odd calls by temperature band at pass start (all calls counted, as M9-S103)."""
    tot = collections.defaultdict(lambda: [0, 0, 0])
    for arm in ("B_a", "P_a", "R_a", "R_b", "P_b", "B_b"):
        rows = [json.loads(line) for line in open(os.path.join(folder, arm + ".jsonl"))]
        temp = pass_temps(os.path.join(folder, arm + ".passes.tsv"))
        ok = [r for r in rows if txt(r) is not None]
        by = collections.defaultdict(list)
        for r in ok:
            by[r["id"]].append(r["reply"])
        mode = {k: collections.Counter(v).most_common(1)[0][0] for k, v in by.items()}
        band = lambda t: "cool" if t < edges[0] else ("warm" if t < edges[1] else "hot")  # noqa: E731
        for r in rows:
            t = temp.get(r.get("rep"))
            if t is None:
                continue
            c = tot[band(t)]
            if txt(r) is None:
                c[2] += 1
            else:
                c[0] += 1
                c[1] += r["reply"] != mode[r["id"]]
    return {b: {"text_odd": v[1], "n": v[0], "failed": v[2]} for b, v in tot.items()}


def cost_by_band(root, arm, ref="D", length=2500):
    """Median call time by 5 °C band (latest temperature row before the call), one prompt length."""
    out = {}
    for a in (ref, arm):
        rows = [json.loads(line) for line in open(os.path.join(root, a + ".jsonl"))]
        for i, r in enumerate(rows):
            r.setdefault("call", i)
        t = [x for x in map(json.loads, open(os.path.join(root, a + ".temps.jsonl"))) if x.get("cpu_max_c")]
        tc = [x["call"] for x in t]
        band = collections.defaultdict(list)
        for r in rows[SKIP:]:
            j = bisect.bisect_right(tc, r["call"]) - 1
            if r.get("status") == "ok" and r["length"] == length and j >= 0:
                band[int(t[j]["cpu_max_c"] // 5 * 5)].append(r["latency_ms"] / 1000)
        out[a] = {k: round(statistics.median(v), 2) for k, v in sorted(band.items()) if len(v) >= 5}
    return out


def genie_crossing(prefix, hot=85.0):
    rows = [json.loads(line) for line in open(prefix + ".jsonl")]
    for i, r in enumerate(rows):
        r.setdefault("call", i)
    t = [x for x in map(json.loads, open(prefix + ".temps.jsonl")) if x.get("cpu_max_c")]
    keyed = [(r, NS._key(r)) for r in rows[SKIP:]]
    by = collections.defaultdict(list)
    for r, k in keyed:
        if k:
            by[r["id"]].append(k)
    mode = {i: collections.Counter(v).most_common(1)[0][0] for i, v in by.items()}
    oddc = [r["call"] for r, k in keyed if k and k != mode[r["id"]]]
    cross = next((x["call"] for x in t if x["cpu_max_c"] >= hot), None)
    return {"first_call_at_or_above_85C": cross, "first_odd_call": min(oddc) if oddc else None,
            "odd_before_crossing": sum(c < cross for c in oddc) if cross is not None else None, "odd": len(oddc)}


def same_text_changes(path, near=0.01):
    """Calls whose reply text equals the prompt's modal reply but whose token record differs from the modal record:
    how large the probability changes were (max over the reply's tokens)."""
    import math
    rows = [json.loads(line) for line in open(path)][SKIP:]
    ok = [r for r in rows if r.get("status") == "ok" and r.get("tokens")]
    by = collections.defaultdict(list)
    for r in ok:
        by[r["id"]].append(r)
    dpp, runner, near_n = [], 0, 0
    for rs in by.values():
        mode = collections.Counter(record_hash(r["tokens"]) for r in rs).most_common(1)[0][0]
        ref = next(r for r in rs if record_hash(r["tokens"]) == mode)
        for r in rs:
            if record_hash(r["tokens"]) == mode or r["reply"] != ref["reply"]:
                continue
            d, ru, nr = 0.0, False, False
            for a, b in zip(ref["tokens"], r["tokens"]):
                d = max(d, abs(math.exp(a["logprob"]) - math.exp(b["logprob"])) * 100)
                ra = sorted(a["top"], key=lambda k: -a["top"][k])[:2]
                rb = sorted(b["top"], key=lambda k: -b["top"][k])[:2]
                ru = ru or ra != rb
                v = sorted(b["top"].values(), reverse=True)
                nr = nr or (len(v) > 1 and v[0] - v[1] < near)
            dpp.append(d)
            runner += ru
            near_n += nr
    q = lambda p: sorted(dpp)[min(len(dpp) - 1, int(p * len(dpp)))] if dpp else None  # noqa: E731
    return {"n": len(dpp), "chosen_prob_change_pp_median": round(statistics.median(dpp), 2) if dpp else None,
            "p90": round(q(0.9), 2) if dpp else None, "max": round(max(dpp), 1) if dpp else None,
            "ge_5pp": sum(x >= 5 for x in dpp), "runner_up_changed": runner, "within_0.01_nats_of_flip": near_n}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root-local", default=".")
    ap.add_argument("--root-g", required=True)
    a = ap.parse_args(argv)
    L = lambda p: os.path.join(a.root_local, "results", "nd", p)  # noqa: E731
    G = lambda p: os.path.join(a.root_g, "results", "nd", p)  # noqa: E731
    runs = {
        "ST-1 v75 D default": L("st1_sm8650/D.jsonl"), "ST-1 v75 C hmxcap": L("st1_sm8650/C.jsonl"),
        "ST-1 v79 D default": G("st1_sm8750/D.jsonl"), "ST-1 v79 C hmxcap": G("st1_sm8750/C.jsonl"),
        "ST-1 v73 D default 1B": G("st1_sm8550/D.jsonl"),
        "M9-S76 v79 D_a": G("m9_req100_sm8750/D_a.jsonl"), "M9-S76 v79 D_b": G("m9_req100_sm8750/D_b.jsonl"),
        "M9-S84 v75 B_a (75us)": L("m9_heatage_sm8650/B_a.jsonl"), "M9-S84 v75 R_b (75us)": L("m9_heatage_sm8650/R_b.jsonl"),
        "M9-S103 v79 B_a": G("m9_heatdef_sm8750/B_a.jsonl"), "M9-S103 v79 P_a": G("m9_heatdef_sm8750/P_a.jsonl"),
        "M9-S97 v79 1B B_a": G("m9_1blong_sm8750/B_a.jsonl"), "M9-S97 v75 1B B_a": L("m9_1blong_sm8650/B_a.jsonl"),
        "M9-S101g v79 S2_a.A": G("m9_np2_sm8750/S2_a.A.jsonl"), "M9-S101g v79 S2_b.B": G("m9_np2_sm8750/S2_b.B.jsonl"),
        "M9-S100 v79 D_a": G("m9_seeded_sm8750/D_a.jsonl"), "M9-S100 v79 D_b": G("m9_seeded_sm8750/D_b.jsonl"),
        "M9-S85 v75 D_a": L("m9_hmxcap_sm8650/D_a.jsonl"),
    }
    out = {"levels": {k: (levels(p) if os.path.exists(p) else "missing") for k, p in runs.items()},
           "heat_text": {"v75 M9-S84 (75us)": heat_text(L("m9_heatage_sm8650"), (55, 65)),
                         "v79 M9-S103 (stock)": heat_text(G("m9_heatdef_sm8750"), (60, 80))},
           "cost_2500_by_band": {"v75 C vs D": cost_by_band(L("st1_sm8650"), "C"),
                                 "v79 C vs D": cost_by_band(G("st1_sm8750"), "C")},
           "same_text_changes": {k: same_text_changes(p) for k, p in runs.items()
                                 if k in ("ST-1 v75 D default", "ST-1 v79 D default", "M9-S76 v79 D_a", "M9-S76 v79 D_b",
                                          "M9-S103 v79 B_a", "M9-S84 v75 B_a (75us)", "M9-S85 v75 D_a") and os.path.exists(p)},
           "genie_v79_85C": {n: genie_crossing(G("st" + n)) for n in
                             ("1_sm8750/G", "2_sm8750/A2", "2_sm8750/T", "2_sm8750/L", "2_sm8750/N1")}}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
