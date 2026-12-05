"""M9-S190 (a) scorer (bench/nd_s190.score): readings on synthetic arms."""
from bench import nd_s190 as S


def row(pid, lp, t0=0.0, t1=1.0, ok=True):
    return {"id": pid, "status": "ok" if ok else "error", "tokens": [{"id": 1, "logprob": lp}] if ok else None,
            "sent_at": t0, "received_at": t1}


def arm(changed_prompts=(), start=0.0, step=1.0, shift=0.0):
    out = []
    for i in range(100):
        pid = i % 20
        lp = -0.5 - (0.001 * (i + 1) if pid in changed_prompts and i >= S.SKIP else 0.0)
        t0 = start + shift + i * step
        out.append(row(pid, lp, t0, t0 + step * 0.9))
    return out


def files(p2a=(), p2b=(), overlap=True, p1b=None):
    sh = 0.0 if overlap else 1000.0
    return {"P1_a": arm(), "P1_b": p1b if p1b is not None else arm(),
            "P2_a_1": arm(p2a), "P2_a_2": arm(p2a, shift=0.1 + sh),
            "P2_b_1": arm(p2b), "P2_b_2": arm(p2b, shift=0.1 + sh)}


def test_varies_when_both_p2_arms_have_three_changed_prompts():
    assert S.score(files(p2a=(1, 2, 3), p2b=(4, 5, 6)))["reading"] == "varies under two processes"


def test_repeats_when_both_p2_arms_at_most_one():
    assert S.score(files(p2a=(1,), p2b=()))["reading"] == "repeats under two processes"


def test_partly_in_between():
    assert S.score(files(p2a=(1, 2), p2b=(1, 2, 3)))["reading"] == "partly"
    assert S.score(files(p2a=(1, 2, 3), p2b=(1,)))["reading"] == "partly"


def test_no_overlap_is_no_reading():
    r = S.score(files(p2a=(1, 2, 3), p2b=(4, 5, 6), overlap=False))
    assert r["reading"] == "no reading: no overlap" and r["arms"]["P2_a"]["overlap"] == 0.0


def test_p1_arms_must_agree():
    r = S.score(files(p1b=arm(changed_prompts=(7,))))
    assert r["reading"].startswith("no reading: invalid") and "P1_arms_agree" in r["reading"]


def test_incomplete_or_failed_is_invalid():
    f = files(); f["P2_b_2"] = f["P2_b_2"][:50]
    assert "complete" in S.score(f)["reading"]
    f = files(); f["P2_a_1"] = [row(r["id"], 0, ok=False) if i < 10 else r for i, r in enumerate(f["P2_a_1"])]
    assert "answered" in S.score(f)["reading"]


def test_placement_checks():
    assert S.placement_ok("gpu", "offloaded 29/29 layers to GPU\n - MTL0 : Apple M5")
    assert not S.placement_ok("gpu", "offloaded 20/29 layers to GPU MTL0")
    assert S.placement_ok("cpu", "offloaded 0/29 layers to GPU")
    assert not S.placement_ok("cpu", "offloaded 29/29 layers to GPU")
