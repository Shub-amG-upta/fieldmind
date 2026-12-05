"""bench.nd_length_sweep (M9-S38): request building, pass order and the pre-registered trend reading, with fakes."""
from __future__ import annotations

import json

import pytest

from bench import nd_length_sweep as L


def fake_post(n_tokens=2700):
    def post(url, path, payload, timeout=120.0):
        if path == "/apply-template":
            return {"prompt": "<t>" + payload["messages"][0]["content"]}
        return {"tokens": list(range(n_tokens))}
    return post


def test_prepare_refuses_sources_shorter_than_the_longest_length():
    doc = {"requests": [{"id": i, "prompt": f"p{i}"} for i in range(3)]}
    assert [s["n_tokens"] for s in L.prepare(doc, "u", post=fake_post())["sources"]] == [2700] * 3
    with pytest.raises(ValueError):
        L.prepare(doc, "u", post=fake_post(n_tokens=2499))


def test_run_cuts_to_each_length_in_pass_order(tmp_path):
    prep = {"sources": [{"source": 0, "ids": list(range(3000))}]}
    seen = []

    def caller(url, ids):
        seen.append(len(ids))
        return {"status": "ok", "tokens": [{"id": 1, "logprob": -0.1, "top": {}}]}
    L.run(prep, "u", "LB", "B", 1, str(tmp_path / "b.jsonl"), "m", "b", caller=caller)
    assert seen == L.LENGTHS[::-1]
    assert json.loads((tmp_path / "b.jsonl").read_text().splitlines()[0])["length"] == L.LENGTHS[-1]


def synth(session, share_of, reps=5, n_pos=10):
    rows, k = [], 0
    for rep in range(reps):
        for T in L.LENGTHS:
            for s in range(2):
                same = round(share_of(T) * n_pos)
                rows.append({"id": f"T{T}_s{s}", "length": T, "session": session, "rep": rep, "status": "ok", "_order": k,
                             "tokens": [{"id": 7, "logprob": -1.0 if p < same else -1.0 - 0.001 * (rep + 1), "top": {}}
                                        for p in range(n_pos)]})
                k += 1
    return rows


def test_trend_readings():
    up = lambda T: min(1.0, T / 2500)                                                 # noqa: E731
    down = lambda T: max(0.0, 1 - T / 2500)                                           # noqa: E731
    flat = lambda T: 0.5                                                              # noqa: E731
    assert L.analyse(synth("LA", up) + synth("LB", up))["reading"] == "longer prompts are more repeatable"
    assert L.analyse(synth("LA", down) + synth("LB", down))["reading"] == "longer prompts are less repeatable"
    assert L.analyse(synth("LA", flat) + synth("LB", flat))["reading"] == "incomplete"   # constant share: no tau
    assert L.analyse(synth("LA", up) + synth("LB", down))["reading"] == "undetermined"
    assert L.analyse(synth("LA", up))["reading"] == "incomplete"


def test_no_trend_needs_small_tau_in_both_passes():
    # a share that goes up then down across length: tau near zero
    hump = lambda T: 1.0 - abs(T - 700) / 2500                                        # noqa: E731
    a = L.analyse(synth("LA", hump) + synth("LB", hump))
    t = a["passes"]["LA"]["tau_length_share"]
    assert abs(t) < 0.20 and a["reading"] == "no length trend"


def test_a_moderate_trend_reads_as_a_trend_at_the_registered_bar():
    by_len = dict(zip(sorted(L.LENGTHS), [0.1, 0.3, 0.2, 0.5, 0.4, 0.6, 0.3, 0.7, 0.8, 0.5, 0.9, 1.0]))
    a = L.analyse(synth("LA", by_len.get) + synth("LB", by_len.get))
    t = a["passes"]["LA"]["tau_length_share"]
    assert 0.40 <= t < 0.95 and a["reading"] == "longer prompts are more repeatable"


def test_the_first_two_calls_of_a_session_are_set_aside():
    rows = synth("LA", lambda T: 1.0) + synth("LB", lambda T: 1.0)
    first = L.LENGTHS[0]
    for r in rows:
        if r["session"] == "LA" and r["_order"] < 2:
            r["tokens"] = [t | {"logprob": -5.0} for t in r["tokens"]]
    assert L.analyse(rows)["passes"]["LA"]["share_by_length"][str(first)] == 1.0


