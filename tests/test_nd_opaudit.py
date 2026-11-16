"""bench.nd_opaudit (task #6c): parsing the #6a repeat-mode output and building the operation map."""
from __future__ import annotations

from bench import nd_opaudit as A

OUT_D = """ggml_hexagon: HTP0 ...
Testing 2 devices
REPEAT MUL_MAT type_a=q4_0,type_b=f32,m=4096,n=512,k=4096,bs=[1,1],nr=[1,1] runs=10 differing_runs=3 first_diff_run=2 max_bytes_differing=812 of 8388608 : NONDETERMINISTIC
REPEAT MUL_MAT type_a=q4_0,type_b=f32,m=16,n=1,k=256,bs=[1,1],nr=[1,1] runs=10 differing_runs=0 first_diff_run=-1 max_bytes_differing=0 of 64 : identical
REPEAT ADD type=f32,ne=[10,5,4,3] runs=10 differing_runs=0 first_diff_run=-1 max_bytes_differing=0 of 2400 : identical
REPEAT SOFT_MAX type=f32,ne=[10,10,1,1] : not supported
REPEAT ROPE type=f32,ne=[128,32,2,1] : compute failed at run 4
some other line
"""
OUT_T1 = OUT_D.replace("differing_runs=3 first_diff_run=2 max_bytes_differing=812 of 8388608 : NONDETERMINISTIC",
                       "differing_runs=0 first_diff_run=-1 max_bytes_differing=0 of 8388608 : identical")


def test_parse_reads_every_repeat_line_kind_and_ignores_the_rest():
    rows = A.parse(OUT_D)
    assert [r["status"] for r in rows] == ["nondeterministic", "identical", "identical", "not supported", "failed"]
    assert rows[0]["op"] == "MUL_MAT" and rows[0]["differing_runs"] == 3 and rows[0]["max_bytes"] == 812
    assert rows[0]["vars"].startswith("type_a=q4_0") and rows[0]["vars"].endswith("nr=[1,1]")
    assert rows[4]["why"] == "compute failed at run 4"


def test_op_map_counts_cases_and_keeps_the_worst_case():
    m = A.op_map(A.parse(OUT_D))
    assert m["MUL_MAT"]["cases_run"] == 2 and m["MUL_MAT"]["nondeterministic"] == 1
    assert m["MUL_MAT"]["worst"]["differing_runs"] == 3 and "m=4096" in m["MUL_MAT"]["worst"]["vars"]
    assert m["ADD"]["nondeterministic"] == 0 and m["ADD"]["worst"] is None
    assert m["SOFT_MAX"]["cases_run"] == 0 and m["SOFT_MAX"]["not_supported"] == 1
    assert m["ROPE"]["failed"] == 1 and m["ROPE"]["cases_run"] == 0


def test_summary_separates_the_thread_settings_and_needs_every_arm_of_a_setting():
    s = A.summarise({"D_a": A.parse(OUT_D), "D_b": A.parse(OUT_D), "T1_a": A.parse(OUT_T1), "T1_b": A.parse(OUT_T1)})
    assert s["nondeterministic_in_every_arm"] == {"D": ["MUL_MAT"], "T1": []}
    s2 = A.summarise({"D_a": A.parse(OUT_D), "D_b": A.parse(OUT_T1)})
    assert s2["nondeterministic_in_every_arm"]["D"] == [] and s2["nondeterministic_in_any_arm"]["D"] == ["MUL_MAT"]
    assert s["cases_run"]["D_a"] == 3


