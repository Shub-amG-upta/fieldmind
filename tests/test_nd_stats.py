"""bench.nd_stats (#53): Wilson interval, zero-count upper bound, odd calls per prompt, prompt-clustered bootstrap."""
from __future__ import annotations

import math

from bench import nd_stats as S


def tok(lp):
    return [{"id": 1, "logprob": lp, "top": {}}]


def rows(pattern):
    """pattern: list of (prompt id, logprob) in call order; first 2 calls are the warm-up."""
    return [{"id": p, "status": "ok", "tokens": tok(lp)} for p, lp in pattern]


def test_wilson_matches_known_values():
    lo, hi = S.wilson(71, 596)            # M9-44 pooled, reported as 0.096-0.148
    assert abs(lo - 0.0955) < 5e-4 and abs(hi - 0.1476) < 5e-4
    lo, hi = S.wilson(0, 300)
    assert lo == 0.0 and 0.012 < hi < 0.013


def test_zero_upper_bound_is_the_rule_of_three_scale():
    assert abs(S.zero_upper(300) - 0.00994) < 1e-4    # about 3 / 300
    assert math.isnan(S.zero_upper(0))


def test_odd_calls_counted_against_each_prompts_most_common_record():
    pat = [(0, -1.0), (1, -1.0)] + [(0, -0.1)] * 4 + [(0, -0.2)] + [(1, -0.3)] * 5
    s = S.summarise(rows(pat))
    assert s["calls"] == 10 and s["odd"] == 1 and s["prompts_varying"] == 1 and s["prompts"] == 2


def test_cluster_interval_is_wider_when_odd_calls_sit_in_one_prompt():
    concentrated = [[1] * 10] + [[0] * 10 for _ in range(9)]           # 10 odd, all in one prompt
    spread = [[1] + [0] * 9 for _ in range(10)]                          # 10 odd, one per prompt
    c_lo, c_hi = S.cluster_boot(concentrated)
    s_lo, s_hi = S.cluster_boot(spread)
    assert (c_hi - c_lo) > (s_hi - s_lo)
    assert s_lo == s_hi == 0.1                                           # every resample has rate 0.1


def test_wider_takes_the_outer_bounds_of_both_intervals():
    row = {"wilson_lo": "0.07", "wilson_hi": "0.14", "cluster_lo": "0.08", "cluster_hi": "0.15"}
    assert S.wider(row) == (0.07, 0.15)
