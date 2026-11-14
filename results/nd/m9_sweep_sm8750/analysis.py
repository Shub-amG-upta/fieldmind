"""Amendment M9-21 (reports/nd/m9_cause_prereg.md): wait sweep reading.
    python analysis.py [dir]      python analysis.py --selftest
"""
from __future__ import annotations
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
WAITS = [0, 1, 5, 10, 30, 100]


def tau_b(x, y):
    n = len(x); c = d = tx = ty = 0
    for i in range(n):
        for j in range(i + 1, n):
            a = (x[i] > x[j]) - (x[i] < x[j]); b = (y[i] > y[j]) - (y[i] < y[j])
            if a and b:
                c += a == b; d += a != b
            elif a and not b:
                ty += 1
            elif b and not a:
                tx += 1
    den = ((c + d + tx) * (c + d + ty)) ** 0.5
    return (c - d) / den if den else 0.0


def reading(sh: dict) -> dict:
    """sh: {('A'|'B', wait): share}. Returns the registered reading."""
    if any((p, w) not in sh for p in "AB" for w in WAITS):
        return {"reading": "incomplete"}
    if not (sh[("A", 100)] >= 0.99 and sh[("B", 100)] >= 0.99):
        return {"reading": "not reproduced"}
    for k, w in enumerate(WAITS):
        if sh[("A", w)] >= 0.99 and sh[("B", w)] >= 0.99:
            if all(sh[("A", v)] < 0.95 and sh[("B", v)] < 0.95 for v in WAITS[:k]):
                return {"reading": f"threshold at {w} us", "w_star": w, "between": [WAITS[k - 1] if k else None, w]}
            break
    xs = [w for p in "AB" for w in WAITS]
    ys = [sh[(p, w)] for p in "AB" for w in WAITS]
    t = tau_b(xs, ys)
    ta = tau_b(WAITS, [sh[("A", w)] for w in WAITS])
    tb = tau_b(WAITS, [sh[("B", w)] for w in WAITS])
    if t >= 0.6 and ta * tb > 0:
        return {"reading": "graded", "tau_b": round(t, 3)}
    return {"reading": "no dose-response", "tau_b": round(t, 3)}


def load(d: Path) -> dict:
    from bench.nd_probs import analyse
    sh, extra = {}, {}
    for p in "AB":
        for w in WAITS:
            f = d / f"{p}_W{w}.jsonl"
            if not f.exists():
                continue
            rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
            sh[(p, w)] = list(analyse(rows[2:]).values())[0]["jitter"]["share_bit_identical"]
            extra[f"{p}_W{w}"] = {"share": sh[(p, w)], "failed": sum(r["status"] != "ok" for r in rows)}
    return {"arms": extra} | reading(sh)


def selftest() -> int:
    f = 0

    def ck(n, ok):
        nonlocal f
        print(("PASS " if ok else "FAIL ") + n)
        f += 0 if ok else 1
    mk = lambda vals: {(p, w): v for p in "AB" for w, v in zip(WAITS, vals)}
    ck("threshold at 5", reading(mk([0.02, 0.1, 1, 1, 1, 1]))["reading"] == "threshold at 5 us")
    ck("threshold at 1", reading(mk([0.02, 1, 1, 1, 1, 1]))["reading"] == "threshold at 1 us")
    ck("graded", reading(mk([0.02, 0.3, 0.6, 0.97, 0.98, 1]))["reading"] == "graded")
    ck("not reproduced", reading(mk([0.02, 0.3, 0.6, 0.9, 0.9, 0.9]))["reading"] == "not reproduced")
    ck("no dose-response", reading(mk([0.97, 0.2, 0.6, 0.1, 0.4, 1]))["reading"] == "no dose-response")
    ck("threshold at 100 when every smaller wait varies", reading(mk([0.5, 0.2, 0.6, 0.1, 0.4, 1]))["reading"] == "threshold at 100 us")
    ck("incomplete", reading({("A", 0): 1})["reading"] == "incomplete")
    ck("borderline below w* blocks threshold", reading(mk([0.02, 0.96, 1, 1, 1, 1]))["reading"] != "threshold at 5 us")
    print(f"{8 - f} passed, {f} failed")
    return 1 if f else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    print(json.dumps(load(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent), indent=1))