def test_restrict_keeps_cases_in_every_arm_and_drops_the_earlier_ones(tmp_path):
    extra = "REPEAT MUL_MAT type_a=q4_0,type_b=f32,m=4096,n=512,k=14336,bs=[1,1],nr=[1,1] runs=10 differing_runs=2 first_diff_run=5 max_bytes_differing=64 of 8388608 : NONDETERMINISTIC\n"
    arms = {"D_a": A.parse(OUT_D + extra), "D_b": A.parse(OUT_D + extra), "T1_a": A.parse(OUT_T1 + extra), "T1_b": A.parse(OUT_T1)}
    common = A.restrict(arms)
    assert all(len(rows) == 5 for rows in common.values())                       # the k=14336 case is not in T1_b
    old = {(r["op"], r["vars"]) for r in A.parse(OUT_D)}
    arms4 = {a: A.parse((OUT_D if a[0] == "D" else OUT_T1) + extra) for a in ("D_a", "D_b", "T1_a", "T1_b")}
    new = A.restrict(arms4, old)
    assert [r["vars"] for r in new["D_a"]] == [A.parse(extra)[0]["vars"]]
    s = A.summarise(new)
    assert s["nondeterministic_in_every_arm"]["D"] == ["MUL_MAT"] and s["cases_run"]["D_a"] == 1
    # the CLI path: the old file's cases are dropped, the new one kept
    for a in arms4:
        (tmp_path / f"{a}.txt").write_text((OUT_D if a[0] == "D" else OUT_T1) + extra)
    (tmp_path / "old").mkdir(); (tmp_path / "old" / "D_a.txt").write_text(OUT_D)
    import contextlib, io, json
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        A.main(["summarise", *[str(tmp_path / f"{a}.txt") for a in arms4], "--exclude-cases-in", str(tmp_path / "old" / "D_a.txt")])
    assert json.loads(buf.getvalue())["cases_run"] == {"D_a": 1, "D_b": 1, "T1_a": 1, "T1_b": 1}


def _row(vars_, runs, k):
    status = "nondeterministic" if k else "identical"
    return {"op": "MUL_MAT", "vars": vars_, "runs": runs, "differing_runs": k, "status": status}


def test_odd_runs_counts_the_minority_even_when_run_one_is_the_odd_one():
    assert A.odd_runs(_row("x", 10, 1)) == 1 and A.odd_runs(_row("x", 10, 9)) == 1 and A.odd_runs(_row("x", 250, 0)) == 0
    assert A.odd_runs(_row("x", 250, 3)) == 3


def test_case_rates_pool_the_arms_and_read_each_case():
    arms = {"D_a": [_row("rep", 250, 3), _row("rare", 250, 1), _row("both", 250, 2), _row("mid", 250, 2), _row("first", 250, 249)],
            "D_b": [_row("rep", 250, 4), _row("rare", 250, 0), _row("both", 250, 2), _row("mid", 250, 2), _row("first", 250, 0)],
            "T1_a": [_row("rep", 250, 0), _row("rare", 250, 0), _row("both", 250, 2), _row("mid", 250, 0), _row("first", 250, 0)],
            "T1_b": [_row("rep", 250, 0), _row("rare", 250, 0), _row("both", 250, 1), _row("mid", 250, 0), _row("first", 250, 0)]}
    r = A.case_rates(arms)
    assert r["MUL_MAT rep"]["odd_D"] == 7 and r["MUL_MAT rep"]["runs_D"] == 500 and r["MUL_MAT rep"]["odd_T1"] == 0
    assert r["MUL_MAT rep"]["reading"] == "reproducible at default threads" and r["MUL_MAT rep"]["p_one_sided"] < 0.01
    assert r["MUL_MAT rare"]["reading"] == "very rare"
    assert r["MUL_MAT both"]["reading"] == "varies at 1 thread too"
    assert r["MUL_MAT mid"]["reading"] == "undetermined"                         # 4 at D, 0 at 1 thread
    assert r["MUL_MAT first"]["odd_D"] == 1 and r["MUL_MAT first"]["reading"] == "very rare"   # run 1 was the odd one
    # Fisher by hand for 'rep': P(X >= 7) with 7 odd among 1000 runs, 500 at D: C(500,7) C(500,0) / C(1000,7)
    from math import comb
    assert abs(r["MUL_MAT rep"]["p_one_sided"] - round(comb(500, 7) / comb(1000, 7), 6)) < 1e-9


