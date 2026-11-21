import os
import sys, math, collections, itertools, json
import numpy as np
from scipy import stats
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
LOCAL=os.environ.get('ND_LOCAL','.')+'/results/nd/'
def noise_samples(rows, skip=2, maxpairs=400):
    rows=[r for r in rows[skip:] if r.get('status')=='ok' and r.get('tokens')]
    by=collections.defaultdict(list)
    for r in rows: by[(r['session'],r['id'],r.get('length'))].append(r)
    out=collections.defaultdict(list)  # n -> list of (dgap, gap_a, p_top1)
    for (s,pid,ln),calls in by.items():
        for a,b in itertools.islice(itertools.combinations(calls,2),maxpairs):
            for x,y in zip(a['tokens'],b['tokens']):
                if x['id']!=y['id']: break
                ga,gb=gap(x),gap(y)
                if ga is None or gb is None: continue
                out[ln].append((ga-gb, ga, math.exp(x['logprob']) if isinstance(x.get('logprob'),(int,float)) else np.nan))
    return out
D={}
for name,(folder,files,chip,thr) in SETS.items():
    agg=collections.defaultdict(list)
    for f in files:
        for ln,v in noise_samples(load(folder,f)).items(): agg[ln]+=v
    D[name]=agg
for name,path in [('ST1_v79_t6',AUD+'st1_sm8750/D.jsonl'),('ST1_v75_t4',LOCAL+'st1_sm8650/D.jsonl')]:
    D[name]=noise_samples([json.loads(l) for l in open(path)], maxpairs=60)
print("set | n | samples | frac exactly 0 | sd(dgap) | kurtosis(excess) | best fit (AIC) normal / laplace / t(nu)")
summary={}
for name,agg in D.items():
    for ln in sorted(agg):
        arr=np.array([d for d,_,_ in agg[ln]])
        if len(arr)<200: continue
        z=np.mean(arr==0); nz=arr[arr!=0]
        if len(nz)<100:
            print(f"{name} | {ln} | {len(arr)} | {z:.3f} | – | – | (almost all identical)"); continue
        k=stats.kurtosis(nz)
        aic={}
        mu,sd=stats.norm.fit(nz); aic['normal']=2*2-2*np.sum(stats.norm.logpdf(nz,mu,sd))
        loc,sc=stats.laplace.fit(nz); aic['laplace']=2*2-2*np.sum(stats.laplace.logpdf(nz,loc,sc))
        df,l2,s2=stats.t.fit(nz); aic[f't(nu={df:.1f})']=2*3-2*np.sum(stats.t.logpdf(nz,df,l2,s2))
        best=min(aic,key=aic.get)
        summary.setdefault(name,{})[ln]=(float(np.std(arr)),float(z),float(k),best)
        print(f"{name} | {ln} | {len(arr)} | {z:.3f} | {np.std(arr):.4f} | {k:.1f} | {best}")
json.dump({k:{str(a):b for a,b in v.items()} for k,v in summary.items()},open(os.path.join(os.environ.get('ND_OUT','/tmp'),'noise_summary.json'),'w'))
# noise vs token probability (Fu et al.: largest for p in 0.1-0.9) -- pooled v79_t6
allv=[(d,p) for ln in D['v79_t6'] for d,_,p in D['v79_t6'][ln] if not np.isnan(p)]
d=np.array([x for x,_ in allv]); p=np.array([y for _,y in allv])
for lo,hi in [(0,0.1),(0.1,0.5),(0.5,0.9),(0.9,0.99),(0.99,1.01)]:
    m=(p>=lo)&(p<hi); print(f"v79_t6 top-1 prob in [{lo},{hi}): n={m.sum()} sd(dgap)={np.std(d[m]) if m.sum()>20 else float('nan'):.4f}")
