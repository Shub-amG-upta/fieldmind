"""M9-S220: why does the prompt cache change some replies (with the fix on)? Two parts.

(A) Margin analysis on existing runs (M9-S208, S208e, S208f; no new call). The cached (warm) copy evaluates only the
    prompt's LAST token on top of the cached KV (all warm prompt evals are 1 token in the lane logs); the uncached copy
    evaluates it inside a 231-743-token batch. For each prompt whose warm reply text differs from the uncached one, take
    the first token position where the two modal token records differ and read, in the UNCACHED record, the log-probability
    gap between the uncached token and the warm token (the warm token from the uncached top-20; absent = outside the top 20).
        python -m bench.nd_s220 margins <run dir> [<run dir> ...]
(B) CPU check (new run, `results/nd/run_m9_s220.sh`): the same cold / warm pairs on the board's CPU lane, cache off vs on.
        python -m bench.nd_s220 cpu <out dir>

Readings (registered in reports/nd/m9_cause_prereg.md, "Amendment M9-S220", before (A) was computed or (B) run):
  (A) "near-tie flips"   every differing prompt's gap <= NEAR (0.10 nats)
      "not near ties"    any gap >= FAR (1.0 nats) or the warm token outside the uncached top 20
      "mixed"            otherwise
  (B) "the cache changes CPU replies too"  some prompt's warm modal text differs from the uncached modal text in BOTH reps
                                          of the comparison (the cached arm's warm copies vs the uncached arm's copies)
      "no cache effect on the CPU"         no prompt differs
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

NEAR = 0.10      # DESIGN: a "near tie" (nats); range 0.05-0.2
FAR = 1.0        # DESIGN: clearly not a tie (nats)
UNCACHED = ("F_n_a", "F_n_b")
CACHED = ("F_c_a", "F_c_b")


def _base(i: str) -> str:
    return i[:-1] if i and i[-1] in "cw" else i


def _ok(r: dict) -> bool:
    return r.get("status") == "ok" and bool(r.get("tokens"))


def modal_record(rows: list[dict]) -> dict | None:
    """The most common token-id sequence among the rows (ties: the first seen); returns one row with that sequence."""
    seqs = collections.Counter()
    first = {}
    for r in rows:
        if not _ok(r):
            continue
        k = tuple(t["id"] for t in r["tokens"])
        seqs[k] += 1
        first.setdefault(k, r)
    if not seqs:
        return None
    return first[seqs.most_common(1)[0][0]]


def gap(u: dict, w: dict) -> dict | None:
    """First differing position of two records; the uncached gap there (None if the sequences are equal)."""
    for i, (a, b) in enumerate(zip(u["tokens"], w["tokens"])):
        if a["id"] != b["id"]:
            top = {int(k): v for k, v in (a.get("top") or {}).items()}
            alt = top.get(int(b["id"]))
            return {"pos": i, "u_token": a["id"], "w_token": b["id"], "u_logprob": a["logprob"],
                    "w_in_u_top": alt is not None, "gap": None if alt is None else round(a["logprob"] - alt, 4)}
    if len(u["tokens"]) != len(w["tokens"]):
        return {"pos": min(len(u["tokens"]), len(w["tokens"])), "length_only": True, "w_in_u_top": True, "gap": 0.0}
    return None


def margins(rows_u: list[dict], rows_w: list[dict]) -> dict:
    """rows_u: every row of the uncached arms; rows_w: the warm ('w') rows of the cached arms."""
    by_u, by_w = collections.defaultdict(list), collections.defaultdict(list)
    for r in rows_u:
        by_u[_base(r["id"])].append(r)
    for r in rows_w:
        if r["id"].endswith("w"):
            by_w[_base(r["id"])].append(r)
    out = {}
    for p in sorted(set(by_u) & set(by_w), key=lambda x: int(x) if x.isdigit() else x):
        u, w = modal_record(by_u[p]), modal_record(by_w[p])
        if not u or not w or u.get("reply") == w.get("reply"):
            continue
        g = gap(u, w)
        if g is not None:
            out[p] = g
    return out


def reading_a(per_prompt: dict) -> str:
    if not per_prompt:
        return "no differing prompt"
    gaps = [g for g in per_prompt.values()]
    if any(not g["w_in_u_top"] or (g["gap"] is not None and g["gap"] >= FAR) for g in gaps):
        return "not near ties"
    if all(g["gap"] is not None and g["gap"] <= NEAR for g in gaps):
        return "near-tie flips"
    return "mixed"


def load(d: Path, arms) -> list[dict]:
    rows = []
    for a in arms:
        f = d / f"{a}.jsonl"
        if f.exists():
            rows += [json.loads(x) for x in open(f) if x.strip()]
    return rows


def cmd_margins(dirs: list[str]) -> dict:
    res = {}
    allg = {}
    for d in dirs:
        p = Path(d)
        m = margins(load(p, UNCACHED), load(p, CACHED))
        res[p.name] = m
        allg.update({f"{p.name}:{k}": v for k, v in m.items()})
    return {"per_run": res, "differing_prompts": len(allg),
            "gaps": sorted(g["gap"] for g in allg.values() if g["gap"] is not None),
            "outside_top20": sum(not g["w_in_u_top"] for g in allg.values()),
            "reading": reading_a(allg)}


def reading_b(rows_n: list[dict], rows_c: list[dict]) -> dict:
    """CPU: modal text of the uncached arm (all copies) vs the cached arm's warm copies, per prompt."""
    def modal_text(rows, warm_only):
        by = collections.defaultdict(collections.Counter)
        for r in rows:
            if r.get("status") != "ok" or (warm_only and not r["id"].endswith("w")):
                continue
            by[_base(r["id"])][r.get("reply")] += 1
        return {p: c.most_common(1)[0][0] for p, c in by.items()}
    n, w = modal_text(rows_n, False), modal_text(rows_c, True)
    diff = sorted(p for p in set(n) & set(w) if n[p] != w[p])
    return {"prompts": len(set(n) & set(w)), "warm_differs": diff,
            "reading": "the cache changes CPU replies too" if diff else "no cache effect on the CPU"}


def cmd_cpu(d: str) -> dict:
    p = Path(d)
    rn, rc = load(p, ("C_n",)), load(p, ("C_c",))
    out = reading_b(rn, rc)
    out["calls"] = {"C_n": len(rn), "C_c": len(rc)}
    out["valid"] = all(len(x) >= 0.95 * 200 for x in (rn, rc)) and all(
        sum(r.get("status") == "ok" for r in x) >= 0.95 * len(x) for x in (rn, rc))
    if not out["valid"]:
        out["reading"] = "no reading: invalid (fewer than 95 % of 200 calls answered)"
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "margins":
        print(json.dumps(cmd_margins(a[1:]), indent=1))
    elif len(a) == 2 and a[0] == "cpu":
        print(json.dumps(cmd_cpu(a[1]), indent=1))
    else:
        print(__doc__)