def test_reproducible_needs_one_sided_p_below_0_01_which_at_500_runs_a_side_is_7_odd_runs():
    def arms(d):
        return {"D_a": [_row("c", 250, d // 2)], "D_b": [_row("c", 250, d - d // 2)],
                "T1_a": [_row("c", 250, 0)], "T1_b": [_row("c", 250, 0)]}
    assert A.case_rates(arms(6))["MUL_MAT c"]["reading"] == "undetermined"          # p about 0.016
    assert A.case_rates(arms(7))["MUL_MAT c"]["reading"] == "reproducible at default threads"   # p about 0.008


# M9-S49 (#24): the per-board reading over the MUL_MAT_CHAIN cases.
def _chain(n, dep=1, depth=2):
    return f"type_w=q4_0,n={n},k0=3072,m1=8192,m2=3072,depth={depth},dep={dep}"


def _crow(n, k, runs=250):
    return {"op": "MUL_MAT_CHAIN", "vars": _chain(n), "runs": runs, "differing_runs": k,
            "status": "nondeterministic" if k else "identical"}


def _chain_arms(d_a, d_b, t_a=None, t_b=None):
    """d_a etc. map n -> differing runs in that arm (missing n: 0)."""
    ns = (4, 5, 8, 64, 512)
    mk = lambda m: [_crow(n, (m or {}).get(n, 0)) for n in ns]
    return {"D_a": mk(d_a), "T1_a": mk(t_a), "T1_b": mk(t_b), "D_b": mk(d_b)}


def test_chain_reading_one_when_an_hmx_case_is_reproducible():
    r = A.chain_reading(A.case_rates(_chain_arms({64: 4}, {64: 3})))
    assert r["reading"] == "1 a short chain reproduces it" and r["flags"] == []
    assert r["hmx_cases"] == 4 and r["hmx_pooled"]["odd_D"] == 7 and r["hmx_pooled"]["runs_D"] == 2000


def test_chain_reading_two_only_with_zero_odd_runs_at_default():
    assert A.chain_reading(A.case_rates(_chain_arms({}, {})))["reading"] == "2 not in a short chain"
    assert A.chain_reading(A.case_rates(_chain_arms({512: 1}, {})))["reading"] == "3 rare in a short chain"


def test_chain_reading_n4_is_the_control_not_a_reproduction_and_is_flagged():
    r = A.chain_reading(A.case_rates(_chain_arms({4: 4}, {4: 4})))
    assert r["reading"] == "3 rare in a short chain"          # 8 odd at n = 4 alone never gives reading 1
    assert len(r["flags"]) == 1 and "n = 4 control" in r["flags"][0]
    assert r["hmx_pooled"]["odd_D"] == 0                       # the control is kept out of the HMX pool


def test_chain_reading_flags_one_thread_variation_and_reports_incomplete():
    r = A.chain_reading(A.case_rates(_chain_arms({8: 2}, {8: 2}, {8: 2}, {8: 1})))
    assert any("varies at 1 thread too" in f for f in r["flags"])
    assert A.chain_reading(A.case_rates(_chain_arms({}, {})), complete=False)["reading"] == "incomplete"


def test_chain_cli_reads_group_end(tmp_path):
    import io, contextlib, json
    line = "REPEAT MUL_MAT_CHAIN {v} runs=250 differing_runs={k} first_diff_run=-1 max_bytes_differing=0 of 98304 : {s}\n"
    for arm in ("D_a", "T1_a", "T1_b", "D_b"):
        body = "".join(line.format(v=_chain(n), k=0, s="identical") for n in (4, 5, 8, 64, 512))
        rc = "1" if arm == "D_b" else "0"
        (tmp_path / f"{arm}.txt").write_text(body + f"GROUP_END rc={rc}\n")
    files = [str(tmp_path / f"{a}.txt") for a in ("D_a", "T1_a", "T1_b", "D_b")]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        A.main(["chain", *files])
    assert json.loads(buf.getvalue())["reading"] == "incomplete"
    (tmp_path / "D_b.txt").write_text((tmp_path / "D_b.txt").read_text().replace("rc=1", "rc=0"))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        A.main(["chain", *files])
    assert json.loads(buf.getvalue())["reading"] == "2 not in a short chain"
