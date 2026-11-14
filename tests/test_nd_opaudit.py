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
