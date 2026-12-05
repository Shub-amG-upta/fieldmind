"""Tests for bench/nd_evalcb.py (#49): synthetic logs in llama-eval-callback's format (common/debug.cpp at 99b95488c)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench.nd_evalcb import analyse_dir, compare_runs, parse  # noqa: E402


def tensor(name, s, h=None, op="ADD", typ="f32"):
    lines = [f"common_debug_cb_eval: {name:>24} = ({typ}) {op:>10}(a{{3072, 7, 1, 1}}, b}}) = {{3072, 7, 1, 1}}",
             "    [", "        [   0.1, 0.2 ],", "    ]", f"    sum = {s}"]
    if h is not None:
        lines.append(f"    hash = {h}")
    return "\n".join(lines)


def log(tensors):
    return "llama_model_loader: noise\n" + "\n".join(tensors) + "\nllama_perf_context_print: done\n"


def run(layers, out, hashes=None):
    hashes = hashes or {}
    ts = [tensor(f"l_out-{i}", s, hashes.get(i)) for i, s in enumerate(layers)]
    ts.append(tensor("result_output", out, hashes.get("out"), op="MUL_MAT"))
    return parse(log(ts))


def test_parse_real_format_line():
    t = parse(log([tensor("l_out-12", "1.5", "00ff00ff00ff00ff")]))
    assert t == [{"name": "l_out-12", "type": "f32", "op": "ADD", "occ": 0, "sum": "1.5", "hash": "00ff00ff00ff00ff"}]


def test_identical_runs_do_not_vary():
    r = compare_runs([run(["1", "2", "3"], "9")] * 3)
    assert r["comparable"] and r["varies"] is False and r["first_diverging"] is None


def test_first_divergence_layer_and_output():
    a = run(["1", "2", "3", "4"], "9")
    b = run(["1", "2", "3.5", "4.5"], "9.5")
    r = compare_runs([a, a, b])
    assert r["varies"] is True
    assert r["first_diverging"]["name"] == "l_out-2" and r["first_diverging"]["layer"] == 2
    assert r["first_diverging"]["distinct"] == 2


def test_hash_wins_over_equal_sums():
    a = run(["1", "2"], "9", {0: "aa", 1: "bb", "out": "cc"})
    b = run(["1", "2"], "9", {0: "aa", 1: "bd", "out": "ce"})
    r = compare_runs([a, b])
    assert r["sum_only"] is False
    assert r["first_diverging"]["layer"] == 1 and r["varies"] is True


def test_sum_only_flag():
    r = compare_runs([run(["1"], "9"), run(["1"], "9")])
    assert r["sum_only"] is True


def test_occurrences_compared_separately():
    # a prompt longer than one micro-batch runs the graph twice: l_out-0 appears twice
    a = parse(log([tensor("l_out-0", "1"), tensor("l_out-0", "2"), tensor("result_output", "9")]))
    b = parse(log([tensor("l_out-0", "1"), tensor("l_out-0", "2.5"), tensor("result_output", "9")]))
    r = compare_runs([a, b])
    assert r["first_diverging"]["name"] == "l_out-0" and r["first_diverging"]["occ"] == 1
    assert r["varies"] is False


def test_quantized_tensor_without_values_is_skipped():
    q = "common_debug_cb_eval:          some_q = (q4_0)   GET_ROWS(w{1, 1, 1, 1}, ids}) = {1, 1, 1, 1}"
    a = parse(log([q, tensor("l_out-0", "1"), tensor("result_output", "9")]))
    b = parse(log([q, tensor("l_out-0", "1"), tensor("result_output", "9")]))
    r = compare_runs([a, b])
    assert r["comparable"] and r["first_diverging"] is None


def test_different_tensor_sets_not_comparable():
    r = compare_runs([run(["1", "2"], "9"), run(["1"], "9")])
    assert r["comparable"] is False


def test_analyse_dir_summary(tmp_path):
    same = log([tensor("l_out-0", "1"), tensor("l_out-1", "2"), tensor("result_output", "9")])
    diff = log([tensor("l_out-0", "1"), tensor("l_out-1", "2.2"), tensor("result_output", "9.1")])
    for rep, txt in enumerate([same, same, diff]):
        (tmp_path / f"P_p0_r{rep}.log").write_text(txt)
    for rep in range(3):
        (tmp_path / f"P_p1_r{rep}.log").write_text(same)
        (tmp_path / f"S_p0_r{rep}.log").write_text(same)
    res = analyse_dir(str(tmp_path))
    p = res["summary"]["P"]
    assert p["prompts"] == 2 and p["prompts_varying"] == 1 and p["prompts_with_any_divergence"] == 1
    assert p["first_layer_counts"] == {1: 1} and p["first_layer_min"] == 1
    assert res["summary"]["S"]["prompts_varying"] == 0
    assert set(analyse_dir(str(tmp_path), arm="S")["summary"]) == {"S"}


def test_varies_reads_the_last_output_occurrence():
    # two micro-batches: the first batch's output agrees, the last (the one that produces the reply) differs
    a = parse(log([tensor("result_output", "9"), tensor("result_output", "10")]))
    b = parse(log([tensor("result_output", "9"), tensor("result_output", "10.5")]))
    assert compare_runs([a, b])["varies"] is True
    c = parse(log([tensor("result_output", "8"), tensor("result_output", "10")]))
    assert compare_runs([a, c])["varies"] is False


def g_tensor(name, h, s=None, typ="f32"):
    """G's patched build: header, then `nd-hash <name> <hex> <bytes>`, then values and sum (non-quantized only)."""
    lines = [f"common_debug_cb_eval: {name:>24} = ({typ}) {'ADD':>10}(a{{3072, 7, 1, 1}}, b}}) = {{3072, 7, 1, 1}}",
             f"nd-hash {name} {h} 86016"]
    if s is not None:
        lines += ["    [", "    ]", f"    sum = {s}"]
    return "\n".join(lines)


