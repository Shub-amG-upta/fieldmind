"""bench.nd_shape (task #3): the copy-race lead, checked by hand and against a brute-force walk of the copy loops."""
from __future__ import annotations

import os
import shutil
import subprocess

import pytest

from bench import nd_shape as S


def brute_lead(rows: int, cols: int, n: int) -> int:
    """Independent route: list every thread's reads in the order the pinned copy code makes them (row pairs outer,
    its own 32-column blocks inner) and count the reads before the one of the last-written tile (last row tile,
    last block)."""
    nb = cols // 32
    last = ((rows - 1) // 32, nb - 1)
    if n > 1 and nb >= n:
        ranges = [(list(range(rows))[0:rows], list(range(nb * i // n, nb * (i + 1) // n))) for i in range(n)]
    else:
        per = rows if n == 1 else -(-rows // n)
        if n > 1 and per % 2:
            per += 1
        ranges = [(list(range(s, min(rows, s + per))), list(range(nb))) for s in range(0, rows, per)]
    for row_list, blocks in ranges:
        count = 0
        for r in row_list[::2]:
            for b in blocks:
                if (r // 32, b) == last:
                    return count
                count += 1
    raise AssertionError("no thread reads the last tile")


def test_lead_by_hand_column_split_row_split_and_one_thread():
    assert S.lead(220, 256, 4) == 96 * 2 + 1          # 8 blocks / 4 threads: the last thread holds 2
    assert S.lead(220, 256, 3) == 96 * 3 + 2          # 8 blocks / 3 threads: 2, 3, 3
    assert S.lead(220, 256, 1) == 96 * 8 + 7          # one thread walks every block of the first 192 rows
    assert S.lead(220, 96, 4) == 12 * 3 + 2           # 3 blocks < 4 threads: rows split 56 each; row 192 is 24 rows in


@pytest.mark.parametrize("rows", [5, 31, 32, 33, 118, 220, 313, 512])
@pytest.mark.parametrize("cols", [32, 96, 256, 384, 480, 1024])
@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6])
def test_lead_equals_a_brute_force_walk_of_the_copy(rows, cols, n):
    assert S.lead(rows, cols, n) == brute_lead(rows, cols, n)


def test_ubatches_and_copy_calls_cover_the_whole_output():
    assert S.ubatches(732) == [512, 220] and S.ubatches(512) == [512] and S.ubatches(1100) == [512, 512, 76]
    calls = S.copy_calls(220, 8192, 224, 384)
    assert sum(r * c for r, c in calls) == 220 * 8192 and calls[-1] == (220, 8192 - 21 * 384)


@pytest.mark.skipif(not os.environ.get("ND_SHAPE_PROBE"), reason="set ND_SHAPE_PROBE to the compiled solver")
def test_the_compiled_pinned_solver_gives_the_recorded_chunks():
    solve = S.Solver(os.environ["ND_SHAPE_PROBE"])
    assert solve(3072, 8192, 512, 4) == (512, 256)    # recorded 2026-11-15 from the pinned header
    assert solve(3072, 8192, 512, 1) == solve(3072, 8192, 512, 6)   # the chunks do not depend on the thread count
    assert solve(8192, 3072, 512, 4) == (224, 96)


def test_min_lead_skips_batches_too_small_for_hmx_and_takes_the_minimum():
    fake = lambda k, n, m, nt: (min(m, 224), 256)                                 # noqa: E731
    with_tail = S.min_lead(514, "llama3b", 4, fake)                               # batches 512 and 2; 2 rows is not HMX
    assert with_tail == S.min_lead(512, "llama3b", 4, fake)
    assert with_tail["ubatch_rows"] == 512 and with_tail["lead"] == min(
        S.lead(r, c, 4) for _, k, n in S.MODELS["llama3b"] for r, c in S.copy_calls(512, n, 224, 256))
