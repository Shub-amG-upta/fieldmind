from common import *
from collections import Counter, defaultdict
LL='Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf'
ref={}
for run in RUNS:
    for a,p in arms(run).items():
        if a.startswith("C_"):
            for r in rows(p)[2:]:
                k=rec(r)
                if k and r.get("model")==LL: ref[(chip(run),r["id"])]=k
# changed records in default arms
DARMS=("D_a","D_b","W0_a","W0_b")
alt=defaultdict(Counter)   # (chip,id) -> Counter of changed records
altrun=defaultdict(lambda: defaultdict(set))
n_changed=Counter(); n_calls=Counter()
for run in RUNS:
    for a,p in arms(run).items():
        if a not in DARMS: continue
        for r in rows(p)[2:]:
            if r.get("model")!=LL: continue
            k=rec(r); c=chip(run)
            if not k or (c,r["id"]) not in ref: continue
            n_calls[c]+=1
            if k!=ref[(c,r["id"])]:
                n_changed[c]+=1; alt[(c,r["id"])][k]+=1; altrun[(c,r["id"])][k].add(run)
for c in ("v75","v79"):
    print(f"\n{c}: calls {n_calls[c]} changed {n_changed[c]}")
    tot_d=0; tot_top=0; singles=0; tot=0
    for i in range(20):
        C=alt.get((c,i))
        if not C: continue
        n=sum(C.values()); d=len(C); top=C.most_common(1)[0][1]
        s=sum(1 for v in C.values() if v==1)
        nruns=len(altrun[(c,i)][C.most_common(1)[0][0]])
        tot+=n; tot_d+=d; tot_top+=top; singles+=s
        print(f" p{i:2d} changed {n:4d} distinct {d:4d} top-share {top/n:.2f} (top alt seen in {nruns} runs) singletons {s}")
    print(f" total changed {tot} distinct {tot_d} top-share {tot_top/tot:.2f} singletons {singles}")
# cross-chip: do the same changed records appear on both chips?
both=0; tot75=0
for i in range(20):
    a=set(alt.get(("v75",i),{})); b=set(alt.get(("v79",i),{}))
    both+=len(a&b); tot75+=len(a)
print("changed records seen on both chips:",both,"of",tot75,"v75 distinct")
# is the v79 fix answer among v75 changed answers (for the 3 prompts that differ cross-chip)?
for i in range(20):
    if ref.get(("v75",i))!=ref.get(("v79",i)):
        print("p",i,"v79 fix in v75 changed:",alt[("v75",i)].get(ref[("v79",i)],0),"| v75 fix in v79 changed:",alt[("v79",i)].get(ref[("v75",i)],0))
