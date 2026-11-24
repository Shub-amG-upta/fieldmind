from common import *
import numpy as np, json
def load(run, arm):
    A=arms(run); ref={}
    for c in ("C_a","C_b"):
        for r in rows(A[c])[2:]:
            if r.get("status")=="ok" and r.get("tokens"): ref[r["id"]]=full(r)
    tp=[json.loads(x) for x in open(f"{R}/{run}/{arm}.temps.jsonl") if x.strip()]
    ci=np.array([t["call"] for t in tp]); cpu=np.array([t["cpu_max_c"] for t in tp],float); npu=np.array([t.get("npu_max_c") or np.nan for t in tp],float)
    out=[]
    for i,r in enumerate(rows(A[arm])):
        if i<2 or r.get("status")!="ok" or not r.get("tokens") or r["id"] not in ref: continue
        out.append((np.interp(i,ci,cpu),np.interp(i,ci,npu),int(full(r)!=ref[r["id"]])))
    return out
def fit(X,y):
    th=np.zeros(X.shape[1])
    for _ in range(100):
        p=1/(1+np.exp(-np.clip(X@th,-40,40))); s=np.linalg.solve(X.T@(X*(p*(1-p))[:,None])+1e-6*np.eye(X.shape[1]),X.T@(y-p)); th+=s
        if abs(s).max()<1e-9: break
    return th
def auc(s,y):
    from scipy.stats import rankdata
    r=rankdata(s); n1=y.sum(); n0=len(y)-n1; return (r[y==1].sum()-n1*(n1+1)/2)/(n1*n0)
sets={}
for run in ("m9_s143_sm8650","m9_s146_sm8650","m9_s147_sm8750"):
    for arm in ("D_a","D_b"):
        try: sets[(run,arm)]=load(run,arm)
        except Exception as e: print(run,arm,e)
for k,v in sets.items():
    a=np.array(v); print(k, len(v), "changed %.2f"%a[:,2].mean(), "cpuT %.1f-%.1f"%(a[:,0].min(),a[:,0].max()), "AUC cpu %.3f npu %.3f"%(auc(a[:,0],a[:,2]),auc(a[:,1],a[:,2])) if 0<a[:,2].sum()<len(a) else "")
v75=np.array([p for k,v in sets.items() if "8650" in k[0] for p in v]); v79=np.array([p for k,v in sets.items() if "8750" in k[0] for p in v])
for name,col in (("cpu",0),("npu",1)):
    X=lambda a: np.column_stack([np.ones(len(a)),(a[:,col]-60)/10])
    th=fit(X(v75),v75[:,2]); p=1/(1+np.exp(-X(v79)@th))
    th9=fit(X(v79),v79[:,2])
    print(f"{name}: v75 fit a={th[0]:.2f} b={th[1]:.2f}; v79 own fit a={th9[0]:.2f} b={th9[1]:.2f}; v75 law on v79: predicted {p.sum():.0f} observed {v79[:,2].sum():.0f} of {len(v79)}, AUC {auc(p,v79[:,2]):.3f}")
