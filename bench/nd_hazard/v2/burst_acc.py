"""Second route for the burst law: fit garbage persistence on one GSM8K session, predict the other session's pass-to-pass
accuracy SD by simulation (garbage -> wrong; clean -> right with the question's clean-reply accuracy), against the
independent-garbage model at the same rate and the observed SD."""
import json, sys, random, statistics
sys.path.insert(0, ".")
from bench import nd_gsm8k
doc = json.load(open("reports/data/nd_gsm8k100_requests.json"))
gold = {q["id"]: nd_gsm8k._norm(str(q["answer"])) for q in doc["requests"]}
def load(s): return [json.loads(x) for x in open(f"results/nd/m9_gsm8k_sm8750/D_{s}.jsonl")]
def garb(r): return r["status"] != "ok" or "@" in (r.get("reply") or "")
def right(r): return (not garb(r)) and nd_gsm8k.final_number(r["reply"]) == gold[r["id"]]
def markov(rows):
    seq = [garb(r) for r in rows]; gg = sum(a and b for a, b in zip(seq, seq[1:])); g_ = sum(seq[:-1])
    cg = sum((not a) and b for a, b in zip(seq, seq[1:])); c_ = len(seq) - 1 - g_
    return gg / g_ if g_ else 0.0, cg / c_ if c_ else 0.0, sum(seq) / len(seq)
def clean_acc(rows):
    acc = {}
    for q in gold:
        cs = [right(r) for r in rows if r["id"] == q and not garb(r)]
        acc[q] = sum(cs) / len(cs) if cs else 0.0
    return acc
def obs_sd(rows):
    passes = [[r for r in rows if r["rep"] == k] for k in sorted({r["rep"] for r in rows})]
    accs = [sum(right(r) for r in p) / len(p) for p in passes]
    return statistics.pstdev(accs), [round(a, 2) for a in accs]
def sim(pgg, pcg, rate, acc, order, persist, n=4000, seed=0):
    rnd = random.Random(seed); sds = []
    for _ in range(n):
        g = rnd.random() < rate; accs = []
        for p in range(5):
            ok = 0
            for q in order:
                if persist: g = rnd.random() < (pgg if g else pcg)
                else: g = rnd.random() < rate
                ok += (not g) and (rnd.random() < acc[q])
            accs.append(ok / len(order))
        sds.append(statistics.pstdev(accs))
    return statistics.mean(sds)
for fit_s, test_s in (("s1", "s2"), ("s2", "s1")):
    fr, tr = load(fit_s), load(test_s)
    pgg, pcg, rate = markov(fr)
    acc = clean_acc(tr)
    order = [r["id"] for r in tr if r["rep"] == 0]
    sd, accs = obs_sd(tr)
    print(f"fit {fit_s} -> test {test_s}: P(g|g) {pgg:.3f}, P(g|clean) {pcg:.4f}, garbage rate {rate:.3f} | test passes {accs}, observed SD {sd:.3f} | "
          f"burst model SD {sim(pgg, pcg, rate, acc, order, True):.3f} | independent model SD {sim(pgg, pcg, rate, acc, order, False):.3f}")
