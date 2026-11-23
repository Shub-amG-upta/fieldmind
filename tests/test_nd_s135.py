"""M9-S135 scorer (bench/nd_s135.py) on synthetic rows and log lines."""
from bench import nd_s135 as S


def rows(n_prompts, varying, reps=5, warm=2, length=10):
    """n_prompts x reps calls round-robin after `warm` warm-up calls, replies of `length` tokens; the first `varying`
    prompts change the last token's logprob (same token) on the last rep."""
    def toks(change):
        return [{"id": k, "logprob": -0.5 - (0.1 if change and k == length - 1 else 0.0)} for k in range(length)]
    out = [{"id": "w", "status": "ok", "reply": "w", "tokens": toks(True), "latency_ms": 3000} for _ in range(warm)]
    for r in range(reps):
        for p in range(n_prompts):
            out.append({"id": str(p), "status": "ok", "reply": "x", "tokens": toks(r == reps - 1 and p < varying),
                        "latency_ms": 3000})
    return out


def stats(d=20, a=20, f=0, c=0):
    v = {"D": d, "A": a, "F": f, "C": c}
    return {arm: S.arm_stats(rows(20, v[arm[0]])) for arm in S.ARMS}


def test_arm_stats_counts_varying_prompts_after_warmup():
    s = S.arm_stats(rows(20, 7))
    assert s["varying"] == 7 and s["text_varying"] == 0 and s["calls"] == 100
    assert s["share"] == round(1 - 7 / 200, 4) and s["call_share"] == round(93 / 100, 4)


def test_readings():
    assert S.read(stats(f=0, a=20))["reading"] == "the race sits in the ffn HMX matmuls"
    assert S.read(stats(f=20, a=0))["reading"] == "the race sits in the attn HMX matmuls"
    assert S.read(stats(f=0, a=0))["reading"].startswith("capping either class")
    assert S.read(stats(f=20, a=20))["reading"].startswith("it needs both")
    r = S.read(stats(f=3, a=20))   # f: 3 varying, share 0.985 (neither); a: 20 varying, share 0.90 (fails)
    assert r["class"] == {"attn": "does not fix it", "ffn": "partly"} and r["reading"].startswith("partly")


def test_validity_gates():
    assert S.read(stats(d=9))["reading"] == "no reading"       # D must vary on >= 10 prompts
    assert S.read(stats(c=2))["reading"] == "no reading"       # C must fix it
    assert S.read(stats(), threads={"D_a": False})["reading"] == "no reading"


LOG_F = "\n".join(["nd hmxsel: blk.0.ffn_gate.weight rows=300 threads=1 capped",
                   "nd hmxsel: blk.0.attn_q.weight rows=300 threads=4 uncapped",
                   "nd hmxsel: blk.0.ffn_down.weight rows=300 threads=1 capped"])


def test_sel_check_and_void_arm():
    assert S.sel_check(LOG_F, "ffn")["ok"]
    assert not S.sel_check(LOG_F, "attn")["ok"]                      # capped names do not contain the match
    assert not S.sel_check("nd hmxsel: blk.0.ffn_up.weight rows=9 threads=1 capped", "ffn")["ok"]   # nothing uncapped
    sel = {"F_a": S.sel_check(LOG_F, "ffn"), "F_b": S.sel_check("", "ffn")}
    r = S.read(stats(), sel=sel)
    assert "F_b" in r["void_arms"] and r["reading"] == "void class arm: ffn"
    assert S.threads_ok("hwinfo: threads 4, hvx 4", 4) and not S.threads_ok("hwinfo: threads 1, hvx 4", 4)


def test_sel_check_fails_when_a_matching_weight_was_left_uncapped():
    log = LOG_F + "\nnd hmxsel: blk.1.ffn_up.weight rows=300 threads=4 uncapped"
    assert not S.sel_check(log, "ffn")["ok"]


def test_sel_check_rejects_a_capped_weight_outside_the_class():
    """G 23 Nov: replacing sel_check's capped-name test with True passed every test. A capped attention weight in an ffn arm
    must make the arm fail validity (iv)."""
    log = LOG_F + "\nnd hmxsel: blk.2.attn_q.weight rows=300 threads=1 capped"
    assert not S.sel_check(log, "ffn")["ok"]
