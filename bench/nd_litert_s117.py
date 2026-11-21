"""M9-S117 (pre-registered): LiteRT-LM on the Qualcomm NPU under three stress tiers (LITE, MEDIUM, VERY HARD).

Each tier's process files are scored by bench.nd_litert.score (reply text is the record; first 2 calls set aside).
    python -m bench.nd_litert_s117 read <tier>=<a.jsonl>[,<b.jsonl>] ...      # readings per tier + study reading
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_litert  # noqa: E402

TIERS = ("LITE", "MEDIUM", "VERY_HARD")
MIN_ROWS_SHARE = 0.95          # DESIGN: a process file with fewer rows than this share of its calls is invalid


def file_reading(s: dict) -> str:
    """holds: no prompt with two reply texts and no failed call; varies: some prompt has two texts; fails: failures only."""
    if s.get("prompts_text_varying", 0) > 0:
        return "varies"
    return "fails" if s.get("failed", 0) > 0 else "holds"


def cross_process(a: list[dict], b: list[dict]) -> dict:
    """VERY HARD secondary: prompts whose modal reply text differs between the two concurrent processes."""
    def modal(rows):
        t = collections.defaultdict(collections.Counter)
        for r in rows[2:]:
            if r.get("status") == "ok" and r.get("tokens"):
                t[r["id"]][r["tokens"][0]["text"]] += 1
        return {k: c.most_common(1)[0][0] for k, c in t.items()}
    ma, mb = modal(a), modal(b)
    common = sorted(set(ma) & set(mb))
    return {"prompts_both": len(common), "prompts_modal_differs": sum(ma[k] != mb[k] for k in common)}


def tier_reading(readings: list[str]) -> str:
    if not readings:
        return "not run"
    if "varies" in readings:
        return "varies"
    return "fails" if "fails" in readings else "holds"


def study_reading(tiers: dict) -> str:
    """'holds at every tier' / 'varies from <first varying tier>' / 'fails (no text change) from <tier>'."""
    for t in TIERS:
        r = tiers.get(t, {}).get("reading")
        if r == "varies":
            return f"LiteRT NPU varies from tier {t}"
    for t in TIERS:
        if tiers.get(t, {}).get("reading") == "fails":
            return f"LiteRT NPU holds its text but fails calls from tier {t}"
    ran = [t for t in TIERS if tiers.get(t, {}).get("reading") == "holds"]
    return "LiteRT NPU holds at every tier" if len(ran) == len(TIERS) else f"holds where run ({', '.join(ran)})"


def read(specs: list[str], expected_calls: dict | None = None) -> dict:
    out = {"tiers": {}}
    for spec in specs:
        tier, files = spec.split("=", 1)
        rows_by_file = [[json.loads(x) for x in open(f)] for f in files.split(",") if os.path.exists(f)]
        scores = [nd_litert.score(rs) for rs in rows_by_file]
        t = {"files": [s | {"reading": file_reading(s)} for s in scores],
             "reading": tier_reading([file_reading(s) for s in scores])}
        if expected_calls and tier in expected_calls:
            t["valid_rows"] = all(len(rs) >= MIN_ROWS_SHARE * expected_calls[tier] for rs in rows_by_file)
        if len(rows_by_file) == 2:
            t["cross_process"] = cross_process(*rows_by_file)
        out["tiers"][tier] = t
    out["study"] = study_reading(out["tiers"])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    r = sub.add_parser("read")
    r.add_argument("specs", nargs="+")
    r.add_argument("--calls", default=None, help="expected calls per process file, e.g. LITE=300,MEDIUM=600,VERY_HARD=600")
    a = ap.parse_args(argv)
    exp = {k: int(v) for k, v in (x.split("=") for x in a.calls.split(","))} if a.calls else None
    print(json.dumps(read(a.specs, exp), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
