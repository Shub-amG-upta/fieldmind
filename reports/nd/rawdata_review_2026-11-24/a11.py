exec(open("a2.py").read().split("for c in (\"v75\"")[0])
import glob
for f in glob.glob(f"{R}/m9_reference_sm8750/*.jsonl"):
    rs=rows(f); 
    if not rs: continue
    lane=rs[0].get("lane"); m=rs[0].get("model")
    if m!=LL: print(f, m); continue
    cpu={}
    for r in rs[2:]:
        k=rec(r)
        if k: cpu.setdefault(r["id"],set()).add(k)
    eq75=sum(ref.get(("v75",i)) in v for i,v in cpu.items()); eq79=sum(ref.get(("v79",i)) in v for i,v in cpu.items())
    inalt=sum(any(k in alt.get((c,i),{}) for c in ("v75","v79")) for i,v in cpu.items() for k in v)
    print(os.path.basename(f), lane, "prompts",len(cpu),"= v75 fix",eq75,"= v79 fix",eq79,"cpu answers among race alternatives",inalt)
