import json, collections, sys
for chip in ("sm8650", "sm8750"):
    temps = [float(l.split()[2]) for l in open(f"results/nd/m9_s117_{chip}/VERY_HARD.temps.txt") if l.split()[2] != "None"]
    t3 = [round(sum(x)/len(x), 1) for x in (temps[:len(temps)//3], temps[len(temps)//3:2*len(temps)//3], temps[2*len(temps)//3:])]
    for p in (1, 2):
        rows = [json.loads(x) for x in open(f"results/nd/m9_s117_{chip}/VERY_HARD_{p}.jsonl")]
        ok = [r for r in rows[2:] if r["status"] == "ok"]
        modal = {k: collections.Counter(r["reply"] for r in ok if r["id"] == k).most_common(1)[0][0] for k in {r["id"] for r in ok}}
        odd = [int(r["reply"] != modal[r["id"]]) for r in ok]
        k = len(odd) // 3
        print(f"{chip} process {p}: odd by third of the session {sum(odd[:k])}/{k} {sum(odd[k:2*k])}/{k} {sum(odd[2*k:])}/{len(odd)-2*k} | mean temp by third {t3} C")
