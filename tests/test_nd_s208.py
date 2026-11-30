"""M9-S208 scorer tests: outcomes on synthetic arms, not formulas."""
import json

from bench import nd_s208 as s


def _rows(vary_warm=0, vary_cold=0, n_prompts=20, reps=5, date=s.DATE, status="ok"):
    rows = []
    for rep in range(reps):
        for p in range(n_prompts):
            for kind, k in (("c", vary_cold), ("w", vary_warm)):
                tok = [{"id": 1, "logprob": -0.1 - (0.01 * rep if p < k else 0), "top": {}}]
                rows.append({"id": f"{p}{kind}", "status": status, "tokens": tok, "reply": "x", "date_string": date})
    return rows


def _lane(arm, small, th=4):
    head = f"hwinfo: threads {th}\n" if arm.startswith("D") else f"hwinfo: threads {th}\n" + s.CAP_LINE + " (session 4)\n"
    evals = ["prompt eval time =      10.0 ms /     1 tokens"] * small + ["prompt eval time =     900.0 ms /   700 tokens"] * (200 - small)
    return head + "\n".join(evals)


def _arms(fc=(0, 0), fn=0, cache_small=100):
    m = {}
    for a in s.ARMS:
        warm = fc[0] if a == "F_c_a" else fc[1] if a == "F_c_b" else fn if a.startswith("F_n") else 6
        small = cache_small if "_c_" in a else 0
        m[a] = s.arm_metrics(_rows(vary_warm=warm, vary_cold=(6 if a.startswith("D") else 0)), _lane(a, small))
    return m


def test_build_pairs_cold_then_warm_with_same_prompt():
    src = {"requests": [{"id": i, "prompt": f"p{i}"} for i in range(25)]}
    doc = s.build(src)
    assert len(doc["requests"]) == 40
    assert [r["id"] for r in doc["requests"][:4]] == ["0c", "0w", "1c", "1w"]
    assert all(doc["requests"][2 * i]["prompt"] == doc["requests"][2 * i + 1]["prompt"] for i in range(20))


def test_fix_holds_with_cache():
    assert s.score(_arms())["reading"] == "the fix holds with the cache"


def test_cache_brings_it_back():
    assert s.score(_arms(fc=(3, 4)))["reading"] == "the cache brings it back"


def test_mixed():
    assert s.score(_arms(fc=(0, 2)))["reading"] == "mixed"


def test_cache_that_does_not_act_is_invalid():
    r = s.score(_arms(cache_small=79))
    assert r["reading"].startswith("no reading") and "V4_cache_acts" in r["reading"]


def test_fix_failing_cold_is_invalid():
    r = s.score(_arms(fn=1))
    assert "V3_fix_holds_cold" in r["reading"]


def test_unpinned_date_is_invalid():
    m = _arms()
    m["F_c_a"] = s.arm_metrics(_rows(date="25 Sep 2023"), _lane("F_c_a", 100))
    assert "V5_date" in s.score(m)["reading"]


def test_default_arm_with_cap_line_is_invalid():
    m = _arms()
    m["D_c_a"]["cap_line"] = True
    assert "V2_lanes" in s.score(m)["reading"]


def test_read_dir_roundtrip(tmp_path):
    for a in s.ARMS:
        warm = 3 if a in ("F_c_a", "F_c_b") else 0 if a.startswith("F") else 6
        (tmp_path / f"{a}.jsonl").write_text("\n".join(json.dumps(r) for r in _rows(vary_warm=warm)))
        (tmp_path / f"{a}.lane.log").write_text(_lane(a, 100 if "_c_" in a else 0))
    assert s.read_dir(tmp_path)["reading"] == "the cache brings it back"


def test_two_varying_in_each_cache_arm_is_mixed_not_back():
    assert s.score(_arms(fc=(2, 2)))["reading"] == "mixed"


def test_fix_failing_in_the_second_cold_arm_only_is_invalid():
    m = _arms()
    m["F_n_b"] = s.arm_metrics(_rows(vary_warm=1), _lane("F_n_b", 0))
    assert "V3_fix_holds_cold" in s.score(m)["reading"]


def test_sm8750_default_threads_six():
    m = {a: s.arm_metrics(_rows(vary_warm=(6 if a.startswith("D") else 0), vary_cold=(6 if a.startswith("D") else 0)),
                          _lane(a, 100 if "_c_" in a else 0, th=6)) for a in s.ARMS}
    assert s.score(m, threads=6)["reading"] == "the fix holds with the cache"
    assert "V2_lanes" in s.score(m)["reading"]          # default 4 threads still required unless asked


