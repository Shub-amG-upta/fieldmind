"""Appendix table app:riskbins (v4.1, 1 Dec 2026). Reads marginlaw_bins.dat (pass b of M9-S172, written by fig_marginlaw.py) and the
frozen constants in marginlaw_params.tex, and writes riskbins_table.tex: per wait and 5 C bin, calls, changed calls, observed share
and the frozen model's share at the bin centre. The model column is the logistic law evaluated at the bin's mid temperature, not a
per-call sum, and the table says so.
Run: env -u PYTHONPATH .venv/bin/python paper_nd/figures/nd24/tab_riskbins.py"""
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
params = dict(re.findall(r"\\newcommand\{\\ml([ABC])\}\{([-0-9.]+)\}", (HERE / "marginlaw_params.tex").read_text()))
A, B, C = (float(params[k]) for k in "ABC")
rows = [l.split() for l in (HERE / "marginlaw_bins.dat").read_text().splitlines()[1:] if l.strip()]


def law(t, w):
    return 1 / (1 + math.exp(-(A + B * (t - 60) / 10 - C * w / 100)))


out = ["% written by tab_riskbins.py from marginlaw_bins.dat and marginlaw_params.tex; do not edit by hand"]
last = None
for wait, tmid, n, ch, share, *_ in sorted(rows, key=lambda r: (int(r[0]), float(r[1]))):
    w, t = int(wait), float(tmid)
    lab = f"{w}\\,\\textmu s" if wait != last else ""
    if last is not None and wait != last:
        out.append("\\midrule")
    last = wait
    out.append(f"{lab} & {t - 2.5:.0f}--{t + 2.5:.0f} & {int(n)} & {int(ch)} & {float(share):.2f} & {law(t, w):.2f} \\\\")
(HERE / "riskbins_table.tex").write_text("\n".join(out) + "\n")
print("\n".join(out))
print(f"constants a={A} b={B} c={C}")
