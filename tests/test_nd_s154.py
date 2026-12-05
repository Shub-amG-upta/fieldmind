"""M9-S154 scorer (bench/nd_s154.py) on synthetic rows."""
from bench import nd_s154 as S

FAMILY = {f"A{i}": "agent" for i in range(20)} | {f"T{i}": "tep" for i in range(20)}


def tok(v):
    return [{"id": 1, "logprob": v}]


def arm(dirty_agent: int, dirty_tep: int, reps: int = 5, base: float = -0.5):
    """reps x 40 prompts after 2 warm-up rows; on every rep after the first, the first `dirty_*` prompts of each family get a
    record that differs from the reference (a per-call unique value, as a corruption)."""
    rows = [{"id": "A0", "status": "ok", "tokens": tok(9.9)}, {"id": "A0", "status": "ok", "tokens": tok(9.8)}]
    n = 0
    for rep in range(reps):
        for i in range(20):
            for fam, dirty in (("A", dirty_agent), ("T", dirty_tep)):
                bad = rep > 0 and i < dirty
                n += 1
                rows.append({"id": f"{fam}{i}", "status": "ok", "tokens": tok(base - 0.001 * n if bad else base - 0.01 * i)})
    return rows


def rows_for(d512=(20, 0), d1024=(20, 0), c=(0, 0)):
    return {"D512_a": arm(*d512), "D512_b": arm(*d512), "D1024_a": arm(*d1024), "D1024_b": arm(*d1024),
            "C512_a": arm(*c, reps=2), "C512_b": arm(*c, reps=2), "C1024_a": arm(*c, reps=2), "C1024_b": arm(*c, reps=2)}


def test_content_and_microbatch_readings():
    r = S.read(rows_for(d512=(20, 0), d1024=(20, 0)), FAMILY)
    assert r["R1"] == "agent content is more exposed at equal length and pacing"
    assert r["R2"] == "no micro-batch effect"
    r = S.read(rows_for(d512=(20, 18), d1024=(20, 18)), FAMILY)        # TEP as dirty as agent: no content effect
    assert r["R1"] == "no content effect at equal length and pacing"
    r = S.read(rows_for(d512=(20, 0), d1024=(2, 0)), FAMILY)            # agent cleaner at 1024
    assert r["R2"].startswith("the micro-batch size changes the exposure (agent prompts cleaner")


def test_counts_and_reference():
    rr = rows_for()
    ref, worst = S.reference(rr["C512_a"], rr["C512_b"])
    assert worst == 0 and len(ref) == 40
    c = S.counts(rr["D512_a"], ref, FAMILY)
    # 5 reps x 20 agent prompts = 100 calls; rep 0 clean, reps 1-4 all dirty -> 20 clean
    assert c["agent"] == {"clean": 20, "calls": 100} and c["tep"] == {"clean": 100, "calls": 100}


def test_validity_gates():
    assert S.read(rows_for(d512=(9, 0)), FAMILY)["reading"] == "no reading"          # < 10 agent prompts varying
    assert S.read(rows_for(c=(2, 0)), FAMILY)["reading"] == "no reading"             # reference varies on 2 prompts
    ubs = {a: (1024 if "1024" in a else 512) for a in S.ARMS}
    assert S.read(rows_for(), FAMILY, ubs=ubs | {"D512_a": 1024})["reading"] == "no reading"
    r = S.read(rows_for(), FAMILY, ubs=ubs | {"D1024_b": 512})
    assert r["R2"].startswith("void") and "D1024_b" in r["void_arms"]
    assert S.ub_of("llama_context: n_ubatch      = 1024\n") == 1024 and S.ub_of("nothing") is None


def test_alpha_boundary():
    """R1 uses p < 0.01 (one-sided Fisher). TEP dirty on 17 of 20 prompts: p = 0.0043 (effect); on 18: p = 0.039 (none)."""
    assert S.read(rows_for(d512=(20, 17), d1024=(20, 17)), FAMILY)["R1"] == "agent content is more exposed at equal length and pacing"
    assert S.read(rows_for(d512=(20, 18), d1024=(20, 18)), FAMILY)["R1"] == "no content effect at equal length and pacing"
