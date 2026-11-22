"""The race-free answer and the corruption signature (S, 22 Nov, post hoc analysis of finished runs; no board calls).

For llama.cpp's Hexagon backend the HMX-only thread cap (pin-hmxcap, ND_HMX_NHVX=1) never varies. This module asks, per default
call, whether its full token record (token ids, log-probabilities, top alternatives) is bit-identical to the cap's record for the
same prompt ("clean"), and whether the calls that are not clean ever repeat each other.

    python -m bench.nd_clean check <fix.jsonl[,fix2.jsonl]> <default.jsonl[,...]>    # with a fix arm as reference
    python -m bench.nd_clean mode <default.jsonl>                                    # no fix arm: modal record seen >= 2 times
"""
from __future__ import annotations

import collections
import hashlib
import json
import sys

SKIP = 2          # first calls of a session set aside, as every m9 scorer
MIN_MODE = 2      # without a fix arm, a prompt's modal record counts as its clean answer only if seen at least twice


def record(r: dict) -> str:
    return hashlib.sha256(json.dumps(r["tokens"], sort_keys=True).encode()).hexdigest()


def _ok(rows: list[dict]) -> list[dict]:
    return [r for r in rows[SKIP:] if r.get("status") == "ok" and r.get("tokens")]


def reference(fix_files: list[list[dict]]) -> dict:
    """The fix arm's one record per prompt; raises if the fix arm itself varies or two fix passes disagree."""
    ref: dict = {}
    for rows in fix_files:
        for r in _ok(rows):
            ref.setdefault(r["id"], set()).add(record(r))
    bad = [k for k, v in ref.items() if len(v) > 1]
    if bad:
        raise ValueError(f"the reference varies on {len(bad)} prompts")
    return {k: next(iter(v)) for k, v in ref.items()}


def signature(rows: list[dict], ref: dict | None = None) -> dict:
    """clean: calls equal to the reference (or, with ref None, to a modal record seen >= MIN_MODE times);
    off: the other calls; recurring: off records seen more than once (a corruption race gives 0); modal_is_ref: prompts whose
    modal record is the reference."""
    by = collections.defaultdict(list)
    for r in _ok(rows):
        if ref is None or r["id"] in ref:
            by[r["id"]].append(record(r))
    clean = off = recurring = modal_is_ref = 0
    for k, v in by.items():
        c = collections.Counter(v)
        mode, m = c.most_common(1)[0]
        if ref is not None:
            good = ref[k]
        else:
            good = mode if m >= MIN_MODE else None
        clean += c.get(good, 0) if good else 0
        rest = {h: n for h, n in c.items() if h != good}
        off += sum(rest.values())
        recurring += sum(n for n in rest.values() if n > 1)
        modal_is_ref += (ref is not None and m >= 1 and c[ref[k]] == m)
    n = clean + off
    return {"prompts": len(by), "calls": n, "clean": clean, "clean_share": round(clean / n, 4) if n else None,
            "off": off, "off_recurring_calls": recurring, "modal_is_ref": modal_is_ref if ref is not None else None}


def _load(spec: str) -> list[list[dict]]:
    return [[json.loads(x) for x in open(p)] for p in spec.split(",")]


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "check":
        ref = reference(_load(sys.argv[2]))
        print(json.dumps([signature(rows, ref) for rows in _load(sys.argv[3])], indent=1))
    elif len(sys.argv) == 3 and sys.argv[1] == "mode":
        print(json.dumps([signature(rows) for rows in _load(sys.argv[2])], indent=1))
    else:
        print(__doc__)
