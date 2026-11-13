"""M9-8 thread sweep: table and the pre-registered reading (reports/nd/m9_cause_prereg.md, amendment M9-8).

Usage (repo root):  .venv/bin/python results/nd/m9_threads_sm8750/analysis.py [results_dir]
Self-test:          .venv/bin/python results/nd/m9_threads_sm8750/analysis.py --selftest

Arms are files <dir>/T<pass><N>_nhvx<N>.analysis.json (+ .jsonl, .lane.log), e.g. TA4_nhvx4.
Stdlib only.
"""
import glob
import json
import os
import re
import statistics
import sys


def kendall_tau_b(x, y):
    """Kendall's tau-b (ties in either variable handled), by direct pair counting."""
    n = len(x)
    conc = disc = tx = ty = 0
    for i in range(n):
        for j in range(i + 1, n):
            dx = (x[i] > x[j]) - (x[i] < x[j])
            dy = (y[i] > y[j]) - (y[i] < y[j])
            if dx == 0 and dy == 0:
                continue
            if dx == 0:
                tx += 1
            elif dy == 0:
                ty += 1
            elif dx == dy:
                conc += 1
            else:
                disc += 1
    den = ((conc + disc + tx) * (conc + disc + ty)) ** 0.5
    return None if den == 0 else (conc - disc) / den


def reading(arms, nmax=6):
    """arms: list of dicts with keys pass ('A'/'B'), n (int), s (float). Returns (label, detail). Rule fixed in M9-8.
    nmax: the chip's HVX thread count (6 on v79, M9-8; 4 on v75, M9-11)."""
    passes = sorted({a["pass"] for a in arms})
    ns = sorted({a["n"] for a in arms})
    have = {(a["pass"], a["n"]) for a in arms}
    missing = [(p, n) for p in "AB" for n in range(1, nmax + 1) if (p, n) not in have]
    if missing:  # "in both passes" needs every valid arm (2 x nmax); anything less is reported, not read
        return "incomplete", {"missing": missing,
                              "tau_b": kendall_tau_b([a["n"] for a in arms], [a["s"] for a in arms])}
    # 1. threshold at k, in every pass
    for k in ns[:-1]:
        ok = all((a["s"] >= 0.99) if a["n"] <= k else (a["s"] < 0.95) for a in arms)
        if ok and len(passes) >= 2:
            return "threshold", {"k": k}
    # 2. graded
    tau = kendall_tau_b([a["n"] for a in arms], [a["s"] for a in arms])
    per = {p: kendall_tau_b([a["n"] for a in arms if a["pass"] == p], [a["s"] for a in arms if a["pass"] == p])
           for p in passes}
    signs = {(t > 0) - (t < 0) for t in per.values() if t is not None}
    if tau is not None and tau <= -0.6 and len(signs) == 1 and len(passes) >= 2:
        return "graded", {"tau_b": tau, "per_pass": per}
    return "none", {"tau_b": tau, "per_pass": per}


def load(d):
    arms = []
    for f in sorted(glob.glob(os.path.join(d, "T[AB]*_nhvx*.analysis.json"))):
        name = os.path.basename(f)[: -len(".analysis.json")]
        m = re.match(r"T([AB])(\d)_nhvx(\d)$", name)
        if not m or m.group(2) != m.group(3):
            continue
        p, n = m.group(1), int(m.group(2))
        v = list(json.load(open(f)).values())[0]
        rows = [json.loads(l) for l in open(os.path.join(d, name + ".jsonl"))]
        lat = [r["latency_ms"] for r in rows if r.get("status") == "ok" and r.get("latency_ms") is not None]
        log = open(os.path.join(d, name + ".lane.log"), errors="replace").read()
        hw = re.search(r"hwinfo: threads (\d+), hvx (\d+)", log)
        valid = bool(hw) and int(hw.group(1)) == n and int(hw.group(2)) == n
        arms.append({
            "arm": name, "pass": p, "n": n, "valid": valid,
            "hwinfo": hw.group(0) if hw else None,
            "s": v["jitter"]["share_bit_identical"],
            "pairs_differ": v["pairs_differ"], "pairs": v["pairs"],
            "failed": v["calls"] - v["ok_with_tokens"], "calls": v["calls"],
            "latency_median_ms": round(statistics.median(lat)) if lat else None,
        })
    return arms


