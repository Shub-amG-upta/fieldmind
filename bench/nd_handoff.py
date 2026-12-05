"""Task 11.24 (post hoc, laptop only): does the race hazard follow the number of HMX hand-offs per call?

A hand-off is one weight chunk of one HMX matmul in one micro-batch: the DMA engine fills a raw buffer that HVX workers dequantize,
and HMX fills an output buffer that HVX workers copy out (htp/matmul-ops.c, pipelined loop). Per matmul and micro-batch:
m-blocks x n-chunks, from llama.cpp's own solver (bench/nd_handoff_solver.c, compiled from the pinned header). Per call: summed
over the prompt's micro-batches (512 rows, then the rest; rows=512 in every 'nd hmxsel' line), layers and weight matrices
(attention q/k/v/output, ffn gate/up/down; the output head runs on one row and is not an HMX matmul). Prompt length per call
from the lane log ('prompt eval time ... / N tokens').

Measured side, from the M9-S46 model sweep (both boards, 20 agent prompts x 5, D = default threads): clean share = D calls whose
full record equals their prompt's modal D record (seen >= 2 times; bench.nd_clean 'mode'; first 2 calls aside).
Per-hand-off hazard h = -ln(clean share) / mean hand-offs per call. If the hand-off count sets the hazard, h is about constant
across models on one board.
    python -m bench.nd_handoff <llama.cpp src at 99b95488c-equal headers> [--json out]
"""
from __future__ import annotations

import json
import math
import re
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

GGUF = Path.home() / "fieldmind-build/gguf"
MODELS = ["Qwen3-0.6B", "Llama-3.2-1B-Instruct", "Qwen2.5-1.5B-Instruct", "SmolLM2-1.7B-Instruct", "gemma-2-2b-it",
          "Qwen2.5-3B-Instruct"]
UBATCH = 512
MATS = ("attn_q", "attn_k", "attn_v", "attn_qkv", "attn_output", "ffn_gate", "ffn_up", "ffn_down")
BOARDS = {"sm8650": 4, "sm8750": 6}
_EVAL = re.compile(r"prompt eval time = +[0-9.]+ ms / +(\d+) tokens")


def build_solver(src: Path, out: Path) -> Path:
    h = src / "ggml/src/ggml-hexagon"
    exe = out / "nd_handoff_solver"
    subprocess.run(["cc", "-O1", "-std=gnu11", f"-I{h}/htp", f"-I{h}/..", f"-I{h}/../../include", "-include", "stdlib.h",
                    "-o", str(exe), str(Path(__file__).with_name("nd_handoff_solver.c"))], check=True)
    return exe


def solve(exe: Path, queries: list[tuple[int, int, int, int]]) -> list[tuple[int, int, int, int]]:
    p = subprocess.run([str(exe)], input="".join(f"{k} {n} {r} {t}\n" for k, n, r, t in queries), capture_output=True,
                       text=True, check=True)
    return [tuple(int(x) for x in ln.split()) for ln in p.stdout.splitlines()]


def shapes(model: str, src: Path) -> tuple[int, list[tuple[str, int, int]]]:
    sys.path.insert(0, str(src / "gguf-py"))
    from gguf import GGUFReader
    r = GGUFReader(str(GGUF / f"{model}-Q4_0-pure-embq8.gguf"))
    layers = sum(t.name.endswith("attn_norm.weight") for t in r.tensors)
    mats = [(t.name[6:-7], int(t.shape[0]), int(t.shape[1])) for t in r.tensors
            if t.name.startswith("blk.0.") and t.name[6:-7] in MATS]
    return layers, mats


