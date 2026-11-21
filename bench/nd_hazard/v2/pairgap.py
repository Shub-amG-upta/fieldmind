import json, sys, collections
import numpy as np
sys.path.insert(0, "bench/nd_hazard")  # run from a full nd-paper checkout root
import zit, zit2
from s116 import bad
P = json.load(open("reports/data/nd_s116_params.json"))["settings"]
for chip, arms in (("sm8650", (("D", "v75_t4"), ("T3", "v75_t3"))), ("sm8750", (("D", "v79_t6"), ("T5", "v79_t5")))):
    for arm, st in arms:
        test = [json.loads(x) for f in ("LA", "LB") for x in open(f"results/nd/m9_s116_{chip}/{arm}_{f}.jsonl")]
        clean = [r for r in test if not bad(r)]
        N, F, miss = zit2.tables2(clean)
        own = zit.fit_noise(N); froz = {"pi": P[st]["pi"], "t": P[st]["t"]}
        e_own = zit.evaluate(own, F); e_fr = zit.evaluate(froz, F)
        print(f"{chip} {arm}: pairs' own gaps -> frozen noise pred {e_fr['pair_pred']} | own noise pred {e_own['pair_pred']} | obs {e_own['pair_obs']} | token logloss frozen {e_fr['token_logloss']} own {e_own['token_logloss']}")
