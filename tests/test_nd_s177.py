"""M9-S177 scorer (bench/nd_s177.py) on synthetic rows and lane logs; outcomes of score(), not formulas."""
import random

from bench import nd_s177 as S

HEAD = {"C": "ND_STALE=1 ND_STALE_SELFTEST=(unset) bits=16384", "T": "ND_STALE=1 ND_STALE_SELFTEST=1 bits=49152",
        "D": "ND_STALE=(unset) ND_STALE_SELFTEST=(unset) bits=0", "S0": "ND_STALE=1 ND_STALE_SELFTEST=(unset) bits=16384",
        "S60": "ND_STALE=1 ND_STALE_SELFTEST=(unset) bits=16384"}


def row(pid, lp):
    return {"id": pid, "status": "ok", "tokens": [{"id": 1, "logprob": lp}], "reply": "r%s" % lp, "latency_ms": 3000}


def arm(cls, n, p_change, p_event_changed, p_event_unchanged, elems=300, tiles=1, rnd=None, selftest=False, line_bits=None):
    """n calls over 20 prompts; changed calls get a unique record; stale events drawn per call; cumulative counter lines."""
    rnd = rnd or random.Random(1)
    rows, log = [], ["hwinfo: threads 4", "nd pipe: ND_NOPIPE=1 (pipeline forced off)", "nd stale: " + HEAD[cls],
                     "nd line: ND_LINE=%s bits=%d (..)" % ("out" if cls == "S60" else "(unset)", 256 if cls == "S60" else 0)]
    tot = {k: 0 for k in S.KEYS}
    if selftest:
        tot["stale_elems"] += 1; tot["stale_tiles"] += 1
    for i in range(n):
        pid = str(i % 20)
        ch = rnd.random() < p_change
        rows.append(row(pid, -0.5 - 0.001 * (i + 1) if ch else -0.5))
        log.append("I slot launch_slot_: id 0 | task %d | processing task, is_child = 0" % i)
        tot["chunks"] += 7
        if selftest and i == 0:
            log.append(_ctr(tot, "80000000"))
        if rnd.random() < (p_event_changed if ch else p_event_unchanged):
            tot["stale_chunks"] += 1; tot["stale_elems"] += elems; tot["stale_tiles"] += tiles
            log.append(_ctr(tot, "80010002"))
        log.append("I slot      release: id 0 | task %d | stop processing" % i)
    return rows, "\n".join(log) + "\n"


def _ctr(t, first):
    return ("nd stale: chunks %d stale_chunks %d stale_elems %d stale_tiles %d pass2_elems %d skipped %d first %s 3c003c00 3c003c01"
            % (t["chunks"], t["stale_chunks"], t["stale_elems"], t["stale_tiles"], t["pass2_elems"], t["skipped"], first))


def run(s0=(0.3, 0.9, 0.05), d_change=0.3, s60=(0.15, 0.9, 0.01), fix_event=0.0, selftest=True, elems=300, seed=1):
    rnd = random.Random(seed); rows, lanes = {}, {}
    spec = {"C": (100, 0.0, 0.0, fix_event), "T": (20, 0.3, 0.0, 0.0), "D": (160, d_change, 0.0, 0.0), "S0": (160,) + s0, "S60": (160,) + s60}
    for a in S.ARMS:
        c = S.cls_of(a); n, pc, pe1, pe0 = spec[c]
        rows[a], lanes[a] = arm(c, n, pc, pe1, pe0, elems=elems, rnd=rnd, selftest=(selftest and c == "T"))
    return rows, lanes


def test_stale_read_partial_landing_and_wait_reduces_it():
    r = S.score(*run())
    assert all(r["validity"].values())
    assert r["perturbation"]["reading"] == "not moved"
    assert r["reading1_link"]["reading"] == "the race is a stale read at the output copy"
    assert r["reading2_shape"]["reading"] == "partial landing"
    assert r["reading3_wait"]["reading"] == "the wait reduces stale reads" and r["registered"] is True


def test_whole_tiles_and_mixed_edges():
    assert S.score(*run(elems=1024))["reading2_shape"]["reading"] == "whole tiles"
    assert S.score(*run(elems=921))["reading2_shape"]["reading"] == "mixed"
    assert S.score(*run(elems=922))["reading2_shape"]["reading"] == "whole tiles"
    assert S.score(*run(elems=511))["reading2_shape"]["reading"] == "partial landing"
    assert S.score(*run(elems=512))["reading2_shape"]["reading"] == "mixed"


def test_not_visible_when_changed_calls_have_no_event():
    r = S.score(*run(s0=(0.3, 0.0, 0.0)))
    assert r["reading1_link"]["reading"] == "not visible at the output copy"


