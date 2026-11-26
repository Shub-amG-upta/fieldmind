"""M9-S189 amendment A: check_log accepts the pin's `threads 6,` and the rewrite's `threads 8, hvx 6`, nothing else."""
from bench.nd_rewrite_screen import check_log

SHA = "1f17b366a517663e89552b92fc48cb97699cc0ac"
BASE = ("build 12741 (1f17b366a)\nHTP0 model buffer size = 1911.90 MiB\noffloaded 29/29 layers\n"
        "n_slots = 1, n_ctx_slot = 4096,\n")


def test_pin_line_ok():
    assert check_log(BASE + "hwinfo: threads 6, x\n", SHA)


def test_rewrite_line_ok():
    assert check_log(BASE + "hwinfo: threads 8, hvx 6\n", SHA)


def test_other_hvx_or_threads_rejected():
    assert not check_log(BASE + "hwinfo: threads 8, hvx 5\n", SHA)
    assert not check_log(BASE + "hwinfo: threads 4, x\n", SHA)
    assert not check_log(BASE + "hwinfo: threads 8, hvx 60\n", SHA)


def test_cap_and_slots_still_checked():
    assert not check_log(BASE + "hwinfo: threads 8, hvx 6\nnd hmxcap: HMX matmuls use 1\n", SHA)
    assert not check_log(BASE.replace("n_slots = 1", "n_slots = 2") + "hwinfo: threads 8, hvx 6\n", SHA)


def test_threads_parameter_for_the_sm8650():
    assert check_log(BASE + "hwinfo: threads 4, x\n", SHA, 4)
    assert check_log(BASE + "hwinfo: threads 8, hvx 4\n", SHA, 4)
    assert not check_log(BASE + "hwinfo: threads 8, hvx 6\n", SHA, 4)
    assert not check_log(BASE + "hwinfo: threads 4, x\n", SHA)          # default stays six
