"""Task 11.24 analysis (bench/nd_handoff.py): solver-driven hand-off counts, prompt-length parsing, rank correlation."""
import shutil
from pathlib import Path

import pytest

from bench import nd_handoff as H

SRC = Path.home() / "nd-m3-build/pin-wqonce/src"
need_src = pytest.mark.skipif(not (SRC / "ggml/src/ggml-hexagon/htp/matmul-ops.h").exists() or shutil.which("cc") is None,
                              reason="needs the pinned llama.cpp source and a C compiler")


def test_prompt_tokens_parsing(tmp_path):
    f = tmp_path / "x.lane.log"
    f.write_text("a prompt eval time =     362.30 ms /   732 tokens (x)\nb prompt eval time = 1.0 ms / 12 tokens\nnoise\n")
    assert H.prompt_tokens(f) == [732, 12]


def test_spearman():
    assert H.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert H.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert H.spearman([1, 2, 2, 3], [1, 2, 3, 4]) == pytest.approx(0.9487, abs=1e-4)   # ties take their mean rank


@need_src
def test_handoffs_follow_the_microbatch_split(tmp_path):
    exe = H.build_solver(SRC, tmp_path)
    mats = [("ffn_down", 8192, 3072)]
    # Llama 3.2 3B ffn_down at 4 threads: the pinned solver picks m-chunk 224, n-chunk 96 for 512 rows (recorded 23 Nov)
    # -> ceil(512 / 224) = 3 m-blocks x ceil(3072 / 96) = 32 n-chunks = 96 hand-offs per micro-batch
    (act, mc, nc, ok), = H.solve(exe, [(8192, 3072, 512, 4)])
    assert ok == 1 and (mc, nc) == (224, 96)
    assert H.handoffs_per_call(exe, 1, mats, 512, 4) == 3 * 32
    # a 515-token prompt = 512 + 3 rows; 3 rows is the HVX path (<= 4 rows), so no extra hand-off
    assert H.handoffs_per_call(exe, 1, mats, 515, 4) == 96
    assert H.handoffs_per_call(exe, 2, mats, 512, 4) == 2 * 96     # per layer


@need_src
def test_a_700_token_prompt_is_512_plus_188(tmp_path):
    """The micro-batch split, checked against separate solver queries (rows=512 in every 'nd hmxsel' lane-log line)."""
    import math
    exe = H.build_solver(SRC, tmp_path)
    mats = [("attn_q", 3072, 3072), ("ffn_down", 8192, 3072)]
    want = 0
    for rows in (512, 188):
        for (_, k, n), (act, mc, nc, ok) in zip(mats, H.solve(exe, [(k, n, rows, 4) for _, k, n in mats])):
            want += math.ceil(rows / mc) * math.ceil(n / nc)
    assert H.handoffs_per_call(exe, 1, mats, 700, 4) == want
    alt = 0                                                           # a 256-row split must give a different count here
    for rows in (256, 256, 188):
        for (_, k, n), (act, mc, nc, ok) in zip(mats, H.solve(exe, [(k, n, rows, 4) for _, k, n in mats])):
            alt += math.ceil(rows / mc) * math.ceil(n / nc)
    assert alt != want