# M9-S50 (#32): varying long cells and the wait reading.
def cells_rows(session, vary, reps=3, first_odd=None, failed=()):
    """One row per (rep, length, source 0-5). `vary`: set of (T, s) whose rep-2 call differs. `first_odd`: a (T, s)
    whose very first call of the session differs (it must be set aside). `failed`: (T, s) whose rep-1 call failed."""
    rows, k = [], 0
    for rep in range(reps):
        for T in L.LENGTHS:
            for s in range(6):
                lp = -1.0
                if rep == 2 and (T, s) in vary:
                    lp = -1.5
                if k < 2 and first_odd == (T, s):
                    lp = -2.0
                st = "error" if (rep == 1 and (T, s) in failed) else "ok"
                rows.append({"id": f"T{T}_s{s}", "length": T, "session": session, "status": st, "_order": k,
                             "tokens": [{"id": 7, "logprob": lp, "top": {}}] if st == "ok" else None})
                k += 1
    return rows


def test_varying_cells_counts_only_long_cells():
    v = L.varying_cells(cells_rows("P", {(700, 0), (2500, 5), (480, 1), (50, 2)}))["P"]
    assert v["cells"] == 30 and v["varying"] == 2           # 480 and 50 are below 700: not counted


def test_varying_cells_sets_the_first_two_calls_aside_and_skips_failed_calls():
    first = (L.LENGTHS[0], 0)                                # 700, source 0: the session's first call
    assert first[0] >= L.LONG
    assert L.varying_cells(cells_rows("P", set(), first_odd=first))["P"]["varying"] == 0
    v = L.varying_cells(cells_rows("P", {(1000, 3)}, failed={(1000, 3)}))["P"]
    assert v["varying"] == 1 and v["failed_calls"] == 1


def test_wait_long_reading_outcomes_and_edges():
    R = L.wait_long_reading
    assert R([30, 28], [0, 0]) == "the wait holds on long prompts"
    assert R([30, 28], [5, 9]) == "the wait does not hold on long prompts"
    assert R([30, 28], [4, 9]) == "partial"                 # 4 is below MIN_VARY in one pass
    assert R([30, 28], [0, 1]) == "partial"
    assert R([4, 3], [0, 0]).startswith("uninformative")    # the default must vary in at least one pass
    assert R([5, 0], [0, 0]) == "the wait holds on long prompts"
    assert R([30], [0, 0]) == "incomplete"


def test_waitlong_cli_groups_arm_files_by_setting(tmp_path, capsys):
    allv = {(T, s) for T in L.LENGTHS if T >= L.LONG for s in range(6)}
    for name, vary in {"D_LA": allv, "D_LB": allv, "W100_LA": set(), "W100_LB": set(),
                       "W80_LA": {(700, 0)}, "W80_LB": set()}.items():
        with open(tmp_path / f"{name}.jsonl", "w") as f:
            for r in cells_rows(name, vary):
                f.write(json.dumps({k: v for k, v in r.items() if k != "_order"}) + "\n")
    L.main(["waitlong", *[str(p) for p in sorted(tmp_path.glob("*.jsonl"))]])
    out = json.loads(capsys.readouterr().out)
    assert [a["varying"] for a in out["arms"]["D"]] == [30, 30]
    assert out["readings"] == {"W100": "the wait holds on long prompts", "W80": "partial"}


# M9-S53 (#36): the safe thread count on long prompts, per model.
def test_fix_long_reading_outcomes_and_edges():
    R = L.fix_long_reading
    assert R([0, 0], [0, 0]) == "the safe thread count holds on long prompts"
    assert R([1, 0], [0, 0]) == "partial"                   # one short cell varying is not "holds"
    assert R([9, 7], [5, 6]) == "the safe thread count does not hold on long prompts"
    assert R([9, 7], [4, 6]) == "partial"
    assert R([0], [0]) == "incomplete"


def test_fixlong_cli_reads_model_names_and_counts_all_and_long_cells(tmp_path, capsys):
    allv = {(T, s) for T in L.LENGTHS for s in range(6)}
    files = {"LA_Qwen3-0.6B": set(), "LB_Qwen3-0.6B": set(),
             "LA_gemma-2-2b-it": allv, "LB_gemma-2-2b-it": {(50, 0)}}
    for name, vary in files.items():
        with open(tmp_path / f"{name}.jsonl", "w") as f:
            for r in cells_rows(name.split("_")[0], vary):
                f.write(json.dumps({k: v for k, v in r.items() if k != "_order"}) + "\n")
    L.main(["fixlong", *[str(tmp_path / f"{n}.jsonl") for n in files]])
    out = json.loads(capsys.readouterr().out)
    g = out["models"]["gemma-2-2b-it"]
    assert [p["varying"] for p in g] == [72, 1] and [p["long_varying"] for p in g] == [30, 0]
    assert out["readings"] == {"Qwen3-0.6B": "the safe thread count holds on long prompts", "gemma-2-2b-it": "partial"}
    assert out["holds"] == 1


def char_post(url, path, payload, timeout=120.0):
    """Fake server for M9-46: the template wraps the content; one token per character."""
    if path == "/apply-template":
        return {"prompt": "<|sys|>Cutting Knowledge<|user|>" + payload["messages"][0]["content"] + "<|eot|>"}
    return {"tokens": [ord(ch) for ch in payload["content"]]}


