"""M9-S163 scorer: outcomes of read(), not the formula."""
from bench import nd_s163 as s


def st(v, share=1.0):
    return {"varying": v, "share": share}


def base(**kw):
    d = {"D_a": st(20, .4), "D_b": st(20, .4), "C_a": st(0), "C_b": st(0),
         "P1_a": st(20, .4), "P1_b": st(20, .4), "P2_a": st(20, .4), "P2_b": st(20, .4)}
    d.update(kw)
    return d


def test_neither_mask_fixes():
    r = s.read(base())
    assert r["class"] == {"P1": "does not fix it", "P2": "does not fix it"}
    assert r["reading"].startswith("P1 does not fix it; P2 does not fix it")


def test_one_mask_fixes_is_core_class_matters():
    r = s.read(base(P2_a=st(0), P2_b=st(1)))
    assert r["class"]["P2"] == "pinning fixes it" and r["reading"].startswith("the core class matters")


def test_edge_of_fixes_it_is_one_prompt():
    assert s.read(base(P2_a=st(1), P2_b=st(1)))["class"]["P2"] == "pinning fixes it"
    assert s.read(base(P2_a=st(2, .97), P2_b=st(1)))["class"]["P2"] == "partly"


def test_no_reading_when_default_does_not_vary_or_cap_fails():
    assert s.read(base(D_a=st(9)))["reading"] == "no reading"
    assert s.read(base(C_b=st(2)))["reading"] == "no reading"
    assert s.read(base(), threads={"D_a": False})["reading"] == "no reading"


def test_thread_outside_mask_voids_the_arm():
    r = s.read(base(P2_a=st(0), P2_b=st(0)), masks={"P2_a": False, "P2_b": True})
    assert r["class"]["P2"] == "void" and "P2_a" in r["void_arms"]


def test_mask_ok_reads_core_lists():
    assert s.mask_ok(["2-4", "3", "2,4"], "P2")
    assert not s.mask_ok(["2-4", "0-7"], "P2")
    assert not s.mask_ok(["0-1"], "P2") and s.mask_ok(["0-1"], "P1")
    assert not s.mask_ok([], "P1")


def test_mask_edges_are_exactly_the_registered_cores():
    assert s.mask_ok(["2"], "P2") and s.mask_ok(["4"], "P2") and not s.mask_ok(["1"], "P2") and not s.mask_ok(["5"], "P2")
    assert s.mask_ok(["0"], "P1") and s.mask_ok(["1"], "P1") and not s.mask_ok(["2"], "P1")


def test_share_threshold_is_095_not_lower():
    assert s.read(base(P1_a=st(5, .90), P1_b=st(5, .94)))["class"]["P1"] == "does not fix it"
    assert s.read(base(P1_a=st(5, .96), P1_b=st(5, .94)))["class"]["P1"] == "partly"
