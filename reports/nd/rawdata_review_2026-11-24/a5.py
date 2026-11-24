from common import *
from collections import defaultdict
import statistics as st, json
LL='Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf'
def ids(r): return json.dumps([t["id"] for t in r["tokens"]])
res=[]
for run in RUNS:
    A=arms(run); ref={}
    for a in A:
        if a.startswith("C_"):
            for r in rows(A[a])[2:]:
                if r.get("status")=="ok" and r.get("tokens"): ref[r["id"]]=full(r)
    if not ref: continue
    for a,p in A.items():
        if a.startswith("C_"): continue
        g=defaultdict(lambda: ([],[]))
        for r in rows(p)[2:]:
            if r.get("status")!="ok" or not r.get("tokens") or r["id"] not in ref: continue
            g[(r["id"],ids(r))][full(r)!=ref[r["id"]]].append(r["latency_ms"])
        for k,(ex,ch) in g.items():
            if len(ex)>=2 and len(ch)>=2:
                res.append((run,a,st.median(ch)/st.median(ex)))
print("groups (prompt, same tokens) with >=2 exact and >=2 changed calls:",len(res))
if res:
    r=[x for *_,x in res]; print("median latency ratio changed/exact %.4f; >1 in %d of %d"%(st.median(r),sum(x>1 for x in r),len(r)))
    for run in sorted(set(x[0] for x in res)):
        rr=[x for a,b,x in res if a==run]; print(" ",run,len(rr),"%.4f"%st.median(rr))
