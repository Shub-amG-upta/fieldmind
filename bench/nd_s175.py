"""M9-S175 / M9-S176 (pre-registered, reports/nd/m9_cause_prereg.md): does the margin law, frozen from M9-S172 pass a on the SM8650,
predict calls it was not fitted on?
    python -m bench.nd_s175 read <out dir> [threads] [v75|v79]   M9-S175: a fresh session (same protocol as M9-S172, new folder);
        v79 = G's twin, scored with law_v79 / wait_only_v79 frozen from G's M9-S172 pass a before the twin's first call
    python -m bench.nd_s175 cross <G's m9_s172_sm8750 dir> [threads]   M9-S176: the same frozen law on G's SM8750 M9-S172 rows
Frozen parameters: reports/nd/m9_s175_frozen.json (law_v75 = (a, b, c); wait_only_v75 = (a, c); fitted on M9-S172 SM8650 pass a only).
All 8 W arms are test data; nothing is re-fitted. "Changed", temperatures and validity are exactly as in bench/nd_s172.py.
Primary (both modes): Brier, log loss and AUC of the frozen law and of the frozen wait-only model on every usable W call.
  "the margin law holds"  if Brier_law < Brier_wait and AUC_law > AUC_wait and AUC_law >= AUC_MIN
  "the margin law fails"  if Brier_law >= Brier_wait and AUC_law <= AUC_wait
  "partly"                otherwise.  Calibration (observed vs predicted per arm and in total) is reported, not gating.
Secondaries (M9-S175 only; each registers one 24 Nov post hoc finding, reports/nd/rawdata_review_2026-11-24.md):
  S1 alternatives: share of changed answers (token ids, W0 arms, vs the fix) whose record is in known_alternatives -> "repeatable" if >= 0.5
  S2 size: per prompt with >= 3 changed calls in W0 and W60, median first-token top-20 max |dlogprob| W60 / W0 < 1 on >= 15 prompts
           -> "the wait shrinks the disturbance"
  S3 latency: within (prompt, token ids, arm) groups, log latency on T, call index and changed: changed coefficient > 0 with t >= 2
           -> "changed calls are slower"
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from datetime import datetime
from pathlib import Path

from bench import nd_s172 as S

FROZEN = Path(__file__).resolve().parent.parent / "reports/nd/m9_s175_frozen.json"
AUC_MIN = 0.80      # a choice, not derived: well above chance; M9-S172's own held-out AUC was 0.918
ALT_MIN, SIZE_MIN_PROMPTS, MIN_CHANGED = 0.5, 15, 3


def frozen() -> dict:
    return json.loads(FROZEN.read_text())


def p_law(law: dict, T: float, w: float) -> float:
    return S._p((law["a"], law["b_per_10C"], law["c_per_100us"]), T, w)


def p_wait(wo: dict, w: float) -> float:
    z = wo["a"] - wo["c_per_100us"] * w / 100
    return 1 / (1 + math.exp(-max(min(z, 40), -40)))


def auc(scores: list[float], y: list[int]) -> float | None:
    """Mann-Whitney AUC with average ranks for ties."""
    n1 = sum(y); n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return None
    order = sorted(range(len(scores)), key=lambda i: scores[i])
    ranks = [0.0] * len(scores); i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and scores[order[j + 1]] == scores[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return (sum(r for r, c in zip(ranks, y) if c) - n1 * (n1 + 1) / 2) / (n1 * n0)


def scores(ps: list[float], y: list[int]) -> dict:
    eps = 1e-12
    return {"brier": round(sum((p - c) ** 2 for p, c in zip(ps, y)) / len(y), 5),
            "logloss": round(-sum(c * math.log(max(p, eps)) + (1 - c) * math.log(max(1 - p, eps)) for p, c in zip(ps, y)) / len(y), 5),
            "auc": None if auc(ps, y) is None else round(auc(ps, y), 4)}


def primary(arm_pts: dict[str, list], fz: dict, chip: str = "v75") -> dict:
    """arm_pts: arm -> [(T, wait, changed)] for the 8 W arms. chip picks the frozen law_<chip> / wait_only_<chip>."""
    fz = {"law_v75": fz[f"law_{chip}"], "wait_only_v75": fz[f"wait_only_{chip}"]}
    allp = [p for a in sorted(arm_pts) for p in arm_pts[a]]
    y = [c for *_, c in allp]
    pl = [p_law(fz["law_v75"], T, w) for T, w, _ in allp]
    pw = [p_wait(fz["wait_only_v75"], w) for _, w, _ in allp]
    law, wait = scores(pl, y), scores(pw, y)
    out = {"calls": len(y), "changed": sum(y), "law": law, "wait_only": wait,
           "calibration": {a: {"observed": sum(c for *_, c in v),
                               "predicted": round(sum(p_law(fz["law_v75"], T, w) for T, w, _ in v), 1)} for a, v in arm_pts.items()}}
    la, wa = law["auc"], wait["auc"]
    if la is None or wa is None:
        out["reading"] = "no reading"
    elif law["brier"] < wait["brier"] and la > wa and la >= AUC_MIN:
        out["reading"] = "the margin law holds"
    elif law["brier"] >= wait["brier"] and la <= wa:
        out["reading"] = "the margin law fails"
    else:
        out["reading"] = "partly"
    return out


def tok_rec(r: dict) -> str:
    return hashlib.sha1(json.dumps([t["id"] for t in r["tokens"]]).encode()).hexdigest()[:12]


def first_size(r: dict, ref_top: dict) -> float | None:
    T = r["tokens"][0]["top"]; com = set(ref_top) & set(T)
    return max(abs(ref_top[k] - T[k]) for k in com) if com else None


def s1_alternatives(w0_rows: list[dict], ref_tok: dict, known: dict, chip: str = "v75") -> dict:
    ch = [r for r in w0_rows if r["id"] in ref_tok and tok_rec(r) != ref_tok[r["id"]]]
    hit = sum(tok_rec(r) in set(known.get(f"{chip}:{r['id']}", [])) for r in ch)
    share = hit / len(ch) if ch else None
    return {"changed_answers": len(ch), "seen_before": hit, "share": None if share is None else round(share, 3),
            "reading": "no reading" if share is None else ("repeatable" if share >= ALT_MIN else "not repeatable")}


def s2_size(size_by: dict) -> dict:
    """size_by: prompt -> {"W0": [sizes], "W60": [sizes]} over changed calls."""
    import statistics as st
    rat = {p: st.median(v["W60"]) / st.median(v["W0"]) for p, v in size_by.items()
           if len(v.get("W0", [])) >= MIN_CHANGED and len(v.get("W60", [])) >= MIN_CHANGED and st.median(v["W0"]) > 0}
    below = sum(x < 1 for x in rat.values())
    return {"prompts": len(rat), "below_1": below, "median_ratio": round(st.median(rat.values()), 3) if rat else None,
            "reading": "the wait shrinks the disturbance" if below >= SIZE_MIN_PROMPTS else "not shown"}


def s3_latency(recs: list[tuple]) -> dict:
    """recs: (group key, T, call index, changed, latency_ms). Demeaned within groups that hold both outcomes."""
    import numpy as np
    G: dict = {}
    for g, *rest in recs:
        G.setdefault(g, []).append(rest)
    X, y = [], []
    for v in G.values():
        if len(v) < 3 or len({c for _, _, c, _ in v}) < 2:
            continue
        m = [sum(x[k] for x in v) / len(v) for k in range(3)]; ml = sum(math.log(x[3]) for x in v) / len(v)
        for T, i, c, lat in v:
            X.append([T - m[0], i - m[1], c - m[2]]); y.append(math.log(lat) - ml)
    if len(y) < 10:
        return {"n": len(y), "reading": "no reading"}
    X, y = np.array(X), np.array(y)
    b = np.linalg.lstsq(X, y, rcond=None)[0]; s2 = float(np.sum((y - X @ b) ** 2) / (len(y) - 3))
    se = float(np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))[2]); t = float(b[2]) / se
    return {"n": len(y), "changed_pct": round(100 * float(b[2]), 3), "t": round(t, 2),
            "reading": "changed calls are slower" if b[2] > 0 and t >= 2 else "not shown"}


def load(d: Path, want_threads: int):
    from bench.nd_s135 import arm_stats, threads_ok, D_MIN_VARYING, FIX_MAX_VARYING
    log = (d / "m9.log").read_text(errors="replace")
    t_run = {Path(f).name: datetime.strptime(t, "%Y-%m-%d %H:%M:%S").timestamp() for t, f in S._RUN.findall(log)}
    samples = [(float(a), float(b)) for a, b in (l.split()[:2] for l in (d / "temps.tsv").read_text().splitlines()) if b != "None"]
    rows = {a: [json.loads(x) for x in open(d / f"{a}.jsonl") if x.strip()] for a in S.ARMS}
    ref = S.reference([rows["C_a"], rows["C_b"]])
    arm_pts, matched, extra = {}, [], {}
    for a in S.W_ARMS_A + S.W_ARMS_B:
        temps = S.temp_at(S.call_times(rows[a], t_run[a]), samples)
        matched += [t is not None for t in temps]
        arm_pts[a] = S.points(rows[a], temps, ref, S.WAIT[S.cls_of(a)])
        extra[a] = [(i, r, T) for i, (r, T) in enumerate(zip(rows[a], temps))
                    if i >= S.SKIP and S.record(r) is not None and T is not None and r["id"] in ref]
    lane = {a: (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else "" for a in S.ARMS}
    st = {a: arm_stats(rows[a]) for a in S.ARMS}
    validity = {"C_fixes": all(st[a]["varying"] <= FIX_MAX_VARYING for a in ("C_a", "C_b")),
                "W0_varies": all(st[a]["varying"] >= D_MIN_VARYING for a in ("W0_a", "W0_b")),
                "threads_ok": all(threads_ok(lane[a], want_threads) for a in S.ARMS),
                "flags_ok": all(S.flags_ok(lane[a], a) for a in S.ARMS),
                "temps_matched": sum(matched) / max(1, len(matched)) >= S.MIN_MATCHED}
    return rows, ref, arm_pts, extra, validity


def read_dir(d: Path, want_threads: int, cross: bool = False, chip: str = "v75") -> dict:
    fz = frozen()
    if f"law_{chip}" not in fz:
        return {"reading": f"no reading: law_{chip} not frozen yet"}
    rows, ref, arm_pts, extra, validity = load(d, want_threads)
    out: dict = {"mode": "M9-S176 cross-chip" if cross else "M9-S175 new session", "validity": validity}
    if not all(validity.values()):
        out["reading"] = "no reading"
        return out
    out["primary"] = primary(arm_pts, fz, chip); out["reading"] = out["primary"]["reading"]
    if cross:
        return out
    c_rows = [r for a in ("C_a", "C_b") for r in rows[a][S.SKIP:] if S.record(r) is not None]
    ref_tok = {r["id"]: tok_rec(r) for r in c_rows}; ref_top = {r["id"]: r["tokens"][0]["top"] for r in c_rows}
    w0 = [r for a in ("W0_a", "W0_b") for _, r, _ in extra[a]]
    out["S1"] = s1_alternatives(w0, ref_tok, fz["known_alternatives"], chip)
    size_by: dict = {}
    for a in S.W_ARMS_A + S.W_ARMS_B:
        c = S.cls_of(a)
        if c not in ("W0", "W60"):
            continue
        for _, r, _ in extra[a]:
            if S.record(r) != ref[r["id"]]:
                x = first_size(r, ref_top[r["id"]])
                if x:
                    size_by.setdefault(r["id"], {}).setdefault(c, []).append(x)
    out["S2"] = s2_size(size_by)
    recs = [((r["id"], tok_rec(r), a), T, i, int(S.record(r) != ref[r["id"]]), r["latency_ms"])
            for a in S.W_ARMS_A + S.W_ARMS_B for i, r, T in extra[a] if r.get("latency_ms")]
    out["S3"] = s3_latency(recs)
    return out


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] in ("read", "cross"):
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4, sys.argv[1] == "cross",
                                  sys.argv[4] if len(sys.argv) > 4 else "v75"), indent=1))
    else:
        print(__doc__)
