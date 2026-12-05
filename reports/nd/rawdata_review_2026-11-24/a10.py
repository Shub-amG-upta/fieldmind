# independent route for "size falls with wait": KL-free measure = mean |dlogprob| of the chosen token over the first 5 tokens that match the reference ids
from common import *
import statistics as st, json
from collections import defaultdict
d=f"{R}/m9_s172_sm8650"
ref={}
for a in ("C_a","C_b"):
    for r in rows(f"{d}/{a}.jsonl")[2:]: ref[r["id"]]=r["tokens"]
by=defaultdict(lambda: defaultdict(list))
for a in ("W0_a","W30_a","W60_a","W100_a","W100_b","W60_b","W30_b","W0_b"):
    for i,r in enumerate(rows(f"{d}/{a}.jsonl")):
        if i<2 or r.get("status")!="ok" or not r.get("tokens"): continue
        R=ref[r["id"]]; xs=[]
        for t,u in zip(r["tokens"][:5],R[:5]):
            if t["id"]!=u["id"]: break
            xs.append(abs(t["logprob"]-u["logprob"]))
        if xs and max(xs)>1e-7: by[r["id"]][a.split("_")[0]].append(st.mean(xs))
rat=[]
for p,dd in by.items():
    if len(dd["W0"])>=3 and len(dd["W60"])>=3: rat.append(st.median(dd["W60"])/st.median(dd["W0"]))
print("chosen-token route: prompts",len(rat),"W60/W0 median ratio %.3f, below 1 in %d"%(st.median(rat),sum(x<1 for x in rat)))
# sanity: C_a vs C_b differ?
ca=rows(f"{d}/C_a.jsonl")[2:]; cb=rows(f"{d}/C_b.jsonl")[2:]
print("C calls differing from reference:",sum(full(r)!=full({'status':'ok','tokens':ref[r['id']]}) for r in ca+cb),"of",len(ca+cb))
