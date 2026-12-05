"""M9-S207 scorer (bench/nd_s207.py): levels, the 'after 16 tokens' count, and the near-tie test on synthetic rows."""
from bench import nd_s207 as S


def tk(i, g=5.0):
    return {"id": i, "logprob": -0.01, "top": {i: -0.01, 999: -0.01 - g}}


def rows(n_vary, at=40, g=0.05):
    out = []
    for rep in range(S.REPS):
        for p in range(S.N_PROMPTS):
            ids = [tk(k) for k in range(60)]
            if p < n_vary:
                ids[at] = tk(7, g) if rep == 0 else tk(8, g)      # rep 0 differs from the rest at token `at`, near-tie there
            out.append({"id": f"p{p}", "status": "ok", "tokens": ids})
    return out


def test_long_answers_vary_cap_holds_and_late_divergence_counted():
    out = S.score({"D_a": rows(5), "D_b": rows(4), "C_a": rows(0), "C_b": rows(1)})
    assert out["R1"] == "long answers vary and the cap holds"
    assert out["arms"]["D_a"]["varying_only_after_16"] == 5 and out["arms"]["D_a"]["first_divergence_tokens"] == [40] * 5
    assert out["R2"]["reading"] == "divergence starts at near-ties"


def test_cap_fails_and_no_near_tie():
    out = S.score({"D_a": rows(5, g=5.0), "D_b": rows(4, g=5.0), "C_a": rows(3), "C_b": rows(3)})
    assert out["R1"] == "long answers vary and the cap does not hold" and out["R2"]["reading"] == "no near-tie signal"


def test_no_variation_and_invalid():
    assert S.score({a: rows(0) for a in S.ARMS})["R1"] == "no reading: the default did not vary"
    r = {a: rows(0) for a in S.ARMS}; r["C_b"] = r["C_b"][:100]
    assert S.score(r)["reading"] == "no reading: invalid"


def test_early_divergence_is_not_late():
    out = S.score({"D_a": rows(5, at=3), "D_b": rows(4, at=3), "C_a": rows(0), "C_b": rows(0)})
    assert out["arms"]["D_a"]["varying_only_after_16"] == 0


def test_divergence_at_token_10_is_early_and_extra_rows_are_invalid():
    out = S.score({"D_a": rows(5, at=10), "D_b": rows(4, at=10), "C_a": rows(0), "C_b": rows(0)})
    assert out["arms"]["D_a"]["varying_only_after_16"] == 0
    r = {a: rows(0) for a in S.ARMS}; r["D_a"] = r["D_a"] + r["D_a"][:10]
    assert S.score(r)["reading"] == "no reading: invalid"


def test_null_top_logprobs_do_not_crash_and_are_counted():
    r = {a: rows(0) for a in S.ARMS}
    r["D_a"] = rows(5); r["D_b"] = rows(4)
    r["D_a"][0]["tokens"][1]["top"] = {1: None, 2: None}
    out = S.score(r)
    assert out["arms"]["D_a"]["tokens_with_null_top"] == 1 and out["R1"] == "long answers vary and the cap holds"
