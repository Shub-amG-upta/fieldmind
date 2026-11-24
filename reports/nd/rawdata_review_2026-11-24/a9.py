exec(open("a7.py").read().split("tr=[p for a")[0])
import numpy as np
X=lambda pts: np.column_stack([np.ones(len(pts)),[(p[0]-60)/10 for p in pts],[-p[1]/100 for p in pts]])
allp=[p for a in S.W_ARMS_A+S.W_ARMS_B for p in P[a]]
y=np.array([p[2] for p in allp],float)
th=np.zeros(3)
for _ in range(100):
    pp=1/(1+np.exp(-X(allp)@th)); th+=np.linalg.solve(X(allp).T@(X(allp)*(pp*(1-pp))[:,None])+1e-6*np.eye(3),X(allp).T@(y-pp))
# add previous-call residual as a feature, per arm
for a in ("W30_a","W60_a","W100_a","W30_b","W60_b","W100_b"):
    pts=P[a]; p=1/(1+np.exp(-X(pts)@th)); yy=np.array([q[2] for q in pts],float)
    prev=yy[:-1]; cur=yy[1:]; pc=p[1:]
    m1=cur[prev==1].mean() if (prev==1).any() else np.nan; e1=pc[prev==1].mean() if (prev==1).any() else np.nan
    m0=cur[prev==0].mean(); e0=pc[prev==0].mean()
    print(f"{a}: after a changed call: observed {m1:.2f} vs law {e1:.2f} | after a race-free call: observed {m0:.2f} vs law {e0:.2f}")
