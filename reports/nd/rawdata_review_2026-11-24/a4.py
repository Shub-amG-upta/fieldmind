import os, sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../.."))
from common import *
from bench import nd_s172 as S
from pathlib import Path
from datetime import datetime
import statistics as st
d=Path(R)/"m9_s172_sm8650"
log=(d/"m9.log").read_text(errors="replace")
t_run={Path(f).name: datetime.strptime(t,"%Y-%m-%d %H:%M:%S").timestamp() for t,f in S._RUN.findall(log)}
samples=[(float(a),float(b)) for a,b in (l.split()[:2] for l in (d/"temps.tsv").read_text().splitlines()) if b!="None"]
ref={}
for a in ("C_a","C_b"):
    for r in rows(d/f"{a}.jsonl")[2:]: ref[r["id"]]=r["tokens"][0]["top"]
def dev(r):
    R=ref[r["id"]]; T=r["tokens"][0]["top"]; com=set(R)&set(T)
    return max(abs(R[k]-T[k]) for k in com) if com else None
import collections
for a in S.W_ARMS_A+S.W_ARMS_B:
    rs=rows(d/f"{a}.jsonl"); temps=S.temp_at(S.call_times(rs,t_run[a]),samples)
    pts=[(T,dev(r)) for i,(r,T) in enumerate(zip(rs,temps)) if i>=2 and r.get("status")=="ok" and r.get("tokens") and T is not None]
    ch=[(T,x) for T,x in pts if x and x>1e-6]
    if len(ch)<5: print(a,"changed",len(ch),"of",len(pts)); continue
    # size vs T among changed calls: split at median T
    Ts=sorted(T for T,_ in ch); mT=Ts[len(Ts)//2]
    lo=[x for T,x in ch if T<mT]; hi=[x for T,x in ch if T>=mT]
    print(f"{a}: changed {len(ch)}/{len(pts)}  size median {st.median(x for _,x in ch):.4f}  T<{mT:.1f}: {st.median(lo):.4f} (n{len(lo)})  T>=: {st.median(hi):.4f} (n{len(hi)})")
print("\nper-prompt (controls prompt mix): median size by arm class, prompts with >=3 changed in every class")
from collections import defaultdict
by=defaultdict(lambda: defaultdict(list))
for a in S.W_ARMS_A+S.W_ARMS_B:
    for i,r in enumerate(rows(d/f"{a}.jsonl")):
        if i<2 or r.get("status")!="ok" or not r.get("tokens"): continue
        x=dev(r)
        if x and x>1e-6: by[r["id"]][S.cls_of(a)].append(x)
rat60=[];rat30=[];rat100=[]
for p,dd in sorted(by.items()):
    if all(len(dd[c])>=3 for c in ("W0","W30","W60")):
        m={c:st.median(dd[c]) for c in dd if len(dd[c])>=3}
        rat30.append(m["W30"]/m["W0"]); rat60.append(m["W60"]/m["W0"])
        if "W100" in m: rat100.append(m["W100"]/m["W0"])
print("prompts:",len(rat60)," W30/W0 median ratio %.3f (below 1 in %d)"%(st.median(rat30),sum(x<1 for x in rat30)),
      " W60/W0 %.3f (below 1 in %d)"%(st.median(rat60),sum(x<1 for x in rat60)), " W100/W0 %s n%d"%(round(st.median(rat100),3) if rat100 else None,len(rat100)))
