"""Amendment M9-18 (reports/nd/m9_cause_prereg.md): is the cold-start effect real on the SM8750?
Per session: call 1 (prompt 0, pass 0) and call 2 (prompt 1, pass 0) are outliers when their log-probability sequence
differs from the same prompt's passes 1 and 2, which agree with each other.

    python analysis.py [dir]     python analysis.py --selftest
"""
from __future__ import annotations
import json, sys
from pathlib import Path


def seq(row):
    return json.dumps([[t["id"], t["logprob"], sorted(t["top"].items())] for t in row.get("tokens", [])])


def session(rows):
    by = {(r["id"], r["rep"]): r for r in rows if r.get("status") == "ok"}
    out = {}
    for call, pid in (("call1", 0), ("call2", 1)):
        r0, r1, r2 = (by.get((pid, k)) for k in (0, 1, 2))
        if not (r0 and r1 and r2):
            out[call] = {"outlier": None, "why": "missing call"}; continue
        agree = seq(r1) == seq(r2)
        out[call] = {"outlier": agree and seq(r0) != seq(r1), "later_passes_agree": agree,
                     "reply_differs": r0["reply"] != r1["reply"], "seq": seq(r0)}
    others = {}
    for pid in sorted({r["id"] for r in rows}):
        s = {seq(by[(pid, k)]) for k in (0, 1, 2) if (pid, k) in by}
        others[pid] = len(s)
    out["distinct_sequences_per_prompt"] = others
    return out


def reading(n):
    return "cold start replicates" if n >= 3 else ("absent" if n == 0 else "occasional")


def main(d: Path):
    res = {}
    for f in sorted(d.glob("S*.jsonl")):
        res[f.stem] = session([json.loads(l) for l in f.read_text().splitlines() if l.strip()])
    n = sum(1 for s in res.values() if s["call1"]["outlier"] or s["call2"]["outlier"])
    outl = [(k, c, s[c]["seq"]) for k, s in res.items() for c in ("call1", "call2") if s[c]["outlier"]]
    same = {c: len({q for _, cc, q in outl if cc == c}) for c in ("call1", "call2")}
    for s in res.values():
        for c in ("call1", "call2"): s[c].pop("seq", None)
    return {"sessions": res, "sessions_with_outlier": n, "of": len(res), "reading": reading(n),
            "distinct_outlier_sequences": same}


def selftest():
    def row(pid, rep, lp, reply="a"):
        return {"id": pid, "rep": rep, "status": "ok", "reply": reply, "tokens": [{"id": 1, "logprob": lp, "top": {"1": lp}}]}
    fails = 0
    def check(n, ok):
        nonlocal fails; print(("PASS " if ok else "FAIL ") + n); fails += 0 if ok else 1
    base = [row(p, k, -0.1) for k in range(3) for p in range(3)]
    check("no outlier", not session(base)["call1"]["outlier"])
    s = session([row(0, 0, -0.2)] + base[1:])
    check("call1 outlier found", s["call1"]["outlier"] and not s["call2"]["outlier"])
    s = session([r if (r["id"], r["rep"]) != (0, 2) else row(0, 2, -0.3) for r in base])
    check("later passes disagree: not an outlier", s["call1"]["outlier"] is False and not s["call1"]["later_passes_agree"])
    check("reading thresholds", (reading(0), reading(2), reading(3)) == ("absent", "occasional", "cold start replicates"))
    print(f"{4 - fails} passed, {fails} failed"); return 1 if fails else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv: sys.exit(selftest())
    print(json.dumps(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent), indent=1))
