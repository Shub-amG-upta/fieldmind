"""#49 (M9-S61): where do two runs of the same prompt first split? Reads `llama-eval-callback` logs.

    python -m bench.nd_evalcb analyse <dir> [--arm ARM]

Log files are named `<arm>_p<prompt>_r<rep>.log` (one process per call). Each matched tensor in a log is a header line
    common_debug_cb_eval:  l_out-3 = (f32) ADD(...) = {...}
followed, in G's patched build (`paper_nd/patches/s49_evalcb/`), by `nd-hash <name> <fnv1a64 hex> <bytes>` (a 64-bit hash of
the tensor's raw bytes; also for quantized types) and, for non-quantized tensors, its edge values and `sum = <float>`.
(`    hash = <hex>` after the sum is also accepted.) A tensor's fingerprint is its hash when present, otherwise its float sum (marked
"sum only": equal sums do not prove equal bytes). Tensors are keyed by (name, occurrence), so a prompt longer than one
micro-batch, which runs the graph more than once, is compared occurrence by occurrence.

Per prompt, the runs are compared key by key in the first run's order: the **first diverging tensor** is the first key
whose fingerprint is not the same in every run; its layer is the number after the last '-' (`l_out-7` -> 7, None for
`result_output`). A prompt **varies** when the last `result_output` occurrence differs between runs. Text only; plant
data is synthetic.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys

HEADER = re.compile(r"^common_debug_cb_eval:\s+(\S+) = \((\w+)\)\s+(\S+?)\(")
SUM = re.compile(r"^\s*sum = (\S+)\s*$")
HASH = re.compile(r"^\s*hash = (?:0x)?([0-9a-fA-F]+)\s*$")
NDHASH = re.compile(r"^nd-hash (\S+) ([0-9a-fA-F]+) (\d+)\s*$")
FNAME = re.compile(r"^(?P<arm>.+)_p(?P<prompt>\d+)_r(?P<rep>\d+)\.log$")


def parse(text: str) -> list[dict]:
    """Every matched tensor in log order: name, type, op, occurrence, sum, hash."""
    out, seen = [], collections.Counter()
    for line in text.splitlines():
        m = HEADER.match(line)
        if m:
            name = m.group(1)
            out.append({"name": name, "type": m.group(2), "op": m.group(3), "occ": seen[name], "sum": None, "hash": None})
            seen[name] += 1
            continue
        if not out:
            continue
        m = NDHASH.match(line)
        if m:
            if m.group(1) != out[-1]["name"]:
                raise ValueError(f"nd-hash for {m.group(1)} follows the header of {out[-1]['name']}")
            out[-1]["hash"] = m.group(2).lower()
            continue
        m = SUM.match(line)
        if m and out[-1]["sum"] is None:
            out[-1]["sum"] = m.group(1)
            continue
        m = HASH.match(line)
        if m and out[-1]["hash"] is None:
            out[-1]["hash"] = m.group(1).lower()
    return out


def fingerprint(t: dict) -> str | None:
    if t["hash"] is not None:
        return "h:" + t["hash"]
    if t["sum"] is not None:
        return "s:" + t["sum"]
    return None


def layer_of(name: str):
    tail = name.rsplit("-", 1)
    return int(tail[1]) if len(tail) == 2 and tail[1].isdigit() else None


def compare_runs(runs: list[list[dict]]) -> dict:
    """First diverging tensor across the runs of one prompt (keyed by name and occurrence, in the first run's order)."""
    if len(runs) < 2:
        return {"runs": len(runs), "comparable": False, "why": "fewer than 2 runs"}
    maps = [{(t["name"], t["occ"]): fingerprint(t) for t in r} for r in runs]
    keys = [(t["name"], t["occ"]) for t in runs[0]]
    if any(set(m) != set(maps[0]) for m in maps[1:]):
        return {"runs": len(runs), "comparable": False, "why": "the runs matched different tensors"}
    sum_only = any(t["hash"] is None for r in runs for t in r if fingerprint(t) is not None)
    first = None
    for k in keys:
        fps = [m[k] for m in maps]
        if None in fps:
            continue
        if len(set(fps)) > 1:
            first = {"name": k[0], "occ": k[1], "layer": layer_of(k[0]), "distinct": len(set(fps)),
                     "index": keys.index(k)}
            break
    outs = [k for k in keys if k[0] == "result_output"]
    varies = None
    if outs:
        last = outs[-1]
        varies = len({m[last] for m in maps}) > 1
    return {"runs": len(runs), "comparable": True, "sum_only": sum_only, "tensors": len(keys), "varies": varies,
            "first_diverging": first}


def analyse_dir(d: str, arm: str | None = None) -> dict:
    """Per arm and prompt: compare_runs over that prompt's logs; then a summary per arm."""
    groups = collections.defaultdict(list)
    for fn in sorted(os.listdir(d)):
        m = FNAME.match(fn)
        if not m or (arm and m.group("arm") != arm):
            continue
        groups[(m.group("arm"), int(m.group("prompt")))].append((int(m.group("rep")), fn))
    res = collections.defaultdict(dict)
    for (a, p), files in sorted(groups.items()):
        runs = [parse(open(os.path.join(d, fn), errors="replace").read()) for _, fn in sorted(files)]
        res[a][p] = compare_runs(runs)
    summary = {}
    for a, per in res.items():
        comp = [r for r in per.values() if r["comparable"]]
        firsts = [r["first_diverging"] for r in comp if r["first_diverging"]]
        summary[a] = {"prompts": len(per), "comparable": len(comp),
                      "prompts_varying": sum(1 for r in comp if r["varies"]),
                      "prompts_with_any_divergence": len(firsts),
                      "first_layer_counts": dict(sorted(collections.Counter(
                          ("out" if f["layer"] is None else f["layer"]) for f in firsts).items(), key=lambda x: str(x[0]))),
                      "first_layer_min": min((f["layer"] for f in firsts if f["layer"] is not None), default=None),
                      "sum_only": any(r.get("sum_only") for r in comp)}
    return {"summary": summary, "per_prompt": {a: {str(p): r for p, r in per.items()} for a, per in res.items()}}


def s61_reading(summary: dict, n_prompts: int = 10, pa: str = "P_a", pb: str = "P_b", ctl: str = "PS") -> dict:
    """M9-S61's reading, fixed before any run. `summary` is analyse_dir()["summary"].
    Control first: the patched tool at the safe thread count (PS) must have 0 prompts varying, else "control varies".
    Then on the patched arms at the default thread count: 0 prompts varying in both passes -> "a per-layer sync removes it";
    >= 2 in both -> "localised" (first diverging layer reported); otherwise "partial". Any arm with fewer than n_prompts
    comparable prompts -> "incomplete"."""
    for arm in (pa, pb, ctl):
        if arm not in summary or summary[arm]["comparable"] < n_prompts:
            return {"reading": "incomplete", "arm": arm}
    if summary[ctl]["prompts_varying"] > 0:
        return {"reading": "control varies", "control_prompts_varying": summary[ctl]["prompts_varying"]}
    a, b = summary[pa]["prompts_varying"], summary[pb]["prompts_varying"]
    if a == 0 and b == 0:
        r = "a per-layer sync removes it"
    elif a >= 2 and b >= 2:
        r = "localised"
    else:
        r = "partial"
    pooled = collections.Counter()
    for arm in (pa, pb):
        for k, v in summary[arm]["first_layer_counts"].items():
            pooled[k] += v
    layers = [k for k in pooled if k != "out"]
    return {"reading": r, "prompts_varying": [a, b], "first_layer_pooled": dict(pooled),
            "first_layer_min": min(layers) if layers else None,
            "first_layer_mode": max(pooled, key=lambda k: (pooled[k], -1 if k == "out" else -k)) if pooled else None,
            "share_starting_in_layer_0": (pooled.get(0, 0) / sum(pooled.values())) if pooled else None}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    a_ = sub.add_parser("analyse")
    a_.add_argument("dir")
    a_.add_argument("--arm")
    a_.add_argument("--s61", action="store_true", help="add M9-S61's reading")
    a = ap.parse_args(argv)
    res = analyse_dir(a.dir, a.arm)
    if a.s61:
        res["s61"] = s61_reading(res["summary"])
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
