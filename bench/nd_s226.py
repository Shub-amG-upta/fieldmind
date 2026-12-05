"""M9-S226: how often does the WEIGHT FORMAT change the final answer, next to how often the NPU race does?

One board (SM8650), one build (pinned 99b95488c), temperature 0, 80 prompts (reports/data/nd_s226_requests.json);
only the weight format changes within a model. Per (model, format) two arms, each 80 prompts x 2 reps:
  N1  GGML_HEXAGON_NHVX=1 (the race removed): the format's own answer
  D   the default (race on)
Folder layout: <run dir>/<model>__<format>/{N1,D}.jsonl  (bench.nd_probs rows: id, rep, status, reply).

Levels of "final output" (all three reported):
  text      the reply string
  json      the parsed JSON reply, canonical (unparsable replies compare as text)
  top       the first ranked hypothesis id, r[0][0] (the agent's top diagnosis); None if absent
Measures:
  fix_repeats[level]   share of prompts whose N1 answers are all equal (validity: >= 0.95 at text level)
  race[level]          share of prompts whose D answers are not all equal to each other or to N1's answer
  quant[a|b][level]    share of prompts whose N1 answer differs between formats a and b (same model)
Registered comparison, per model, at each level: R = race share of the Q4_0 format, Q = quant share Q4_0 vs F16
(Q4_0 vs Q8_0 when F16 is missing), each with a 95 % Wilson interval over prompts:
  "the race changes more answers"           R's interval lies wholly above Q's
  "quantization changes more answers"       Q's wholly above R's
  "comparable"                              otherwise
    python -m bench.nd_s226 read <run dir>
"""
from __future__ import annotations

import collections
import json
import math
import sys
from pathlib import Path

LEVELS = ("text", "json", "top")
FIX_MIN = 0.95          # DESIGN: the fix must repeat on >= 95 % of prompts at text level, else the format's answer is not one answer
ANSWERED = 0.95         # DESIGN: share of calls answered per arm
Z = 1.96


def answer(reply: str | None, level: str):
    if reply is None:
        return None
    if level == "text":
        return reply
    try:
        j = json.loads(reply)
    except (ValueError, TypeError):
        return ("unparsed", reply)
    if level == "json":
        return json.dumps(j, sort_keys=True)
    try:
        return j["r"][0][0]
    except (KeyError, IndexError, TypeError):
        return None


def load(p: Path) -> list[dict]:
    return [json.loads(x) for x in open(p) if x.strip()] if p.exists() else []


def by_prompt(rows, level):
    out = collections.defaultdict(list)
    for r in rows:
        if r.get("status") == "ok":
            out[str(r["id"])].append(answer(r.get("reply"), level))
    return out


def modal(vals):
    return collections.Counter(vals).most_common(1)[0][0] if vals else None


def wilson(k: int, n: int):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return (round(max(0.0, c - h), 4), round(min(1.0, c + h), 4))


def combo(d: Path) -> dict:
    n1, dd = load(d / "N1.jsonl"), load(d / "D.jsonl")
    out = {"rows": {"N1": len(n1), "D": len(dd)},
           "answered": {k: (sum(r.get("status") == "ok" for r in v) / len(v) if v else 0.0) for k, v in (("N1", n1), ("D", dd))},
           "fix_repeats": {}, "race": {}, "answers": {}}
    for lv in LEVELS:
        a, b = by_prompt(n1, lv), by_prompt(dd, lv)
        ps = sorted(set(a) & set(b), key=lambda x: int(x) if x.isdigit() else x)
        out["fix_repeats"][lv] = round(sum(len(set(a[p])) == 1 for p in ps) / len(ps), 4) if ps else 0.0
        k = sum(any(v != modal(a[p]) for v in b[p]) or len(set(b[p])) > 1 for p in ps)
        out["race"][lv] = {"k": k, "n": len(ps), "share": round(k / len(ps), 4) if ps else 0.0, "ci": wilson(k, len(ps))}
        out["answers"][lv] = {p: modal(a[p]) for p in ps}
    return out


def quant(ca: dict, cb: dict, lv: str) -> dict:
    a, b = ca["answers"][lv], cb["answers"][lv]
    ps = sorted(set(a) & set(b))
    k = sum(a[p] != b[p] for p in ps)
    return {"k": k, "n": len(ps), "share": round(k / len(ps), 4) if ps else 0.0, "ci": wilson(k, len(ps))}


def compare(r: dict, q: dict) -> str:
    if r["ci"][0] > q["ci"][1]:
        return "the race changes more answers"
    if q["ci"][0] > r["ci"][1]:
        return "quantization changes more answers"
    return "comparable"


def read(run: Path) -> dict:
    combos = {}
    for d in sorted(p for p in run.iterdir() if p.is_dir() and "__" in p.name):
        combos[d.name] = combo(d)
    models = collections.defaultdict(dict)
    for k, v in combos.items():
        m, f = k.split("__", 1)
        models[m][f] = v
    res = {"combos": {}, "models": {}}
    for k, v in combos.items():
        valid = all(x >= ANSWERED for x in v["answered"].values()) and v["fix_repeats"]["text"] >= FIX_MIN
        res["combos"][k] = {kk: vv for kk, vv in v.items() if kk != "answers"} | {"valid": valid}
    for m, fm in models.items():
        ok = {f: c for f, c in fm.items() if res["combos"][f"{m}__{f}"]["valid"]}
        pairs = {}
        fs = sorted(ok)
        for i in range(len(fs)):
            for j in range(i + 1, len(fs)):
                pairs[f"{fs[i]}|{fs[j]}"] = {lv: quant(ok[fs[i]], ok[fs[j]], lv) for lv in LEVELS}
        ref = "F16" if "F16" in ok else ("Q8_0" if "Q8_0" in ok else None)
        reading = None
        if "Q4_0" in ok and ref:
            reading = {lv: compare(ok["Q4_0"]["race"][lv], quant(ok["Q4_0"], ok[ref], lv)) for lv in LEVELS}
            reading["against"] = ref
        res["models"][m] = {"formats": sorted(fm), "valid_formats": fs, "quant": pairs,
                            "reading": reading or "no reading (Q4_0 or both F16 and Q8_0 missing or invalid)"}
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "read":
        print(json.dumps(read(Path(a[1])), indent=1))
    else:
        print(__doc__)
