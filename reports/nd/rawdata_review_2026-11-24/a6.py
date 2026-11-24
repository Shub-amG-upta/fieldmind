import os, sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../.."))
from common import *
from bench import nd_s172 as S
from pathlib import Path
from datetime import datetime
import numpy as np, json, statistics as st
from collections import defaultdict
d=Path(R)/"m9_s172_sm8650"
log=(d/"m9.log").read_text(errors="replace")
t_run={Path(f).name: datetime.strptime(t,"%Y-%m-%d %H:%M:%S").timestamp() for t,f in S._RUN.findall(log)}
samples=[(float(a),float(b)) for a,b in (l.split()[:2] for l in (d/"temps.tsv").read_text().splitlines()) if b!="None"]
ref={}
for a in ("C_a","C_b"):
    for r in rows(d/f"{a}.jsonl")[2:]: ref[r["id"]]=full(r)
data=[]
for a in S.W_ARMS_A+S.W_ARMS_B:
    rs=rows(d/f"{a}.jsonl"); temps=S.temp_at(S.call_times(rs,t_run[a]),samples)
    for i,(r,T) in enumerate(zip(rs,temps)):
        if i<2 or r.get("status")!="ok" or not r.get("tokens") or T is None: continue
        data.append(dict(arm=a,i=i,T=T,ch=int(full(r)!=ref[r["id"]]),g=(r["id"],json.dumps([t["id"] for t in r["tokens"]])),lat=np.log(r["latency_ms"]),w=S.WAIT[S.cls_of(a)]))
# fixed effect per (group, arm) via demeaning; regress on T and ch and call index
key=lambda x:(x["g"],x["arm"])
G=defaultdict(list)
for x in data: G[key(x)].append(x)
X=[];y=[]
for k,v in G.items():
    if len(v)<3 or len(set(x["ch"] for x in v))<2: continue
    m=[np.mean([x[f] for x in v]) for f in ("T","ch","i","lat")]
    for x in v:
        X.append([x["T"]-m[0],x["ch"]-m[1],x["i"]-m[2]]); y.append(x["lat"]-m[3])
X=np.array(X);y=np.array(y)
b,res,*_=np.linalg.lstsq(X,y,rcond=None)
n=len(y); s2=np.sum((y-X@b)**2)/(n-3); se=np.sqrt(np.diag(s2*np.linalg.inv(X.T@X)))
print(f"n={n} calls in mixed groups. log-latency: T {b[0]*100:.3f}%/°C (se {se[0]*100:.3f}), changed {b[1]*100:.2f}% (se {se[1]*100:.2f}), call index {b[2]*100:.4f}%/call (se {se[2]*100:.4f})")
r=y-X[:,[0,2]]@b[[0,2]]
ch=X[:,1]>0
a=r[ch]; bb=r[~ch]
auc=np.mean([(x>z)+0.5*(x==z) for x in a[:400] for z in bb[:400]])
print(f"residual sd {np.std(r)*100:.2f}%; AUC of latency residual for changed vs exact (within group) {auc:.3f}")