def _crows(changed=(), vary=0, reply_w="A"):
    rows = []
    for rep in range(5):
        for p in range(20):
            for kind in ("c", "w"):
                txt = (reply_w if (kind == "w" and p in changed) else "A") + ("" if not (p < vary and kind == "w") else str(rep))
                tok = [{"id": 1, "logprob": -0.1 - (0.01 * rep if (p < vary and kind == "w") else 0), "top": {}}]
                rows.append({"id": f"{p}{kind}", "status": "ok", "tokens": tok, "reply": txt, "date_string": s.DATE})
    return rows


def _c(changed_a=(), changed_b=(), vary=0, small=100):
    rows = {"F_n_a": _crows(), "F_n_b": _crows(), "F_c_a": _crows(changed_a, vary, "B"), "F_c_b": _crows(changed_b, vary, "B")}
    lanes = {a: _lane(a, small if "_c_" in a else 0) for a in rows}
    return s.score_c(rows, lanes)


def test_c_cache_changes_answer_repeatably():
    assert _c((4, 6), (4, 6))["reading"] == "the cache changes the answer, repeatably"


def test_c_cache_does_not_change():
    assert _c()["reading"] == "the cache does not change the answer"


def test_c_different_sets_is_mixed():
    assert _c((4, 6), (4,))["reading"] == "mixed"


def test_c_varying_warm_is_mixed_not_repeatable():
    assert _c((4, 6), (4, 6), vary=1)["reading"] == "mixed"


def test_c_cache_not_acting_is_invalid():
    assert "V4_cache_acts" in _c((4,), (4,), small=79)["reading"]


def test_c_build_uses_requests_20_to_39():
    src = {"requests": [{"id": i, "prompt": f"p{i}"} for i in range(50)]}
    doc = s.build(src, s.C_START)
    assert doc["requests"][0]["id"] == "20c" and doc["requests"][-1]["id"] == "39w" and len(doc["requests"]) == 40


def _e(changed_a, changed_b, vary=0):
    rows = {"F_n_a": _crows(), "F_n_b": _crows(), "F_c_a": _crows(changed_a, vary, "B"), "F_c_b": _crows(changed_b, vary, "B")}
    return s.score_e(rows, {a: _lane(a, 100 if "_c_" in a else 0) for a in rows})


S208_IDS = tuple(int(x) for x in s.S208_SET)


def test_e_s208_set_repeats():
    assert _e(S208_IDS, S208_IDS)["reading"] == "S208's set repeats"


def test_e_other_set_is_mixed():
    assert _e(S208_IDS[:-1], S208_IDS[:-1])["reading"] == "mixed"


def test_e_none_changes():
    assert _e((), ())["reading"] == "the cache does not change the answer"


def test_e_on_s208_data_repeats_itself():
    from pathlib import Path
    d = Path("results/nd/m9_s208_sm8650")
    if d.exists():
        assert s.read_dir_c(d, e=True)["reading"] == "S208's set repeats"


def _frows(changed=(), n=60):
    rows = []
    for rep in range(5):
        for p in range(n):
            for kind in ("c", "w"):
                rows.append({"id": f"{p}{kind}", "status": "ok", "tokens": [{"id": 1, "logprob": -0.1, "top": {}}],
                             "reply": "B" if (kind == "w" and p in changed) else "A", "date_string": s.DATE})
    return rows


def test_f_sixty_prompts_counts_and_reads(tmp_path):
    import json as _j
    for a in s.C_ARMS:
        rows = _frows((5, 50) if a.startswith("F_c") else ())
        (tmp_path / f"{a}.jsonl").write_text("\n".join(_j.dumps(r) for r in rows))
        (tmp_path / f"{a}.lane.log").write_text(_lane(a, 300 if "_c_" in a else 0))
    out = s.read_dir_f(tmp_path)
    assert out["reading"] == "the cache changes the answer, repeatably" and out["estimate"]["F_c_a"] == "2 of 60"


def test_f_twenty_prompt_arm_is_incomplete_for_sixty():
    rows = {a: _frows(n=20) for a in s.C_ARMS}
    out = s.score_c(rows, {a: _lane(a, 100 if "_c_" in a else 0) for a in rows}, n=60)
    assert "V1_complete" in out["reading"]


def test_f_build_takes_requests_40_to_99():
    doc = s.build({"requests": [{"id": i, "prompt": f"p{i}"} for i in range(100)]}, s.F_START, s.F_N)
    assert len(doc["requests"]) == 120 and doc["requests"][0]["id"] == "40c" and doc["requests"][-1]["id"] == "99w"
