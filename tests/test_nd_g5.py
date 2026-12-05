"""M9-G5 scorer (bench.nd_g5): outcome tests on synthetic rows and lane logs."""
from __future__ import annotations

from bench import nd_g5

LANE = "hwinfo: threads 4, hvx 4, hmx 1, vtcm 8 MB\nHTP0 model buffer size =   788.41 MiB\noffloaded 17/17 layers\n"
CAP = LANE + "nd hmxcap: HMX matmuls use 1 HVX threads (session 4, ND_HMX_NHVX=1)\n"


def rows(n=300, odd_at=(), failed_at=()):
    out = []
    for i in range(n):
        pid = f"p{i % 12}"
        r = {"id": pid, "call": i, "status": "ok", "latency_ms": 1700.0, "tokens": [{"id": hash(pid) % 1000, "logprob": -0.1}]}
        if i in odd_at:
            r["tokens"] = [{"id": 7, "logprob": -0.2}]
        if i in failed_at:
            r |= {"status": "error", "tokens": []}
        out.append(r)
    return out


def run(lanes=None, **over):
    r = {a: rows() for a in nd_g5.ARMS}
    r.update(over)
    ln = {a: CAP if a.startswith("C") else LANE for a in nd_g5.ARMS}
    ln.update(lanes or {})
    return nd_g5.read(r, ln)


def test_all_repeat():
    r = run()
    assert r["reading"] == "hot, back to back: the cap repeats; the default repeats" and r["cap_upper_95_per_call"] == round(3 / 596, 6)


def test_default_varies_more():
    odd = tuple(range(20, 300, 13))   # 22 odd calls per default arm, spread over the prompts (about 2 of 25 each)
    r = run(D_a=rows(odd_at=odd), D_b=rows(odd_at=odd))
    assert r["default"]["odd"] == 44 and r["reading"] == "hot, back to back: the cap repeats; the default varies more than the cap"


def test_few_default_odd_not_called_a_difference():
    r = run(D_a=rows(odd_at=(50,)))
    assert r["reading"] == "hot, back to back: the cap repeats; the default varies, not shown to differ from the cap"


def test_one_odd_cap_call_is_reported():
    assert run(C_b=rows(odd_at=(100,)))["reading"].startswith("hot, back to back: the cap varies")


def test_missing_cap_line_is_invalid():
    r = run(lanes={"C_a": LANE})
    assert r["validity"]["lanes"] is False and r["reading"].startswith("no reading")


def test_cap_line_in_a_default_arm_is_invalid():
    assert run(lanes={"D_b": CAP})["validity"]["lanes"] is False


def test_partial_offload_is_invalid():
    assert run(lanes={"D_a": LANE.replace("17/17", "16/17")})["validity"]["lanes"] is False


def test_wrong_thread_count_is_invalid():
    assert run(lanes={"C_b": CAP.replace("threads 4,", "threads 1,")})["validity"]["lanes"] is False


def test_short_arm_is_invalid():
    assert run(C_a=rows(299))["validity"]["complete"] is False


def test_failures_are_invalid():
    assert run(D_b=rows(failed_at=range(20)))["validity"]["answered"] is False


def test_layer_count_is_the_models_own():
    from bench.nd_g5 import lane_ok
    lane = ("ggml-hex: HTP0 hwinfo: threads 4, hvx 4\nload_tensors: offloaded 29/29 layers to GPU\n"
            "load_tensors:         HTP0 model buffer size =  1911.90 MiB\n")
    assert lane_ok("D_a", lane)["all_layers_on_npu"] is False          # default is the 1B's 17
    assert lane_ok("D_a", lane, 29)["all_layers_on_npu"] is True
    assert lane_ok("D_a", lane.replace("29/29", "28/29"), 29)["all_layers_on_npu"] is False


def test_thread_count_is_the_chips_own():
    """M9-G5d: the 8 Elite runs six HVX threads; the check must follow the argument, default 4 (G5, G5b, G5c unchanged)."""
    from bench.nd_g5 import lane_ok
    elite = ("ggml-hex: HTP0 hwinfo: threads 6, hvx 6\nload_tensors: offloaded 29/29 layers to GPU\n"
             "load_tensors:         HTP0 model buffer size =  1911.90 MiB\n")
    assert lane_ok("D_a", elite, 29)["threads"] is False
    assert lane_ok("D_a", elite, 29, 6)["threads"] is True
    assert lane_ok("D_a", elite.replace("threads 6,", "threads 4,"), 29, 6)["threads"] is False
