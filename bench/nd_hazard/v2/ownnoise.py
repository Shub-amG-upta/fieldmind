"""Post hoc: fit the noise on M9-S116's own clean rows; compare with the frozen (sweep) noise at the same lengths, and
predict M9-S116's clean-pair rate with each (same reference gaps)."""
import json, math, sys, collections, itertools
import numpy as np
sys.path.insert(0, "bench/nd_hazard")  # run from a full nd-paper checkout root
import zit, zit2
from s116 import bad, SKIP, reference
from common import gap
P = json.load(open("reports/data/nd_s116_params.json"))["settings"]
def rec(r): return [t["id"] for t in r["tokens"]]
def pi_s(par, n, g):
    a0, a1 = par["pi"]; a, b, c, nu = par["t"][:4] if len(par["t"]) >= 4 else (*par["t"], None)
    return a0, a1, a, b, c
for chip, arms in (("sm8650", (("D", "v75_t4"), ("T3", "v75_t3"))), ("sm8750", (("D", "v79_t6"), ("T5", "v79_t5")))):
    for arm, st in arms:
        test = [json.loads(x) for f in ("LA", "LB") for x in open(f"results/nd/m9_s116_{chip}/{arm}_{f}.jsonl")]
        clean = [r for r in test if not bad(r)]
        N, flips, miss = zit2.tables2(clean)
        own = zit.fit_noise(N)
        froz = {"pi": P[st]["pi"], "t": P[st]["t"]}
        ref = [json.loads(x) for x in open(f"results/nd/m9_s116_{chip}/{arm}_R.jsonl")]
        by = collections.defaultdict(list)
        for r in ref: by[r["id"]].append(r)
        pf, po = [], []
        for pid, calls in by.items():
            c = reference(calls)
            if c is None: continue
            g = np.array([x if (x := gap(t)) is not None else 1.0 for t in c["tokens"]], float)
            n = np.full(len(g), float(c["length"]))
            pf.append(1 - np.prod(1 - zit.q_flip(froz, n, g))); po.append(1 - np.prod(1 - zit.q_flip(own, n, g)))
        # observed clean-pair rate
        by_s = collections.defaultdict(list)
        for r in test: by_s[r["session"]].append(r)
        d = []
        for s, rs in by_s.items():
            bb = collections.defaultdict(list)
            for r in rs[SKIP:]:
                if r["status"] == "ok" and r.get("tokens") and not bad(r): bb[r["id"]].append(r)
            for v in bb.values():
                d += [int(rec(a) != rec(b)) for a, b in itertools.combinations(v, 2)]
        qn = lambda par, n: [float(zit.q_flip(par, np.array([float(n)]), np.array([gg]))[0]) for gg in (0.01, 0.1, 1.0)]
        print(f"{chip} {arm}: clean obs {np.mean(d):.3f} | pred frozen {np.mean(pf):.3f} | pred own-noise {np.mean(po):.3f} (in-sample)")
        print(f"    q at n=1400, gap .01/.1/1: frozen {['%.3g' % x for x in qn(froz,1400)]}  own {['%.3g' % x for x in qn(own,1400)]}")
        print(f"    frozen pi {np.round(froz['pi'],3).tolist()} t {np.round(froz['t'],3).tolist()} | own pi {np.round(own['pi'],3).tolist()} t {np.round(own['t'],3).tolist()}")
