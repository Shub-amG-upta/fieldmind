"""Task #3 (paper_nd/TASKS.md): a parameter-free geometric predictor of the HMX output-copy race, from matrix shapes.

    python -m bench.nd_shape table --probe <nd_shape_probe binary> [--out f.json]

Mechanism (C9/C10 in paper_nd/FINDINGS_MAP.md): the HMX job is marked done before HMX has stored its last output
tiles, and HVX threads then copy the chunk out of VTCM. Everything below is read from the pinned source (99b95488c):
- chunks: `htp_mm_hmx_solve_2d_params` (matmul-ops.h), compiled unchanged by bench/nd_shape_probe.c;
- HMX store order: `core_dot_chunk_fp16` (hmx-mm-kernels-tiled.h) loops row tiles outer, column tiles inner, so the
  last tile written is the rightmost column tile of the last row tile;
- copy split: `transfer_output_chunk_threaded` (matmul-ops.c): by 32-column blocks when n_threads > 1 and the chunk
  has at least n_threads blocks (thread i gets blocks floor(nb*i/N) .. floor(nb*(i+1)/N)); otherwise by rows
  (align_up(ceil(rows/N), 2) rows per thread);
- copy order: `transfer_output_chunk_fp16_to_fp32_col_chunk` walks row pairs, and within a row pair its own blocks
  left to right.

**Lead** of one copy call = the number of (row pair x 32-column block) reads the thread holding the last-written tile
makes before it first reads that tile. Smaller lead = the copy reaches the unfinished tile sooner. No timing constant
enters; the lead is in units of copy work. Per prompt and thread count: the minimum lead over every HMX copy call of
the prompt's prefill. Pre-registration: reports/nd/shape3_prereg.md. No plant data is read here.
"""
from __future__ import annotations

import argparse
import functools
import json
import subprocess
import sys

TILE = 32                       # HTP_MM_HMX_TILE_N_COLS = _N_ROWS = 32 (matmul-ops.h)
MIN_NROWS = 4                   # HTP_MM_HMX_MIN_NROWS: HMX only when the batch has more than 4 rows (ggml-hexagon.cpp)
VTCM_BYTES = 8 * 1024 * 1024    # both boards' lane logs: "hwinfo: ... vtcm 8 MB"; the budget is sess->vtcm_size
UBATCH = 512                    # lane logs: "n_ubatch = 512" (n_batch 2048)
Q4_0 = 2                        # HTP_TYPE_Q4_0 (htp-ops.h); lane logs: every block matrix is q4_0 in both models

# DERIVED from the GGUF files (gguf-py GGUFReader, tensor shapes [K, N] of blk.0; all 28 blocks are the same):
# Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf and Qwen3-1.7B (shapes read from its Q8_0-pure twin; the Q4_0 file's
# lane log lists 196 q4_0 tensors = 28 x 7). The output projection runs on 1 row (the last token's logits), which is
# not an HMX matmul (rows <= MIN_NROWS), so it is not listed.
MODELS = {
    "llama3b": [("attn_q", 3072, 3072), ("attn_k", 3072, 1024), ("attn_v", 3072, 1024), ("attn_output", 3072, 3072),
                ("ffn_gate", 3072, 8192), ("ffn_up", 3072, 8192), ("ffn_down", 8192, 3072)],
    "qwen3_1p7b": [("attn_q", 2048, 2048), ("attn_k", 2048, 1024), ("attn_v", 2048, 1024), ("attn_output", 2048, 2048),
                   ("ffn_gate", 2048, 6144), ("ffn_up", 2048, 6144), ("ffn_down", 6144, 2048)],
}


def ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def ubatches(n_tokens: int, ub: int = UBATCH) -> list[int]:
    return [min(ub, n_tokens - s) for s in range(0, n_tokens, ub)]


def lead(rows: int, cols: int, n_threads: int) -> int:
    """Reads made by the thread holding the last-written tile before it first reads that tile (see module doc)."""
    nb = cols // TILE
    last_tile_row0 = TILE * (ceil_div(rows, TILE) - 1)          # first row of the last row tile
    if n_threads > 1 and nb >= n_threads:                        # column split: the last thread holds the last block
        s_last = nb - (nb * (n_threads - 1)) // n_threads
        return (last_tile_row0 // 2) * s_last + (s_last - 1)
    per = rows if n_threads == 1 else ceil_div(rows, n_threads)
    per = per + (per % 2) if n_threads > 1 else per              # hex_align_up(n_chunks_per_task, 2)
    start = (last_tile_row0 // per) * per                        # the thread whose rows contain the last row tile
    return ((last_tile_row0 - start) // 2) * nb + (nb - 1)


def copy_calls(m: int, n: int, m_chunk: int, n_chunk: int) -> list[tuple[int, int]]:
    """(rows, cols) of every output copy of one matmul: row chunks of m_chunk, column chunks of n_chunk."""
    return [(min(m_chunk, m - r), min(n_chunk, n - c)) for r in range(0, m, m_chunk) for c in range(0, n, n_chunk)]


class Solver:
    def __init__(self, probe: str):
        self.probe = probe

    @functools.lru_cache(maxsize=None)
    def __call__(self, k: int, n: int, m: int, n_threads: int, wtype: int = Q4_0) -> tuple[int, int]:
        out = subprocess.run([self.probe, str(wtype), str(k), str(n), str(m), str(n_threads), str(VTCM_BYTES)],
                             capture_output=True, text=True, check=True).stdout.split()
        if out[0] != "1":
            raise RuntimeError(f"solver found no HMX chunking for k={k} n={n} m={m}")
        return int(out[1]), int(out[2])


def min_lead(n_tokens: int, model: str, n_threads: int, solve) -> dict:
    """The smallest lead over every HMX output copy in the prompt's prefill, and where it occurs."""
    best = None
    for m in ubatches(n_tokens):
        if m <= MIN_NROWS:
            continue
        for name, k, n in MODELS[model]:
            mc, nc = solve(k, n, m, n_threads)
            for rows, cols in copy_calls(m, n, mc, nc):
                L = lead(rows, cols, n_threads)
                if best is None or L < best["lead"]:
                    best = {"lead": L, "matrix": name, "ubatch_rows": m, "rows": rows, "cols": cols}
    return best


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    t = sub.add_parser("table")
    t.add_argument("--probe", required=True)
    t.add_argument("--tokens", required=True, help="JSON {model: {prompt_id: n_tokens}}")
    t.add_argument("--nmax", type=int, default=6)
    t.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    solve = Solver(a.probe)
    tokens = json.load(open(a.tokens))
    table = {model: {pid: {str(nt): min_lead(T, model, nt, solve) for nt in range(1, a.nmax + 1)}
                     for pid, T in sorted(ids.items(), key=lambda kv: int(kv[0]))}
             for model, ids in tokens.items()}
    s = json.dumps(table, indent=1)
    if a.out:
        open(a.out, "w").write(s)
    print(s if not a.out else f"written {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
