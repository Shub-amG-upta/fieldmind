"""bench.nd_speed (task #11): the reading-rate runner and the pre-registered reading, with fake servers."""
from __future__ import annotations

import json

from bench import nd_speed as S

DOC = {"requests": [{"id": i, "prompt": f"p{i}"} for i in range(5)]}


def fake(tps):
    return lambda url, req: {"status": "ok", "prompt_n": 700, "prompt_ms": 700 / tps * 1000, "prompt_tps": tps,
                             "wall_ms": 1.0}


def rows_for(table, tmp_path):
    """table: {(lane, setting): tps}; two passes (_a, _b) per setting, as the driver runs them."""
    out = tmp_path / "r.jsonl"
    for (lane, s), tps in table.items():
        for p in ("a", "b"):
            S.run(DOC, "u", lane, f"{s}_{p}", 1, str(out), caller=fake(tps))
    return [json.loads(x) for x in out.read_text().splitlines()]


def test_body_asks_for_one_token_without_the_prompt_cache():
    b = S.body({"prompt": "hi"})
    assert b["max_tokens"] == 1 and b["cache_prompt"] is False and b["messages"][0]["content"] == "hi"


def test_reading_setup_explains_it_when_the_paper_settings_flip_the_ratio(tmp_path):
    rows = rows_for({("npu", "D"): 970, ("cpu", "D"): 120, ("npu", "BF"): 100, ("cpu", "BF"): 130,
                     ("npu", "B"): 300, ("cpu", "B"): 125, ("npu", "F"): 900, ("cpu", "F"): 118}, tmp_path)
    a = S.analyse(rows)
    assert abs(a["npu_over_cpu"]["D"] - 970 / 120) < 1e-9 and a["npu_over_cpu"]["BF"] < 1
    assert a["reading"] == "setup explains the contradiction"
    assert a["by_lane_setting"]["npu:D"]["calls"] == 10 and a["by_lane_setting"]["npu:D"]["failed"] == 0


def test_reading_part_and_none(tmp_path):
    part = S.analyse(rows_for({("npu", "D"): 960, ("cpu", "D"): 120, ("npu", "BF"): 300, ("cpu", "BF"): 120}, tmp_path / "p"))
    assert part["reading"] == "setup explains part of it"                       # 8.0 -> 2.5: below half, still > 1
    none = S.analyse(rows_for({("npu", "D"): 960, ("cpu", "D"): 120, ("npu", "BF"): 900, ("cpu", "BF"): 120}, tmp_path / "n"))
    assert none["reading"] == "setup does not explain it"                       # 8.0 -> 7.5
    assert S.analyse(rows_for({("npu", "D"): 960}, tmp_path / "i"))["reading"] == "incomplete"


def test_failed_calls_are_counted_not_used(tmp_path):
    out = tmp_path / "f.jsonl"
    S.run(DOC, "u", "npu", "D_a", 1, str(out), caller=lambda u, r: {"status": "error", "error": "x", "wall_ms": 1})
    S.run(DOC, "u", "npu", "D_a", 1, str(out), caller=fake(500))
    a = S.analyse([json.loads(x) for x in out.read_text().splitlines()])
    assert a["by_lane_setting"]["npu:D"] == {"median_tps": 500, "calls": 5, "failed": 5}


def test_a_flip_needs_a_clear_npu_lead_under_our_settings_first(tmp_path):
    # D ratio 1.5 (no clear lead), BF ratio 0.7: not "explains the contradiction", only "part"
    a = S.analyse(rows_for({("npu", "D"): 180, ("cpu", "D"): 120, ("npu", "BF"): 84, ("cpu", "BF"): 120}, tmp_path))
    assert a["reading"] == "setup explains part of it"
