"""M9-S178 scorer: quantization x chip (amendment M9-S178, reports/nd/m9_cause_prereg.md; written before any row).

Arms C4_a D4_a D8_a C8_a | C8_b D8_b D4_b C4_b (4 = Q4_0, 8 = Q8_0; C = ND_HMX_NHVX=1, D = default). "Changed" = a call's full record
differs from its own format's fix record (that format's C arms, which must agree); first SKIP calls of an arm and failed calls set aside.
R1 per format: "varies" (both D arms >= 3 of 20 prompts varying) / "repeatable" (both <= 1) / "partly".
R2 per format: "the fix holds" (both C arms <= 1 prompt varying) / "the fix leaks".
R3: changed calls D4 (a+b) vs D8 (a+b), two-sided Fisher; p < 0.05 -> "Q8_0 changes more often" / "less often", else "no format effect shown".

    python -m bench.nd_s178 read results/nd/m9_s178_sm8650 4      (8 Gen 3)
    python -m bench.nd_s178 read results/nd/m9_s178_sm8750 6      (8 Elite)
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

from bench.nd_s172 import SKIP, record, reference

ARMS = ("C4_a", "D4_a", "D8_a", "C8_a", "C8_b", "D8_b", "D4_b", "C4_b")
VARIES_MIN = 3      # registered R1
FIX_MAX = 1         # registered R1 ("repeatable") and R2
ALPHA = 0.05        # registered R3


def changed(rows: list[dict], ref: dict) -> list[int]:
    out = []
    for i, r in enumerate(rows):
        k = record(r)
        if i < SKIP or k is None or r["id"] not in ref:
            continue
        out.append(int(k != ref[r["id"]]))
    return out


def first_size(rows: list[dict], ref_rows: list[dict]) -> float | None:
    """Median over changed calls of max |delta logprob| over the first token's top 20, against the fix call of the same prompt."""
    top = {}
    for r in ref_rows[SKIP:]:
        if r.get("status") == "ok" and r.get("tokens") and "top" in r["tokens"][0]:
            top.setdefault(r["id"], r["tokens"][0]["top"])
    ref = reference([ref_rows])
    sizes = []
    for i, r in enumerate(rows):
        k = record(r)
        if i < SKIP or k is None or r["id"] not in ref or k == ref[r["id"]] or r["id"] not in top or "top" not in r["tokens"][0]:
            continue
        T = r["tokens"][0]["top"]; com = set(T) & set(top[r["id"]])
        if com:
            sizes.append(max(abs(T[x] - top[r["id"]][x]) for x in com))
    return statistics.median(sizes) if sizes else None


def score(rows: dict[str, list[dict]], lanes: dict[str, str], threads: int) -> dict:
    from scipy.stats import fisher_exact
    from bench.nd_s135 import arm_stats, threads_ok
    out: dict = {}
    refs, ok_ref = {}, True
    for q in ("4", "8"):
        try:
            refs[q] = reference([rows[f"C{q}_a"], rows[f"C{q}_b"]])
        except ValueError:
            ok_ref = False
    st = {a: arm_stats(rows[a]) for a in ARMS}
    out["validity"] = {"fix_records_agree": ok_ref, "threads_ok": all(threads_ok(lanes[a], threads) for a in ARMS)}
    out["arms"] = {a: {"varying": st[a]["varying"], "calls": st[a]["calls"], "failed": st[a]["failed"], "median_s": st[a].get("median_s")}
                   for a in ARMS}
    if not all(out["validity"].values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, v in out["validity"].items() if not v) + ")"
        return out
    for q, name in (("4", "Q4_0"), ("8", "Q8_0")):
        dv = [st[f"D{q}_a"]["varying"], st[f"D{q}_b"]["varying"]]
        cv = [st[f"C{q}_a"]["varying"], st[f"C{q}_b"]["varying"]]
        r1 = "varies" if min(dv) >= VARIES_MIN else "repeatable" if max(dv) <= FIX_MAX else "partly"
        r2 = "the fix holds" if max(cv) <= FIX_MAX else "the fix leaks"
        ch = changed(rows[f"D{q}_a"], refs[q]) + changed(rows[f"D{q}_b"], refs[q])
        out[name] = {"R1": r1, "R2": r2, "D_varying": dv, "C_varying": cv, "changed": [sum(ch), len(ch)],
                     "size_median": first_size(rows[f"D{q}_a"] + rows[f"D{q}_b"], rows[f"C{q}_a"])}
    (a4, n4), (a8, n8) = out["Q4_0"]["changed"], out["Q8_0"]["changed"]
    p = float(fisher_exact([[a8, n8 - a8], [a4, n4 - a4]], alternative="two-sided").pvalue) if n4 and n8 else None
    if p is not None and p < ALPHA:
        r3 = "Q8_0 changes more often" if a8 / n8 > a4 / n4 else "Q8_0 changes less often"
    else:
        r3 = "no format effect shown"
    out["R3"] = {"p_two_sided": p, "reading": r3}
    out["reading"] = f"Q4_0 {out['Q4_0']['R1']} / {out['Q4_0']['R2']}; Q8_0 {out['Q8_0']['R1']} / {out['Q8_0']['R2']}; {r3}"
    return out


def read_dir(d: Path, threads: int) -> dict:
    rows = {a: [json.loads(x) for x in open(d / f"{a}.jsonl") if x.strip()] for a in ARMS}
    lanes = {a: (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else "" for a in ARMS}
    return score(rows, lanes, threads)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3])), indent=1))
    else:
        print(__doc__)