def selftest():
    mk = lambda pairs: [{"pass": p, "n": n, "s": s} for p, n, s in pairs]
    # threshold at 2 in both passes
    t = mk([(p, n, 1.0 if n <= 2 else 0.3) for p in "AB" for n in range(1, 7)])
    assert reading(t) == ("threshold", {"k": 2}), reading(t)
    # one pass breaks the threshold (N=2 varies in B) -> not a threshold
    t2 = [dict(a) for a in t]
    next(a for a in t2 if a["pass"] == "B" and a["n"] == 2)["s"] = 0.9
    assert reading(t2)[0] != "threshold"
    # graded: falls step by step, no clean cut
    g = mk([(p, n, 1.0 - 0.15 * n + (0.01 if p == "B" else 0)) for p in "AB" for n in range(1, 7)])
    lab, det = reading(g)
    assert lab == "graded" and det["tau_b"] < -0.9, (lab, det)
    # no relation: flat at 0.5 with noise
    f = mk([(p, n, [0.5, 0.4, 0.6, 0.45, 0.55, 0.5][n - 1]) for p in "AB" for n in range(1, 7)])
    assert reading(f)[0] == "none", reading(f)
    # an arm missing from pass B (e.g. the deadline) -> incomplete, never a threshold
    inc = [a for a in t if not (a["pass"] == "B" and a["n"] == 3)]
    assert reading(inc)[0] == "incomplete" and reading(inc)[1]["missing"] == [("B", 3)], reading(inc)
    # v75 (nmax 4): 8 arms complete and threshold at 1; the same 8 arms read as incomplete under nmax 6
    v = mk([(p, n, 1.0 if n == 1 else 0.1) for p in "AB" for n in range(1, 5)])
    assert reading(v, nmax=4) == ("threshold", {"k": 1}), reading(v, nmax=4)
    assert reading(v)[0] == "incomplete"
    # tau-b known value: perfectly reversed order -> -1; with one tie in x
    assert kendall_tau_b([1, 2, 3], [3, 2, 1]) == -1.0
    assert abs(kendall_tau_b([1, 1, 2], [1, 2, 3]) - 2 / (3 * 2) ** 0.5) < 1e-12
    print("selftest: 9 checks passed")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
        sys.exit(0)
    argv = sys.argv[1:]
    nmax = 6
    if "--nmax" in argv:
        i = argv.index("--nmax"); nmax = int(argv[i + 1]); del argv[i:i + 2]
    d = argv[0] if argv else os.path.dirname(os.path.abspath(__file__))
    arms = load(d)
    print(f"{'arm':<12}{'N':>3}{'valid':>7}{'bit-identical':>15}{'pairs differ':>15}{'failed':>8}{'median ms':>11}")
    for a in sorted(arms, key=lambda a: (a["n"], a["pass"])):
        print(f"{a['arm']:<12}{a['n']:>3}{str(a['valid']):>7}{a['s']:>15.4f}{a['pairs_differ']:>9}/{a['pairs']:<5}"
              f"{a['failed']:>8}{a['latency_median_ms']:>11}")
    good = [a for a in arms if a["valid"] and a["s"] is not None]
    excluded = [a["arm"] for a in arms if a not in good]
    lab, det = reading(good, nmax) if good else ("no arms", {})
    print("excluded:", excluded or "none")
    print("reading:", lab, det)
    json.dump({"arms": arms, "reading": lab, "detail": det, "excluded": excluded},
              open(os.path.join(d, "result.json"), "w"), indent=1)
