import os, sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../.."))
from common import *
from bench import nd_s172 as S
from pathlib import Path
from datetime import datetime
import numpy as np, json
d=Path(R)/"m9_s172_sm8650"
log=(d/"m9.log").read_text(errors="replace")
t_run={Path(f).name: datetime.strptime(t,"%Y-%m-%d %H:%M:%S").timestamp() for t,f in S._RUN.findall(log)}
samples=[(float(a),float(b)) for a,b in (l.split()[:2] for l in (d/"temps.tsv").read_text().splitlines()) if b!="None"]
rs={a:rows(d/f"{a}.jsonl") for a in S.ARMS}
ref=S.reference([rs["C_a"],rs["C_b"]])
P={}
for a in S.W_ARMS_A+S.W_ARMS_B:
    temps=S.temp_at(S.call_times(rs[a],t_run[a]),samples)
    P[a]=[(T,w,c,r["id"]) for (T,w,c),r in zip(S.points(rs[a],temps,ref,S.WAIT[S.cls_of(a)]),[r for i,(r,T) in enumerate(zip(rs[a],temps)) if not(i<S.SKIP or S.record(r) is None or T is None or r["id"] not in ref)])]
tr=[p for a in S.W_ARMS_A for p in P[a]]; te=[p for a in S.W_ARMS_B for p in P[a]]
def logit_fit(X,y):
    th=np.zeros(X.shape[1])
    for _ in range(100):
        p=1/(1+np.exp(-np.clip(X@th,-40,40))); g=X.T@(y-p); H=X.T@(X*(p*(1-p))[:,None])+1e-6*np.eye(X.shape[1]); s=np.linalg.solve(H,g); th+=s
        if abs(s).max()<1e-9: break
    return th
def feats(pts,kind):
    T=np.array([p[0] for p in pts]); w=np.array([p[1] for p in pts]); one=np.ones(len(pts))
    pid=np.array([p[3] for p in pts]); PD=np.stack([(pid==k).astype(float) for k in range(1,20)],1)
    F={"base":[one],"wait":[one,-w/100],"temp":[one,(T-60)/10],"law":[one,(T-60)/10,-w/100]}
    if kind=="law+prompt": return np.column_stack([one,(T-60)/10,-w/100,PD])
    if kind=="waitcls": return np.column_stack([one]+[(w==k).astype(float) for k in (30,60,100)])
    return np.column_stack(F[kind])
ytr=np.array([p[2] for p in tr],float); yte=np.array([p[2] for p in te],float)
def auc(s,y):
    o=np.argsort(s); r=np.empty(len(s)); r[o]=np.arange(1,len(s)+1)
    n1=y.sum(); n0=len(y)-n1; return (r[y==1].sum()-n1*(n1+1)/2)/(n1*n0)
print(f"train {len(tr)} calls (pass a), test {len(te)} calls (pass b); test base rate {yte.mean():.3f}")
for k in ("base","wait","waitcls","temp","law","law+prompt"):
    th=logit_fit(feats(tr,k),ytr); p=1/(1+np.exp(-feats(te,k)@th))
    brier=np.mean((p-yte)**2); ll=-np.mean(yte*np.log(p)+(1-yte)*np.log(1-p))
    print(f"{k:11s} Brier {brier:.4f}  logloss {ll:.4f}  AUC {auc(p,yte):.3f}" + (f"  b_T {th[1]:.3f} c {th[2]:.3f}" if k=="law" else ""))
# within W arms: does T help beyond wait class? AUC of T within each test arm
for a in S.W_ARMS_B:
    T=np.array([p[0] for p in P[a]]); y=np.array([p[2] for p in P[a]],float)
    if 0<y.sum()<len(y): print(f" {a}: within-arm AUC of T alone {auc(T,y):.3f}  (T range {T.min():.1f}-{T.max():.1f}, changed {int(y.sum())}/{len(y)})")
