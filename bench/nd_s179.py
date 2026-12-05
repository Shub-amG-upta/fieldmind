"""M9-S179 scorer: weight format x model x chip (amendment M9-S179, reports/nd/m9_cause_prereg.md; written before any row).

Per model, formats f1 (baseline, Q4_0) f2 [f3]: arms are the palindrome of [C f1, D f1, C f2? ...] built by arm_names(): first half
C<f1>_a D<f1>_a D<f2>_a C<f2>_a [C<f3>_a D<f3>_a], second half the reverse with _b. (C = ND_HMX_NHVX=1, D = default.) Codes: 4 = Q4_0, 8 = Q8_0, h = F16.
"Changed" = a call's full record differs from its own format's fix record (that format's C arms, which must agree); first SKIP calls and failed calls set aside.
Per format: R1 "varies" (both D arms >= 3 of 20 prompts varying) / "repeatable" (both <= 1) / "partly"; R2 "the fix holds" (both C arms <= 1) / "the fix leaks".
R3 per format other than the baseline: changed calls vs the baseline's, two-sided Fisher, alpha 0.05 / (number of other formats) -> "<fmt> changes more / less often" or "no format effect shown".
Validity: fix records agree per format; threads as registered; every arm's lane log shows every layer offloaded and a nonzero HTP0 model buffer.

    python -m bench.nd_s179 read <dir> <threads> <codes, e.g. 48h or 48>
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

from bench.nd_s172 import SKIP, record, reference

NAMES = {"4": "Q4_0", "8": "Q8_0", "h": "F16"}
VARIES_MIN = 3      # registered R1
FIX_MAX = 1         # registered R1 ("repeatable") and R2
ALPHA = 0.05        # registered R3, divided by the number of formats compared with the baseline
_OFF = re.compile(r"offloaded (\d+)/(\d+) layers")
_BUF = re.compile(r"HTP0 model buffer size = *([\d.]+) MiB")


def arm_names(codes: str) -> list[str]:
    seq = []
    for i, c in enumerate(codes):
        seq += [f"C{c}", f"D{c}"] if i % 2 == 0 else [f"D{c}", f"C{c}"]      # alternate, so the D arms of neighbouring formats are adjacent
    return [f"{x}_a" for x in seq] + [f"{x}_b" for x in reversed(seq)]


def on_npu(lane: str) -> bool:
    o, b = _OFF.search(lane), _BUF.search(lane)
    return bool(o and o.group(1) == o.group(2) and b and float(b.group(1)) > 0)


def changed(rows: list[dict], ref: dict) -> list[int]:
    out = []
    for i, r in enumerate(rows):
        k = record(r)
        if i < SKIP or k is None or r["id"] not in ref:
            continue
        out.append(int(k != ref[r["id"]]))
    return out


def score(rows: dict[str, list[dict]], lanes: dict[str, str], threads: int, codes: str) -> dict:
    from scipy.stats import fisher_exact
    from bench.nd_s135 import arm_stats, threads_ok
    arms = arm_names(codes)
    out: dict = {"codes": codes, "arms": {}}
    refs, ok_ref = {}, True
    for c in codes:
        try:
            refs[c] = reference([rows[f"C{c}_a"], rows[f"C{c}_b"]])
        except ValueError:
            ok_ref = False
    st = {a: arm_stats(rows[a]) for a in arms}
    out["validity"] = {"fix_records_agree": ok_ref,
                       "threads_ok": all(threads_ok(lanes[a], threads) for a in arms),
                       "all_layers_on_npu": all(on_npu(lanes[a]) for a in arms)}
    for a in arms:
        m = _BUF.search(lanes[a])
        out["arms"][a] = {"varying": st[a]["varying"], "calls": st[a]["calls"], "failed": st[a]["failed"],
                          "median_s": st[a].get("median_s"), "htp0_mib": float(m.group(1)) if m else None}
    if not all(out["validity"].values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, v in out["validity"].items() if not v) + ")"
        return out
    base = codes[0]
    for c in codes:
        dv = [st[f"D{c}_a"]["varying"], st[f"D{c}_b"]["varying"]]
        cv = [st[f"C{c}_a"]["varying"], st[f"C{c}_b"]["varying"]]
        ch = changed(rows[f"D{c}_a"], refs[c]) + changed(rows[f"D{c}_b"], refs[c])
        out[NAMES[c]] = {"R1": "varies" if min(dv) >= VARIES_MIN else "repeatable" if max(dv) <= FIX_MAX else "partly",
                         "R2": "the fix holds" if max(cv) <= FIX_MAX else "the fix leaks",
                         "D_varying": dv, "C_varying": cv, "changed": [sum(ch), len(ch)]}
    a0, n0 = out[NAMES[base]]["changed"]
    alpha = ALPHA / max(1, len(codes) - 1)
    parts = [f"{NAMES[base]} {out[NAMES[base]]['R1']} / {out[NAMES[base]]['R2']}"]
    for c in codes[1:]:
        a1, n1 = out[NAMES[c]]["changed"]
        p = float(fisher_exact([[a1, n1 - a1], [a0, n0 - a0]], alternative="two-sided").pvalue) if n0 and n1 else None
        r3 = ("no format effect shown" if p is None or p >= alpha else
              f"{NAMES[c]} changes more often" if a1 / n1 > a0 / n0 else f"{NAMES[c]} changes less often")
        out[NAMES[c]]["R3"] = {"p_two_sided": p, "alpha": alpha, "reading": r3}
        parts.append(f"{NAMES[c]} {out[NAMES[c]]['R1']} / {out[NAMES[c]]['R2']}; {r3}")
    out["reading"] = "; ".join(parts)
    return out


def read_dir(d: Path, threads: int, codes: str) -> dict:
    arms = arm_names(codes)
    rows = {a: [json.loads(x) for x in open(d / f"{a}.jsonl") if x.strip()] for a in arms}
    lanes = {a: (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else "" for a in arms}
    return score(rows, lanes, threads, codes)


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4]), indent=1))
    else:
        print(__doc__)
