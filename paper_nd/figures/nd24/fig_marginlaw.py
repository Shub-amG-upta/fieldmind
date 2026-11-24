"""Figure fig:marginlaw. M9-S172 (8 Gen 3 / v75): observed share of changed calls in 5 C temperature bins, pass b only (W100_b, W60_b,
W30_b, W0_b), per wait, with Wilson 95 % intervals; and the frozen law (reports/nd/m9_s175_frozen.json, fitted on pass a)
P = sigmoid(a + b (T - 60)/10 - c wait/100). Calls, times, temperatures and "changed" exactly as bench/nd_s172.py (full token record
against the fix's record for the prompt; each call's T is the nearest 2-s temperature sample within 10 s).
Writes marginlaw_bins.dat, marginlaw_params.tex (a, b, c as TeX macros; also re-fitted on pass a as a check), prints observed/predicted
changed calls per wait and checks them against results/nd/m9_s172_sm8650/reading.json.
Run: env -u PYTHONPATH .venv/bin/python paper_nd/figures/nd24/fig_marginlaw.py"""
import json, math, sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from bench import nd_s172 as S  # noqa: E402

OUT = Path(__file__).resolve().parent
d = ROOT / "results" / "nd" / "m9_s172_sm8650"
frozen = json.load(open(ROOT / "reports" / "nd" / "m9_s175_frozen.json"))["law_v75"]
TH = (frozen["a"], frozen["b_per_10C"], frozen["c_per_100us"])

log = (d / "m9.log").read_text(errors="replace")
t_run = {Path(f).name: datetime.strptime(t, "%Y-%m-%d %H:%M:%S").timestamp() for t, f in S._RUN.findall(log)}
samples = [(float(a), float(b)) for a, b in (l.split()[:2] for l in (d / "temps.tsv").read_text().splitlines()) if b != "None"]
rows = {a: [json.loads(x) for x in open(d / f"{a}.jsonl") if x.strip()] for a in S.ARMS}
ref = S.reference([rows["C_a"], rows["C_b"]])
P = {}
for a in S.W_ARMS_A + S.W_ARMS_B:
    temps = S.temp_at(S.call_times(rows[a], t_run[a]), samples)
    P[a] = S.points(rows[a], temps, ref, S.WAIT[S.cls_of(a)])
refit = S.fit([p for a in S.W_ARMS_A for p in P[a]])
print("frozen law  a=%.4f b=%.4f c=%.4f" % TH)
print("refit pass a a=%.4f b=%.4f c=%.4f (check: equals frozen)" % refit)
assert all(abs(x - y) < 1e-3 for x, y in zip(TH, refit))
with open(OUT / "marginlaw_params.tex", "w") as f:
    f.write("%% written by fig_marginlaw.py from reports/nd/m9_s175_frozen.json\n")
    f.write("\\newcommand{\\mlA}{%.4f}\n\\newcommand{\\mlB}{%.4f}\n\\newcommand{\\mlC}{%.4f}\n" % TH)

reading = json.load(open(d / "reading.json"))["forward_b"]
EDGES = list(range(40, 90, 5))


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h


Tall = [p[0] for a in S.W_ARMS_B for p in P[a]]
print("pass-b temperature range %.1f - %.1f C" % (min(Tall), max(Tall)))
lines = ["wait Tmid n changed share errminus errplus"]
print("\nwait  arm    calls  observed  predicted  (reading.json: predicted/observed)")
for a in S.W_ARMS_B:
    w = S.WAIT[S.cls_of(a)]
    pts = P[a]
    obs = sum(c for *_, c in pts)
    pred = sum(S._p(TH, T, w) for T, _, _ in pts)
    rj = reading[a]
    print(f"{w:4d}  {a:6s} {len(pts):5d}  {obs:8d}  {pred:9.1f}  ({rj['predicted']}/{rj['observed']})")
    assert obs == rj["observed"] and abs(pred - rj["predicted"]) < 0.06
    for lo in EDGES:
        b = [c for T, _, c in pts if lo <= T < lo + 5]
        if len(b) < 5:
            continue
        k, n = sum(b), len(b)
        l, u = wilson(k, n)
        lines.append(f"{w} {lo+2.5:.1f} {n} {k} {k/n:.4f} {k/n-l:.4f} {u-k/n:.4f}")
        print(f"      bin {lo}-{lo+5}: n={n:3d} changed {k:3d} share {k/n:.3f}")
(OUT / "marginlaw_bins.dat").write_text("\n".join(lines) + "\n")
