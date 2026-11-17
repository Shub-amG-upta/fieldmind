"""Paper figures for the nondeterminism paper, as plain SVG (stdlib only) plus a CSV table per figure.

Every number is read from the results files below; nothing is typed in by hand except labels.
  fig1_margins   m4: gap between the top two candidates at the first token where repeated replies split, against the gap at
                 every scored position (pinned build, Llama 3B, NPU, results/nd/m4_probs/Llama-3.2-3B-Instruct_npu_s1.jsonl)
  fig2_switch    m9: share of identical-prefix positions that are bit-identical, default vs 2 vs 1 HVX thread
  fig3_agent     m6: ticks (of 3,559 aligned) that differ between two identical runs, per layer of the agent
  fig4_repeatability  #55: odd-call rate by HVX thread count (both chips) and by model (default vs safe threads)
Palette: dataviz reference categorical slots 1-3 (validated light: all checks pass; slot 3 below 3:1 -> every bar labelled,
CSV table beside each figure). Run from the repo root: .venv/bin/python paper_nd/figures/make_figures.py
"""
from __future__ import annotations

import csv
import json
import math
import os
import sys

sys.path.insert(0, ".")
from bench import nd_probs as P  # noqa: E402

OUT = "paper_nd/figures"
SURFACE, INK, INK2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
S1, S2, S3 = "#2a78d6", "#eb6834", "#1baf7a"
FONT = "font-family='Helvetica, Arial, sans-serif'"


def svg(w, h, body):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>"
            f"<rect width='{w}' height='{h}' fill='{SURFACE}'/>{body}</svg>")


def text(x, y, s, size=11, fill=INK, anchor="start", weight="normal"):
    return (f"<text x='{x:.1f}' y='{y:.1f}' {FONT} font-size='{size}' fill='{fill}' text-anchor='{anchor}' "
            f"font-weight='{weight}'>{s}</text>")


def write(name, body_svg, w, h, rows, header):
    with open(f"{OUT}/{name}.svg", "w") as f:
        f.write(svg(w, h, body_svg))
    with open(f"{OUT}/{name}.csv", "w", newline="") as f:
        cw = csv.writer(f)
        cw.writerow(header)
        cw.writerows(rows)
    print(f"wrote {OUT}/{name}.svg and .csv")