def test_g_patched_format_hash_line():
    a = parse(log([g_tensor("l_out-0", "aa", "1"), g_tensor("l_out-1", "bb", "2"), g_tensor("result_output", "cc", "9")]))
    b = parse(log([g_tensor("l_out-0", "aa", "1"), g_tensor("l_out-1", "bd", "2"), g_tensor("result_output", "ce", "9")]))
    assert a[1]["hash"] == "bb" and a[1]["sum"] == "2"
    r = compare_runs([a, b])
    assert r["sum_only"] is False and r["first_diverging"]["layer"] == 1 and r["varies"] is True


def test_g_hash_for_quantized_tensor_without_sum():
    a = parse(log([g_tensor("l_out-0", "aa", typ="q8_0"), g_tensor("result_output", "cc", "9")]))
    assert a[0]["hash"] == "aa" and a[0]["sum"] is None


def test_mismatched_hash_line_raises():
    bad = log([g_tensor("l_out-0", "aa", "1").replace("nd-hash l_out-0", "nd-hash l_out-9")])
    try:
        parse(bad)
    except ValueError:
        return
    raise AssertionError("a hash line naming another tensor must raise")


from bench.nd_evalcb import s61_reading  # noqa: E402


def summ(varying, comparable=10, layers=None):
    return {"comparable": comparable, "prompts_varying": varying, "first_layer_counts": layers or {}}


def test_s61_removes():
    r = s61_reading({"P_a": summ(0), "P_b": summ(0), "PS": summ(0)})
    assert r["reading"] == "a per-layer sync removes it"


def test_s61_localised_with_layers():
    r = s61_reading({"P_a": summ(3, layers={0: 2, 5: 1}), "P_b": summ(2, layers={0: 1, 7: 1}), "PS": summ(0)})
    assert r["reading"] == "localised" and r["first_layer_min"] == 0 and r["first_layer_mode"] == 0
    assert r["first_layer_pooled"] == {0: 3, 5: 1, 7: 1} and abs(r["share_starting_in_layer_0"] - 0.6) < 1e-9


def test_s61_partial_and_boundaries():
    assert s61_reading({"P_a": summ(1), "P_b": summ(5), "PS": summ(0)})["reading"] == "partial"
    assert s61_reading({"P_a": summ(2), "P_b": summ(2), "PS": summ(0)})["reading"] == "localised"
    assert s61_reading({"P_a": summ(0), "P_b": summ(1), "PS": summ(0)})["reading"] == "partial"


def test_s61_control_and_incomplete_first():
    assert s61_reading({"P_a": summ(0), "P_b": summ(0), "PS": summ(1)})["reading"] == "control varies"
    assert s61_reading({"P_a": summ(0, comparable=9), "P_b": summ(0), "PS": summ(0)})["reading"] == "incomplete"
    assert s61_reading({"P_a": summ(0), "PS": summ(0)})["reading"] == "incomplete"