def test_partly_when_link_share_below_half():
    r = S.score(*run(s0=(0.3, 0.3, 0.02)))
    assert r["reading1_link"]["reading"] == "partly"


def test_detector_that_removes_the_race_is_post_hoc_only():
    r = S.score(*run(s0=(0.05, 0.9, 0.05), d_change=0.4))
    assert r["perturbation"]["reading"] == "the detector moves the race" and r["registered"] is False
    assert r["reading"].startswith("post hoc only: ")


def test_too_few_changed_calls():
    r = S.score(*run(s0=(0.025, 0.9, 0.05), d_change=0.03, seed=2))   # valid (race present) but 9 changed S0 calls
    assert all(r["validity"].values()) and r["reading1_link"]["changed"] < 10
    assert r["reading1_link"]["reading"] == "no reading: too few changed calls"


def test_validity_selftest_and_fix_arms():
    assert not S.score(*run(selftest=False))["validity"]["V1_selftest_seen"]
    r = S.score(*run(fix_event=0.05))
    assert not r["validity"]["V2_fix_reads_zero"] and r["reading"].startswith("no reading: invalid")


def test_flags_need_the_registered_bits_and_sync_loop():
    rows, lanes = run()
    assert S.flags_ok(lanes["S60_a"], "S60_a") and S.flags_ok(lanes["T_a"], "T_a")
    assert not S.flags_ok(lanes["S0_a"].replace("forced off", "as solved"), "S0_a")
    assert not S.flags_ok(lanes["D_a"], "S0_a")                     # detector off where it must be on
    assert not S.flags_ok(lanes["S0_a"], "S60_a")                   # no 256 line bit where the wait must be on
    assert not S.flags_ok(lanes["S0_a"].replace("threads 4", "threads 1"), "S0_a")


def test_per_call_attribution_uses_differences():
    lane = "\n".join(["nd stale: chunks 5 stale_chunks 0 stale_elems 0 stale_tiles 0 pass2_elems 0 skipped 0 first 00000000 00000000 00000000",
                      "processing task, is_child", "nd stale: chunks 9 stale_chunks 1 stale_elems 40 stale_tiles 2 pass2_elems 3 skipped 0 first 80010002 00000001 00000002",
                      "processing task, is_child",
                      "processing task, is_child", "nd stale: chunks 20 stale_chunks 2 stale_elems 50 stale_tiles 3 pass2_elems 3 skipped 0 first 80010002 00000001 00000002"])
    c = S.per_call(lane)
    assert [x["stale_elems"] for x in c] == [40, 0, 10] and [x["stale_tiles"] for x in c] == [2, 0, 1] and c[0]["pass2_elems"] == 3


def test_miscounted_lane_log_is_invalid():
    rows, lanes = run()
    lanes["S0_a"] = lanes["S0_a"].replace("processing task, is_child = 0", "x", 1)
    assert not S.score(rows, lanes)["validity"]["V5_calls_attributed"]


def test_lower_but_not_halved_share_is_not_moved():
    # S0 clearly lower than D (p < 0.05) but above half of D's share: the registered rule needs both, so "not moved"
    r = S.score(*run(s0=(0.3, 0.9, 0.05), d_change=0.45))
    p = r["perturbation"]
    assert p["p_one_sided"] < 0.05 and p["S0"][0] / p["S0"][1] > 0.5 * p["D"][0] / p["D"][1]
    assert p["reading"] == "not moved"


def test_race_present_needs_three_varying_prompts():
    rows, lanes = run()
    def only(prompts):
        out = []
        for i, r in enumerate(rows["D_a"]):
            out.append(row(r["id"], -0.5 - 0.001 * (i + 1) if (r["id"] in prompts and i % 40 == int(r["id"])) else -0.5))
        return out
    rows["D_a"] = only({"0", "1"})
    assert not S.score(rows, lanes)["validity"]["V3_race_present"]
    rows["D_a"] = only({"0", "1", "2"})
    assert S.score(rows, lanes)["validity"]["V3_race_present"]


def test_thread_count_is_per_chip():
    rows, lanes = run()
    six = {a: l.replace("hwinfo: threads 4", "hwinfo: threads 6") for a, l in lanes.items()}
    assert S.score(rows, lanes)["validity"]["V4_flags"]                 # 8 Gen 3 default: 4 threads
    assert not S.score(rows, six)["validity"]["V4_flags"]               # 6 threads where 4 are registered
    assert S.score(rows, six, threads=6)["validity"]["V4_flags"]        # 8 Elite default: 6 threads
