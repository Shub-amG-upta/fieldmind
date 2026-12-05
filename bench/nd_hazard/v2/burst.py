import json, sys, glob, os
sys.path.insert(0, "bench/nd_hazard")  # run from a full nd-paper checkout root
from s116 import bad
R = "results/nd/"
sets = {"S116 v79 6thr": [R + "m9_s116_sm8750/D_LA.jsonl", R + "m9_s116_sm8750/D_LB.jsonl"],
        "S116 v79 5thr": [R + "m9_s116_sm8750/T5_LA.jsonl", R + "m9_s116_sm8750/T5_LB.jsonl"],
        "sweep v79 6thr (M9-46)": [R + f"m9_lengthdistinct_sm8750/{f}.jsonl" for f in ("LA", "LB", "LC")],
        "ST-1 v79 default": [R + "st1_sm8750/D.jsonl"]}
for name, files in sets.items():
    gg = gc = cg = cc = 0; tot = gar = 0
    for f in files:
        if not os.path.exists(f): continue
        rows = [json.loads(x) for x in open(f)]
        seq = [bad(r) for r in rows if r.get("status") == "ok" and r.get("tokens")]
        tot += len(seq); gar += sum(seq)
        for a, b in zip(seq, seq[1:]):
            if a and b: gg += 1
            elif a: gc += 1
            elif b: cg += 1
            else: cc += 1
    if tot == 0: print(name, "no data"); continue
    pgg = gg / (gg + gc) if gg + gc else float("nan"); pcg = cg / (cg + cc) if cg + cc else float("nan")
    print(f"{name}: runs {tot}, garbage {gar} ({gar/tot:.3f}) | P(garbage | previous garbage) {pgg:.3f} | P(garbage | previous clean) {pcg:.4f} | ratio {pgg/pcg if pcg else float('inf'):.0f}x")
