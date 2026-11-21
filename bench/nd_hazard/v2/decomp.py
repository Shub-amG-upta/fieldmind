import json, collections, itertools, math, sys
import numpy as np
sys.path.insert(0, "bench/nd_hazard")  # run from a full nd-paper checkout root
import zit
from s116 import bad, SKIP
P = json.load(open("reports/data/nd_s116_params.json"))["settings"]
def rec(r): return [t["id"] for t in r["tokens"]]
for chip, arms in (("sm8650", (("D", "v75_t4"), ("T3", "v75_t3"))), ("sm8750", (("D", "v79_t6"), ("T5", "v79_t5")))):
    for arm, st in arms:
        pred = json.load(open(f"results/nd/m9_s116_{chip}/{arm}_pred.json"))["per_prompt"]
        prm = P[st]; par = {"pi": prm["pi"], "t": prm["t"]}
        rows = [json.loads(x) for f in ("LA", "LB") for x in open(f"results/nd/m9_s116_{chip}/{arm}_{f}.jsonl")]
        by_s = collections.defaultdict(list)
        for r in rows: by_s[r["session"]].append(r)
        n_all = d_all = n_g = d_g = n_c = d_c = 0; runs = garb = 0
        pc = []
        for s, rs in by_s.items():
            by = collections.defaultdict(list)
            for r in rs[SKIP:]:
                if r["status"] == "ok" and r.get("tokens"): by[r["id"]].append(r)
            for pid, calls in by.items():
                runs += len(calls); garb += sum(bad(c) for c in calls)
                for a, b in itertools.combinations(calls, 2):
                    d = int(rec(a) != rec(b)); n_all += 1; d_all += d
                    if bad(a) or bad(b): n_g += 1; d_g += d
                    else: n_c += 1; d_c += d
        # predicted clean part (noise only) per prompt, averaged over prompts in pred
        clean_pred = []
        gam_pred = []
        for pid, v in pred.items():
            p = v["p"]; n = v["length"]
            g = prm.get("garbage"); gam = 0.0 if g is None else 1/(1+math.exp(-(g[0]+g[1]*math.log(n))))
            keep = (1 - p) / (1 - gam) ** 2
            clean_pred.append(1 - keep); gam_pred.append(gam)
        print(f"{chip} {arm}: pairs {n_all} obs {d_all/n_all:.3f} | garbage runs {garb}/{runs} = {garb/runs:.3f} (law γ mean {np.mean(gam_pred):.3f}) | "
              f"clean pairs {n_c}: obs {d_c/n_c:.3f} vs law noise part {np.mean(clean_pred):.3f} | pairs with garbage {n_g}: {d_g}/{n_g} differ")
