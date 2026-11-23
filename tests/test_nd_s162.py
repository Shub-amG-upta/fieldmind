"""M9-S162 scorer: outcomes of read() on built arms."""
from bench import nd_s162 as s


def ev(*sw):
    return [{"block": i, "canary_equal": not x, "switched": x, "canary_after_equal": True if x else None} for i, x in enumerate(sw)]


def rows(var_prompts, first_block, n_blocks=5):
    """20 prompts; the first var_prompts of them get a different record in the last block."""
    out = []
    for b in range(first_block, n_blocks):
        for p in range(20):
            out.append({"block": b, "id": p, "status": "ok", "tokens": [{"t": "a" if not (b == n_blocks - 1 and p < var_prompts) else "b"}]})
    return out


def arm(sw, var):
    e = ev(*sw)
    k = s.first_switch(e)
    return s.arm_summary(e, rows(var, k if k is not None else 0))


def ac():
    return arm([False] * 5, 0)


def test_works():
    r = s.read({"AD_a": arm([True, False, False, False, False], 1), "AD_b": arm([False, True, False, False, False], 0),
                "AC_a": ac(), "AC_b": ac()})
    assert r["reading"] == "adaptive works" and r["false_alarms"] == {"AC_a": 0, "AC_b": 0}


def test_late_switch_is_partial():
    r = s.read({"AD_a": arm([False, False, True, False, False], 0), "AD_b": arm([True, False, False, False, False], 0),
                "AC_a": ac(), "AC_b": ac()})
    assert r["reading"] == "partial"


def test_never_switches_or_still_varies_is_does_not_work():
    r1 = s.read({"AD_a": arm([False] * 5, 0), "AD_b": arm([True] + [False] * 4, 0), "AC_a": ac(), "AC_b": ac()})
    r2 = s.read({"AD_a": arm([True] + [False] * 4, 3), "AD_b": arm([True] + [False] * 4, 0), "AC_a": ac(), "AC_b": ac()})
    assert r1["reading"] == r2["reading"] == "adaptive does not work"


def test_edges_one_prompt_works_two_is_partial_three_fails():
    f = lambda v: s.read({"AD_a": arm([True] + [False] * 4, v), "AD_b": arm([True] + [False] * 4, 0), "AC_a": ac(), "AC_b": ac()})["reading"]
    assert f(1) == "adaptive works" and f(2) == "partial" and f(3) == "adaptive does not work"


def test_false_alarm_reported_and_thread_gate():
    a = arm([False, True, False, False, False], 0)
    r = s.read({"AD_a": arm([True] + [False] * 4, 0), "AD_b": arm([True] + [False] * 4, 0), "AC_a": a, "AC_b": ac()})
    assert r["false_alarms"] == {"AC_a": 1, "AC_b": 0}
    bad = dict(arm([True] + [False] * 4, 0), threads_ok=False)
    assert s.read({"AD_a": bad, "AD_b": bad, "AC_a": ac(), "AC_b": ac()})["reading"] == "no reading (thread count)"


def test_too_few_blocks_after_the_switch():
    a = arm([False, False, False, False, True], 0)
    assert s.read({"AD_a": a, "AD_b": a, "AC_a": ac(), "AC_b": ac()})["reading"].startswith("no reading")


def test_read_dir_needs_every_server_start_at_four_threads(tmp_path):
    import json
    for a in s.ARMS:
        (tmp_path / f"{a}.events.jsonl").write_text(json.dumps(ev(True, False)[0]) + "\n")
        (tmp_path / f"{a}.jsonl").write_text("")
        (tmp_path / f"{a}.seg0.lane.log").write_text("hwinfo: threads 4")
        (tmp_path / f"{a}.seg1.lane.log").write_text("hwinfo: threads 4")
    assert s.read_dir(tmp_path)["arms"]["AD_a"]["threads_ok"] is True
    (tmp_path / "AD_a.seg1.lane.log").write_text("hwinfo: threads 6")
    assert s.read_dir(tmp_path)["arms"]["AD_a"]["threads_ok"] is False


def test_read_dir_sm8750_twin_wants_six_threads(tmp_path):
    """M9-S170: the SM8750 twin passes threads=6; four-thread logs then fail and six-thread logs pass."""
    import json
    for a in s.ARMS:
        (tmp_path / f"{a}.events.jsonl").write_text(json.dumps(ev(True, False)[0]) + "\n")
        (tmp_path / f"{a}.jsonl").write_text("")
        (tmp_path / f"{a}.seg0.lane.log").write_text("hwinfo: threads 6")
    assert s.read_dir(tmp_path, 6)["arms"]["AD_a"]["threads_ok"] is True
    assert s.read_dir(tmp_path)["arms"]["AD_a"]["threads_ok"] is False
