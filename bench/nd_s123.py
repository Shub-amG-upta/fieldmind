"""M9-S123 (pre-registered, reports/nd/m9_cause_prereg.md): LiteRT on non-Qualcomm phone NPUs (vivo X300 / MediaTek, Pixel /
Tensor). Per phone: M9-S117's tiers (LITE, MEDIUM, VERY_HARD with two processes) by bench.nd_litert_s117, plus A1 (one process,
VERY HARD prompts, M9-S119's rule). Across phones, the registered cross-vendor reading.
    python -m bench.nd_s123 phone <out dir>                 # one phone's tiers + A1 -> phone.json
    python -m bench.nd_s123 cross <phone.json> [...]         # the cross-vendor reading over the phones that ran
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CALLS = {"LITE": 300, "MEDIUM": 600, "VERY_HARD": 600, "A1": 600}   # per file, as M9-S117 / M9-S119
MIN_ROWS = 0.95                                                     # validity: each file >= 95 % of its calls as rows
TIERS = ("LITE", "MEDIUM", "VERY_HARD")


def file_ok(rows: list[dict], calls: int) -> bool:
    return len(rows) >= MIN_ROWS * calls


def phone_reading(tiers: dict[str, str], a1: str) -> str:
    """One phone, from the tier readings ('holds' / 'varies' / 'fails' / 'invalid') and A1's."""
    rs = [tiers.get(t, "not run") for t in TIERS] + [a1]
    if any(r in ("invalid", "not run") for r in rs):
        return "no reading (a file is short or missing)"
    one_proc = [tiers["LITE"], tiers["MEDIUM"], a1]
    if "varies" in one_proc:
        return "varies in one process"
    if tiers["VERY_HARD"] == "varies":
        return "varies under two processes only"
    if "fails" in rs:
        return "fails (no text change)"
    return "holds everywhere"


def cross_vendor(phones: dict[str, str]) -> str:
    """Registered: 'only on the Qualcomm NPU' if every phone that ran holds everywhere; 'across vendors under two processes'
    if VERY HARD varies and A1 holds on a phone (none varies in one process); 'across vendors' if A1 or an earlier tier varies."""
    ran = {k: v for k, v in phones.items() if not v.startswith("no reading") and v != "NPU not reachable on this phone"}
    if not ran:
        return "no reading (no phone ran on its NPU)"
    if any(v == "varies in one process" for v in ran.values()):
        return "LiteRT varies across vendors"
    if any(v == "varies under two processes only" for v in ran.values()):
        return "LiteRT varies across vendors under two processes"
    if all(v == "holds everywhere" for v in ran.values()):
        return "LiteRT varies only on the Qualcomm NPU"
    return "no reading (a phone fails without text changes)"


def _load(p: str) -> list[dict]:
    return [json.loads(x) for x in open(p)] if os.path.exists(p) else []


def phone(out: str) -> dict:
    from bench import nd_litert, nd_litert_s117
    files = {"LITE": ["LITE_1"], "MEDIUM": ["MEDIUM_1"], "VERY_HARD": ["VERY_HARD_1", "VERY_HARD_2"], "A1": ["A1_1"]}
    res, read = {}, {}
    for t, fs in files.items():
        rows = [_load(f"{out}/{f}.jsonl") for f in fs]
        if not all(file_ok(r, CALLS[t]) for r in rows):
            read[t] = "invalid"
            res[t] = {"rows": [len(r) for r in rows], "reading": "invalid"}
            continue
        sc = [nd_litert.score(r) for r in rows]
        read[t] = nd_litert_s117.tier_reading([nd_litert_s117.file_reading(s) for s in sc])
        res[t] = {"rows": [len(r) for r in rows], "odd": [s["odd"] for s in sc],
                  "prompts_text_varying": [s["prompts_text_varying"] for s in sc], "reading": read[t]}
    a1 = read.pop("A1")
    probe = json.load(open(f"{out}/probe.json")) if os.path.exists(f"{out}/probe.json") else {}
    return {"phone": probe.get("props", {}).get("ro.product.model"), "chip": probe.get("plan", {}).get("chip"),
            "tiers": res, "reading": phone_reading(read, a1)}


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "phone":
        print(json.dumps(phone(sys.argv[2]), indent=1))
    elif len(sys.argv) >= 3 and sys.argv[1] == "cross":
        ph = {f: json.load(open(f))["reading"] for f in sys.argv[2:]}
        print(json.dumps({"phones": ph, "reading": cross_vendor(ph)}, indent=1))
    else:
        print(__doc__)
