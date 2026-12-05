from common import *
from collections import Counter, defaultdict
# 1. Reference identity across runs: C arm token-id record per prompt, per chip
refs=defaultdict(dict)
for run in RUNS:
    A=arms(run)
    for a,p in A.items():
        if a.startswith("C_"):
            rs=rows(p)
            m=rs[0].get("model") if rs else None
            for r in rs[2:]:
                k=rec(r)
                if k: refs[(chip(run),m,r["id"])].setdefault(k,set()).add(run)
multi=[(k,len(v)) for k,v in refs.items() if len(v)>1]
print("prompt refs:",len(refs),"with >1 distinct C record across runs:",len(multi))
for k,v in list(refs.items())[:0]: print(k,v)
# cross chip equality
models=set(k[1] for k in refs)
print("models:",models)
for m in models:
    same=diff=0
    for i in range(40):
        a=refs.get(("v75",m,i)); b=refs.get(("v79",m,i))
        if a and b:
            if set(a)&set(b): same+=1
            else: diff+=1
    print(m,"cross-chip C equal:",same,"differ:",diff)
