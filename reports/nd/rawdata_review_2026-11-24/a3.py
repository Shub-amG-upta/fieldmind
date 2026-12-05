from common import *
from collections import Counter, defaultdict
import statistics as st
LL='Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf'
def first_vec(r):
    t=r["tokens"][0]; return tuple(sorted((k,round(v,5)) for k,v in t["top"].items()))
def first_lp(r): return r["tokens"][0]["logprob"]
reffull={}; refvec={}; reflp={}
for run in RUNS:
    for a,p in arms(run).items():
        if a.startswith("C_"):
            for r in rows(p)[2:]:
                if r.get("model")==LL and r.get("status")=="ok" and r.get("tokens"):
                    reffull[(chip(run),r["id"])]=full(r); refvec[(chip(run),r["id"])]=first_vec(r); reflp[(chip(run),r["id"])]=r["tokens"][0]["top"]
DARMS=("D_a","D_b","W0_a","W0_b")
for c in ("v75","v79"):
    dist=defaultdict(Counter); devs=[]; ncalls=0; nfull=0; nvec=0
    for run in RUNS:
        if chip(run)!=c: continue
        for a,p in arms(run).items():
            if a not in DARMS: continue
            for r in rows(p)[2:]:
                if r.get("model")!=LL or r.get("status")!="ok" or not r.get("tokens"): continue
                key=(c,r["id"])
                if key not in reffull: continue
                ncalls+=1
                if full(r)!=reffull[key]: nfull+=1
                v=first_vec(r)
                if v!=refvec[key]:
                    nvec+=1; dist[r["id"]][v]+=1
                    R=reflp[key]; T=r["tokens"][0]["top"]
                    common=set(R)&set(T)
                    devs.append(max((abs(R[k]-T[k]) for k in common), default=99))
    print(f"\n{c}: calls {ncalls}; full record differs {nfull} ({nfull/ncalls:.2f}); first-token top-20 differs {nvec} ({nvec/ncalls:.2f})")
    tot=sum(sum(v.values()) for v in dist.values()); dd=sum(len(v) for v in dist.values())
    print(f" distinct first-token vectors among differing: {dd} of {tot}; per prompt:", {i:(sum(v.values()),len(v),v.most_common(1)[0][1]) for i,v in sorted(dist.items())})
    q=sorted(devs); n=len(q)
    print(f" max |dlogprob| at first token: p10 {q[n//10]:.4f} median {q[n//2]:.4f} p90 {q[9*n//10]:.4f} max {q[-1]:.4f}")