def test_content_start_is_the_template_prefix():
    assert L.content_start("u", post=char_post) == len("<|sys|>Cutting Knowledge<|user|>")


def test_distinct_within_refuses_a_shared_prefix_and_accepts_distinct_sources():
    pad = "x" * 2600
    shared = {"requests": [{"id": i, "prompt": "same opening " * 10 + f"{i}" + pad} for i in range(3)]}
    with pytest.raises(ValueError):
        L.prepare(shared, "u", post=char_post, distinct_within=60)
    distinct = {"requests": [{"id": i, "prompt": f"{i} opening" + pad} for i in range(3)]}
    prep = L.prepare(distinct, "u", post=char_post, distinct_within=60)
    assert prep["max_shared_after_content_start"] == 0
    assert L.prepare(shared, "u", post=char_post)["sources"]          # without the option: unchanged behaviour


def test_m9_46_sources_differ_early_and_the_old_ones_do_not():
    new = json.load(open("reports/data/nd_length_sources_distinct.json"))
    old = json.load(open("reports/data/nd_length_sources.json"))
    assert L.prepare(new, "u", post=char_post, distinct_within=60)["max_shared_after_content_start"] < 60
    with pytest.raises(ValueError):
        L.prepare(old, "u", post=char_post, distinct_within=60)
    assert sorted(r["id"] for r in new["requests"]) == sorted(r["id"] for r in old["requests"])
    for a, b in zip(new["requests"], old["requests"]):                 # same text, reordered
        assert sorted(a["prompt"].split()) == sorted(b["prompt"].split())


# M9-S57 secondary: cells that vary only at their first kept call.
def first_only_rows(session, first_odd=(), later_odd=(), second_odd=()):
    """4 reps; (T, s) in first_odd: the cell's rep-0 call differs; second_odd: rep 1; later_odd: rep 3."""
    rows, k = [], 0
    for rep in range(4):
        for T in L.LENGTHS:
            for s in range(6):
                lp = -1.0
                if rep == 0 and (T, s) in first_odd:
                    lp = -1.7
                if rep == 3 and (T, s) in later_odd:
                    lp = -1.9
                if rep == 1 and (T, s) in second_odd:
                    lp = -1.3
                rows.append({"id": f"T{T}_s{s}", "length": T, "session": session, "status": "ok", "_order": k,
                             "tokens": [{"id": 7, "logprob": lp, "top": {}}]})
                k += 1
    return rows


def test_first_only_counts_cells_whose_only_odd_call_is_their_first():
    rows = first_only_rows("P", first_odd={(480, 2), (1900, 1)}, later_odd={(2500, 4)})
    v = L.varying_cells(rows, min_len=0)["P"]
    assert v["varying"] == 3 and v["first_only"] == 2              # 480 and 1900 first-only; 2500 varies later
    lv = L.varying_cells(rows)["P"]
    assert lv["varying"] == 2 and lv["first_only"] == 1             # long cells: 1900 (first-only) and 2500


def test_a_cell_that_also_varies_later_is_not_first_only():
    both = {(1000, 3)}                                              # differs at rep 0 and again at rep 3
    v = L.varying_cells(first_only_rows("P", first_odd=both, later_odd=both), min_len=0)["P"]
    assert v["varying"] == 1 and v["first_only"] == 0


def test_a_cell_whose_second_call_differs_is_not_first_only():
    v = L.varying_cells(first_only_rows("P", second_odd={(1400, 5)}), min_len=0)["P"]
    assert v["varying"] == 1 and v["first_only"] == 0


def test_first_only_ignores_the_two_calls_set_aside():
    first = (L.LENGTHS[0], 0)                                        # 700, source 0: the session's very first call
    v = L.varying_cells(first_only_rows("P", first_odd={first}), min_len=0)["P"]
    assert v["varying"] == 0 and v["first_only"] == 0


def test_run_with_an_explicit_length_list_uses_only_those_lengths_and_b_reverses(tmp_path):
    prep = {"sources": [{"source": 0, "ids": list(range(3000))}, {"source": 1, "ids": list(range(3000))}]}
    for name, want in (("A", [1400, 480, 2500]), ("B", [2500, 480, 1400])):
        seen = []

        def caller(url, ids):
            seen.append(len(ids))
            return {"status": "ok", "tokens": []}
        L.run(prep, "u", "S" + name, name, 2, str(tmp_path / f"{name}.jsonl"), "m", "b", caller=caller,
              lengths=[1400, 480, 2500])
        assert seen == [T for _ in range(2) for T in want for _s in range(2)]
        rows = [json.loads(x) for x in open(tmp_path / f"{name}.jsonl")]
        assert {r["length"] for r in rows} == {480, 1400, 2500} and {r["rep"] for r in rows} == {0, 1}
