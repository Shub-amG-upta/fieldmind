import json, collections, sys, os
sys.path.insert(0, "bench/nd_hazard")  # run from a full nd-paper checkout root
from s116 import bad
def rec(r): return tuple(t["id"] for t in r["tokens"])
for chip, arms in (("sm8650", ("D", "T3")), ("sm8750", ("D", "T5"))):
    for arm in arms:
        for sess in ("LA", "LB"):
            rows = [json.loads(x) for x in open(f"results/nd/m9_s116_{chip}/{arm}_{sess}.jsonl")]
            ok = [r for r in rows[2:] if r["status"] == "ok" and r.get("tokens")]
            by = collections.defaultdict(list)
            for r in ok: by[r["id"]].append(r)
            modal = {k: collections.Counter(rec(r) for r in v if not bad(r)).most_common(1)[0][0] if any(not bad(r) for r in v) else None for k, v in by.items()}
            per = collections.defaultdict(lambda: [0, 0, 0])
            for r in ok:
                p = per[r["rep"]]; p[0] += 1; p[1] += int(rec(r) != modal[r["id"]] and not bad(r)); p[2] += int(bad(r))
            print(chip, arm, sess, " ".join(f"rep{k}: odd {v[1]}/{v[0]} garb {v[2]}" for k, v in sorted(per.items())))
