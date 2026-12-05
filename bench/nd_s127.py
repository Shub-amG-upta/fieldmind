"""M9-S127 (pre-registered): does the thread fix hold under stress for two more models? The registered reading per model.

    python -m bench.nd_s127 read <model>:<D.jsonl>:<T.jsonl> ...

Per file bench.nd_s124.file_score (first 2 calls aside; odd calls that are a prompt's first occurrence are the known
deterministic first-call quirk and are not counted against the fix). Reading per model: "no stress variation" if D has no odd
call (no fix reading); else "the fix holds under stress" if T has 0 odd calls outside first occurrences; else "the fix breaks".
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_s124  # noqa: E402


def reading(d: dict, t: dict) -> str:
    if d["odd"] == 0:
        return "no stress variation (no fix reading)"
    return "the fix holds under stress" if t["odd_not_first"] == 0 else "the fix breaks under stress"


def main(argv=None) -> int:
    a = sys.argv[1:] if argv is None else argv
    if not a or a[0] != "read":
        print(__doc__)
        return 2
    out = {}
    for spec in a[1:]:
        model, d, t = spec.split(":")
        rd = lambda p: nd_s124.file_score([json.loads(x) for x in open(p) if x.strip()]) if os.path.exists(p) else None  # noqa: E731
        sd, st = rd(d), rd(t)
        out[model] = {"D": sd, "T": st, "reading": reading(sd, st) if sd and st else "not run"}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
