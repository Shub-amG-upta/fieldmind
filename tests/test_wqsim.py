"""Task 11.41 / M9-S152: laptop simulation of llama.cpp's Hexagon work queue (paper_nd/patches/s152_wqonce/sim).

The pinned work-queue.c and the patched one are compiled unchanged except one hook (a simulated preemption in the window
between a worker reading seqn and reading the queue indices). Outcomes are read from the tasks themselves (how many times each
thread entered each task; whether the main thread returned while a thread was still inside), not from the patch's counters.
"""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parents[1] / "paper_nd/patches/s152_wqonce/sim"
pytestmark = pytest.mark.skipif(shutil.which("cc") is None, reason="needs a C compiler")
LINE = re.compile(r"second runs seen by the task: (\d+) .*main early: (\d+) \| counters dup_run (\d+) dup_any (\d+)")


@pytest.fixture(scope="module")
def bins(tmp_path_factory):
    out = tmp_path_factory.mktemp("wqsim")
    subprocess.run(["zsh", str(SIM / "build.sh"), str(out)], check=True, capture_output=True)
    return out


def run(b, *args):
    p = subprocess.run([str(b), *map(str, args)], capture_output=True, text=True, timeout=60)
    if p.returncode == 3:
        return "hang"
    m = LINE.search(p.stdout)
    assert m, p.stdout + p.stderr
    return tuple(int(x) for x in m.groups())          # second runs, main early, dup_run, dup_any


WINDOW = (0.002, 30, 20000, 4)                        # P, D us, tasks, threads: mixed 2-thread / 4-thread tasks


def test_once_never_repeats(bins):
    res = [run(bins / "sim_patched", 1, *WINDOW) for _ in range(3)]
    assert all(r != "hang" and r[0] == 0 and r[1] == 0 for r in res), res
    assert any(r[3] > 0 for r in res), res            # the skip path was taken: the window was hit and repeats were refused


def test_pinned_repeats_under_window(bins):
    res = [run(bins / "sim_pin", 0, *WINDOW) for _ in range(3)]
    assert any(r == "hang" or r[0] > 0 for r in res), res


def test_counter_equals_repeats_seen(bins):
    seen = []
    for _ in range(12):                                # hangs are frequent in this mode; some finished runs hit no repeat
        r = run(bins / "sim_patched", 0, *WINDOW)
        if r != "hang":
            assert r[2] == r[0], r                     # every finished run: the DSP-side counter equals the second runs seen
            seen.append(r[0])
            if r[0] > 0:
                return
    pytest.fail(f"no finished run with a repeat in 12 tries: {seen}")


def test_full_thread_tasks_never_repeat(bins):
    res = [run(bins / "sim_pin", 0, *WINDOW, 1) for _ in range(2)]
    assert all(r != "hang" and r[0] == 0 and r[1] == 0 for r in res), res