def handoffs_per_call(exe: Path, layers: int, mats: list, tokens: int, nt: int) -> int:
    rows = [UBATCH] * (tokens // UBATCH) + ([tokens % UBATCH] if tokens % UBATCH else [])
    rows = [r for r in rows if r > 4]                                   # <= 4 rows: HVX path, no HMX (HTP_MM_HMX_MIN_NROWS)
    q = [(k, n, r, nt) for r in rows for _, k, n in mats]
    tot = 0
    for (k, n, r, _), (act, mc, nc, ok) in zip(q, solve(exe, q)):
        if ok and mc and nc:
            tot += math.ceil(r / mc) * math.ceil(n / nc)
    return tot * layers


def prompt_tokens(lane_log: Path) -> list[int]:
    return [int(x) for x in _EVAL.findall(lane_log.read_text(errors="replace"))]


def clean(d: Path, model: str) -> dict:
    """D calls equal to their prompt's modal D record seen >= 2 times (bench.nd_clean 'mode'). Not T's record: T changes the
    thread count of every op, and its answers differ from D's even for models that never vary (Qwen3-0.6B: 0 / 98 equal), so
    T is not the race-free D answer. With 5 calls per prompt this undercounts when clean calls are rare (a prompt whose clean
    record appears once counts 0)."""
    from bench import nd_clean
    return nd_clean.signature([json.loads(x) for x in open(d / f"D_{model}.jsonl")])


def run(src: Path) -> dict:
    out = {}
    with tempfile.TemporaryDirectory() as td:
        exe = build_solver(src, Path(td))
        for board, nt in BOARDS.items():
            d = Path(f"results/nd/m9_modelsweep_{board}")
            for m in MODELS:
                layers, mats = shapes(m, src)
                toks = prompt_tokens(d / f"D_{m}.lane.log")
                ho = [handoffs_per_call(exe, layers, mats, t, nt) for t in sorted(set(toks))]
                per = dict(zip(sorted(set(toks)), ho))
                mean_ho = statistics.mean(per[t] for t in toks)
                c = clean(d, m)
                share = c["clean_share"]
                h = (-math.log(share) / mean_ho) if share and share > 0 else None
                out[f"{board}/{m}"] = {"layers": layers, "threads": nt, "calls": c["calls"], "clean": c["clean"], "off_recurring": c["off_recurring_calls"],
                                       "clean_share": share, "tokens_mean": round(statistics.mean(toks), 1),
                                       "handoffs_per_call": round(mean_ho, 1), "h_per_1k_handoffs": round(1000 * h, 4) if h is not None else None}
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(0)
    res = run(Path(sys.argv[1]))
    print(json.dumps(res, indent=1))


# ---- 11.29: the same measure for the Llama 3B (fix-referenced, M9-S135 D arms, SM8650) and the 8B (M9-S141 D arms, SM8750) ----
# The 8B's GGUF is not on this laptop: its shapes are cited from Llama-3.1-8B-Instruct's config.json (hidden 4096, intermediate
# 14336, 32 layers, 8 KV heads x 128), not read from our file. Parameters of the sweep models: summed GGUF tensor elements.
L8B = (32, [("attn_q", 4096, 4096), ("attn_k", 4096, 1024), ("attn_v", 4096, 1024), ("attn_output", 4096, 4096),
            ("ffn_gate", 4096, 14336), ("ffn_up", 4096, 14336), ("ffn_down", 14336, 4096)])


def params(model: str, src: Path) -> int:
    sys.path.insert(0, str(src / "gguf-py"))
    from gguf import GGUFReader
    return sum(int(t.n_elements) for t in GGUFReader(str(GGUF / f"{model}-Q4_0-pure-embq8.gguf")).tensors)


def fix_clean(d: Path, d_arms: list[str], fix_arms: list[str]) -> dict:
    from bench import nd_clean
    L = lambda a: [json.loads(x) for x in open(d / f"{a}.jsonl")]
    ref = nd_clean.reference([L(a) for a in fix_arms])
    sig = [nd_clean.signature(L(a), ref) for a in d_arms]
    return {"clean": sum(s["clean"] for s in sig), "calls": sum(s["calls"] for s in sig)}


def extra(src: Path, s135: Path, s141: Path) -> dict:
    out = {}
    with tempfile.TemporaryDirectory() as td:
        exe = build_solver(src, Path(td))
        for key, (layers, mats), d, arms, fix, nt, n_par in (
                ("sm8650/Llama-3.2-3B-Instruct (fix ref)", shapes("Llama-3.2-3B-Instruct", src), s135, ["D_a", "D_b"], ["C_a", "C_b"], 4,
                 params("Llama-3.2-3B-Instruct", src)),
                ("sm8750/Llama-3.1-8B-Instruct (fix ref)", L8B, s141, ["D_a", "D_b"], ["F_a", "F_b"], 6, None)):
            toks = sum((prompt_tokens(d / f"{a}.lane.log") for a in arms), [])
            per = {t: handoffs_per_call(exe, layers, mats, t, nt) for t in set(toks)}
            c = fix_clean(d, arms, fix)
            share = c["clean"] / c["calls"]
            mean_ho = statistics.mean(per[t] for t in toks)
            out[key] = {"layers": layers, "threads": nt, **c, "clean_share": round(share, 4), "tokens_mean": round(statistics.mean(toks), 1),
                        "handoffs_per_call": round(mean_ho, 1), "params": n_par,
                        "h_per_1k_handoffs": round(-1000 * math.log(share) / mean_ho, 4) if share > 0 else None}
    return out


def weight_elems_per_call(exe: Path, layers: int, mats: list, tokens: int, nt: int) -> int:
    """Weight elements dequantized per call: every m-block re-streams and re-dequantizes the whole weight matrix."""
    rows = [UBATCH] * (tokens // UBATCH) + ([tokens % UBATCH] if tokens % UBATCH else [])
    rows = [r for r in rows if r > 4]
    q = [(k, n, r, nt) for r in rows for _, k, n in mats]
    tot = 0
    for (k, n, r, _), (act, mc, nc, ok) in zip(q, solve(exe, q)):
        if ok and mc:
            tot += math.ceil(r / mc) * k * n
    return tot * layers


def spearman(x: list[float], y: list[float]) -> float:
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = rank(x), rank(y); mx, my = statistics.mean(rx), statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else float("nan")