# ---------------------------------------------------------------- fig 1: near-tie margins (ECDF, log x)
def fig1():
    rows = [P._norm_tokens(json.loads(l)) for l in open("results/nd/m4_probs/Llama-3.2-3B-Instruct_npu_s1.jsonl")]
    ok = [r for r in rows if r["status"] == "ok" and r["tokens"]]
    by = {}
    for r in sorted(ok, key=lambda r: (r["session"], r["rep"])):
        by.setdefault(r["id"], []).append(r)
    split = []
    for runs in by.values():           # the same pairing and reading rule as bench.nd_probs.analyse
        for x in range(len(runs)):
            for y in range(x + 1, len(runs)):
                a, b = runs[x]["tokens"], runs[y]["tokens"]
                k = P.first_split(a, b)
                if k is None or k >= len(a) or k >= len(b):
                    continue
                ta, tb = a[k]["id"], b[k]["id"]
                for t in (a[k], b[k]):
                    if ta in t["top"] and tb in t["top"]:
                        split.append(abs(t["top"][ta] - t["top"][tb]))
    base = [m for r in ok for t in r["tokens"] if (m := P.baseline_margin(t)) is not None]
    W, H, L, R, T, B = 620, 330, 70, 150, 40, 50
    lo, hi = 1e-4, 1e1
    X = lambda v: L + (math.log10(max(lo, min(hi, v))) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * (W - L - R)
    Y = lambda p: T + (1 - p) * (H - T - B)
    g = []
    for d in range(-4, 2):                          # recessive grid and ticks
        x = X(10 ** d)
        g.append(f"<line x1='{x:.1f}' y1='{T}' x2='{x:.1f}' y2='{H-B}' stroke='{GRID}' stroke-width='1'/>")
        g.append(text(x, H - B + 16, f"10<tspan baseline-shift='super' font-size='8'>{d}</tspan>", 10, MUTED, "middle"))
    for p in (0, 0.25, 0.5, 0.75, 1):
        y = Y(p)
        g.append(f"<line x1='{L}' y1='{y:.1f}' x2='{W-R}' y2='{y:.1f}' stroke='{GRID}' stroke-width='1'/>")
        g.append(text(L - 8, y + 4, f"{int(p*100)}%", 10, MUTED, "end"))
    g.append(f"<line x1='{L}' y1='{H-B}' x2='{W-R}' y2='{H-B}' stroke='{AXIS}' stroke-width='1'/>")
    table = []
    for vals, col, name in ((split, S2, "where replies split"), (base, S1, "every position")):
        v = sorted(vals)
        pts = " ".join(f"{X(x):.1f},{Y((i + 1) / len(v)):.1f}" for i, x in enumerate(v) if lo <= x <= hi)
        g.append(f"<polyline points='{pts}' fill='none' stroke='{col}' stroke-width='2' stroke-linejoin='round'/>")
        med = v[len(v) // 2]
        g.append(f"<circle cx='{X(med):.1f}' cy='{Y(0.5):.1f}' r='4' fill='{col}' stroke='{SURFACE}' stroke-width='2'/>")
        g.append(text(W - R + 10, Y(0.5) + (-14 if col == S2 else 14), f"{name}", 11, INK))
        g.append(text(W - R + 10, Y(0.5) + (0 if col == S2 else 28), f"median {med:.3f} (n={len(v):,})", 10, INK2))
        g.append(f"<rect x='{W-R+2}' y='{Y(0.5)+(-22 if col==S2 else 6):.1f}' width='5' height='10' rx='1' fill='{col}'/>")
        for th in (0.01, 0.1, 1.0):
            table.append([name, f"<{th}", f"{sum(m < th for m in v)/len(v):.4f}", len(v), f"{med:.5f}"])
    g.append(text(L, 22, "Answers split only where the top two candidates were almost tied", 13, INK, weight="bold"))
    g.append(text((L + W - R) / 2, H - 12, "gap between the top two candidates (nats, log scale)", 11, INK2, "middle"))
    g.append(f"<text transform='translate(18,{(T+H-B)/2}) rotate(-90)' {FONT} font-size='11' fill='{INK2}' "
             f"text-anchor='middle'>share of positions</text>")
    write("fig1_margins", "".join(g), W, H, table, ["series", "band", "share_below", "n", "median"])


# ---------------------------------------------------------------- fig 2: the thread switch (grouped horizontal bars)
def share(path):
    if not os.path.exists(path):
        return None
    d = json.load(open(path))
    return list(d.values())[0]["jitter"]["share_bit_identical"]


def fig2():
    groups = [("Llama 3B · SM8650 (v75) · 20 prompts", "results/nd/m9_cause", ("B0_baseline", None, "B1_nhvx1")),
              ("Llama 3B · SM8750 (v79) · 20 prompts", "results/nd/m9_cause_sm8750", ("B0_baseline", "B6_nhvx2", "B1_nhvx1")),
              ("Qwen3-1.7B · SM8750 (v79) · 20 prompts", "results/nd/m9_qwen3_sm8750", ("QB0_baseline", "QB6_nhvx2", "QB1_nhvx1")),
              ("Llama 3B · SM8750 (v79) · 100 prompts", "results/nd/m9_llama100_sm8750", ("LB0_baseline", "LB6_nhvx2", "LB1_nhvx1"))]
    series = (("default threads", S1), ("2 threads", S2), ("1 thread", S3))
    W, L, R, T = 640, 250, 70, 64
    bar, gap, ggap = 12, 2, 18
    H = T + len(groups) * (3 * bar + 2 * gap + ggap) + 40
    X = lambda v: L + v * (W - L - R)
    g, table, y = [], [], T
    for p in (0, 0.5, 1):
        g.append(f"<line x1='{X(p):.1f}' y1='{T-6}' x2='{X(p):.1f}' y2='{H-34}' stroke='{GRID}' stroke-width='1'/>")
        g.append(text(X(p), H - 20, f"{int(p*100)}%", 10, MUTED, "middle"))
    for label, d, arms in groups:
        g.append(text(L - 10, y + 1.5 * bar + gap + 4, label, 11, INK, "end"))
        for (sname, col), arm in zip(series, arms):
            v = share(f"{d}/{arm}.analysis.json") if arm else None
            if v is None:
                g.append(text(X(0) + 4, y + bar - 2, "not run", 10, MUTED))
            else:
                w = max(X(v) - X(0), 1.5)
                g.append(f"<rect x='{X(0):.1f}' y='{y:.1f}' width='{w:.1f}' height='{bar}' rx='2' fill='{col}'/>")
                g.append(text(X(0) + w + 5, y + bar - 2, f"{v*100:.1f}%", 10, INK2))
            table.append([label, sname, "" if v is None else f"{v:.4f}", arm or "not run"])
            y += bar + gap
        y += ggap - gap
    lx = L
    for sname, col in series:                        # legend, always present (3 series)
        g.append(f"<rect x='{lx}' y='{T-30}' width='10' height='10' rx='2' fill='{col}'/>")
        g.append(text(lx + 14, T - 21, sname, 11, INK))
        lx += 14 + 7 * len(sname) + 22
    g.append(text(10, 20, "Fewer NPU threads make repeated calls bit-identical", 13, INK, weight="bold"))
    g.append(text((X(0) + X(1)) / 2, H - 4, "identical-prefix positions that are bit-identical across 5 calls", 11, INK2, "middle"))
    write("fig2_switch", "".join(g), W, H, table, ["configuration", "setting", "share_bit_identical", "arm"])


# ---------------------------------------------------------------- fig 3: how far a changed reply travels (m6)
def fig3():
    t = open("results/nd/m6_decisions/summary_r1r2.txt").read()
    s = json.loads(t[t.index("{"):])["summary"]
    rows = [("model reply text", s["reply_differ"]), ("reply's rank-1 case", s["reply_rank1_differ"]),
            ("published top cause", s["rules"]["published"]["top1_differ"]),
            ("right vs wrong", s["rules"]["published"]["right_differ"]),
            ("plant state", s["published_only"]["state"]), ("escalation", s["published_only"]["escalate"])]
    W, L, R, T, bar, gap = 600, 170, 90, 50, 16, 8
    H = T + len(rows) * (bar + gap) + 40
    vmax = rows[0][1]
    X = lambda v: L + v / vmax * (W - L - R)
    g, y = [], T
    for name, v in rows:
        g.append(text(L - 10, y + bar - 3, name, 11, INK, "end"))
        if v:
            g.append(f"<rect x='{L}' y='{y}' width='{max(X(v)-L, 2):.1f}' height='{bar}' rx='2' fill='{S1}'/>")
        g.append(text(max(X(v), L) + 6, y + bar - 3, f"{v}", 11, INK2))
        y += bar + gap
    g.append(f"<line x1='{L}' y1='{T-4}' x2='{L}' y2='{y-gap+4}' stroke='{AXIS}' stroke-width='1'/>")
    g.append(text(10, 22, "A changed reply rarely reaches the engineer", 13, INK, weight="bold"))
    g.append(text(10, 38, f"ticks that differ between two identical runs, of {s['ticks_aligned']:,} aligned ticks (m6)",
                  11, INK2))
    write("fig3_agent", "".join(g), W, H, rows, ["layer", "ticks_differ"])


# ---------------------------------------------------------------- fig 4: repeatability heatmap (#55)
# Odd-call rate (bench.nd_stats: calls after the first 2 whose full token record differs from the prompt's most common
# record) per cell. Sequential encoding: one blue ramp (dataviz reference sequential steps 100 -> 700), binned so that
# exact zero is the lightest step. Every cell is labelled (count / calls) and the CSV holds the same table.
SEQ = [("#cde2fb", INK), ("#86b6ef", INK), ("#3987e5", INK), ("#256abf", "#ffffff"), ("#184f95", "#ffffff"),
       ("#0d366b", "#ffffff")]
BINS = [0.0, 0.01, 0.05, 0.20, 0.50]          # 0 | (0,1 %] | (1,5 %] | (5,20 %] | (20,50 %] | > 50 %


def _bin(rate):
    if rate == 0:
        return 0
    return 1 + sum(rate > b for b in BINS[1:])


def fig4():
    from bench import nd_stats as NS

    def cell(path):
        if not os.path.exists(path):
            return None
        s = NS.summarise([json.loads(ln) for ln in open(path) if ln.strip()])
        return s["odd"], s["calls"]

    R = "results/nd"
    thr = ["1", "2", "3", "4", "5", "6", "CPU"]
    panel_a = [("SM8750 (v79), llama.cpp", [cell(f"{R}/m9_energy_threads_sm8750/N{t}.jsonl") for t in thr[:6]]
                + [cell(f"{R}/m9_energy_threads_sm8750/C.jsonl")]),
               ("SM8650 (v75), llama.cpp", [cell(f"{R}/energy_threads_sm8650/N{t}.jsonl") for t in thr[:6]]
                + [cell(f"{R}/energy_threads_sm8650/C.jsonl")])]
    models = ["Qwen3-0.6B", "Llama-3.2-1B-Instruct", "Qwen2.5-1.5B-Instruct", "SmolLM2-1.7B-Instruct", "gemma-2-2b-it",
              "Qwen2.5-3B-Instruct"]
    cols_b = ["SM8750 default (6)", "SM8750 3 threads", "SM8650 default (4)", "SM8650 1 thread"]
    panel_b = [(m, [cell(f"{R}/m9_modelsweep_sm8750/D_{m}.jsonl"), cell(f"{R}/m9_modelsweep_sm8750/T_{m}.jsonl"),
                    cell(f"{R}/m9_modelsweep_sm8650/D_{m}.jsonl"), cell(f"{R}/m9_modelsweep_sm8650/T_{m}.jsonl")])
               for m in models]

    cw, ch, L = 74, 34, 190
    W = L + 7 * cw + 20
    g, rows = [], []

    def grid(top, title, sub, cols, prow):
        g.append(text(10, top, title, 13, INK, weight="bold"))
        g.append(text(10, top + 16, sub, 11, INK2))
        y0 = top + 60
        for j, c in enumerate(cols):
            head, _, rest = c.partition(" ") if len(c) > 8 else (c, "", "")
            g.append(text(L + j * cw + cw / 2, y0 - (20 if rest else 8), head, 10, INK2, "middle"))
            if rest:
                g.append(text(L + j * cw + cw / 2, y0 - 8, rest, 10, INK2, "middle"))
        for i, (name, cells) in enumerate(prow):
            y = y0 + i * ch
            g.append(text(L - 10, y + ch / 2 + 4, name, 11, INK, "end"))
            for j, c in enumerate(cells):
                x = L + j * cw
                if c is None:
                    g.append(f"<rect x='{x+1}' y='{y+1}' width='{cw-2}' height='{ch-2}' rx='4' fill='{SURFACE}' "
                             f"stroke='{AXIS}' stroke-dasharray='3 3'/>")
                    g.append(text(x + cw / 2, y + ch / 2 + 4, "not run", 9, MUTED, "middle"))
                    rows.append([title, name, cols[j], "", "", ""])
                    continue
                k, n = c
                fill, ink = SEQ[_bin(k / n if n else 0)]
                g.append(f"<rect x='{x+1}' y='{y+1}' width='{cw-2}' height='{ch-2}' rx='4' fill='{fill}'>"
                         f"<title>{name}, {cols[j]}: {k} / {n} odd calls</title></rect>")
                g.append(text(x + cw / 2, y + ch / 2 + 4, f"{k}/{n}", 10, ink, "middle"))
                rows.append([title, name, cols[j], k, n, f"{k / n:.4f}" if n else ""])
        return y0 + len(prow) * ch

    yA = grid(22, "Run-to-run variation by HVX thread count", "odd calls / calls, Llama 3.2 3B Q4_0, 20 agent prompts "
              "(M9-36, M9-S36; CPU = llama.cpp CPU lane)", thr[:6] + ["CPU"], panel_a)
    yB = grid(yA + 40, "Across six models: default vs the safe thread count", "odd calls / calls, same prompts "
              "(M9-S46)", cols_b, panel_b)
    ly = yB + 30
    g.append(text(10, ly, "odd-call rate:", 10, INK2))
    labels = ["0", "≤ 1 %", "1–5 %", "5–20 %", "20–50 %", "> 50 %"]
    for i, (fill, _) in enumerate(SEQ):
        x = 100 + i * 70
        g.append(f"<rect x='{x}' y='{ly-11}' width='16' height='14' rx='3' fill='{fill}'/>")
        g.append(text(x + 22, ly, labels[i], 10, INK2))
    H = ly + 20
    write("fig4_repeatability", "".join(g), W, H, rows, ["panel", "row", "column", "odd", "calls", "rate"])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fig1(); fig2(); fig3(); fig4()
