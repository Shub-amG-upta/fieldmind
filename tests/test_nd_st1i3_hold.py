"""ST-1i3 note 3: the heat hold pauses the loads at >= 95 C, resumes at <= 90 C, and stops CHILD processes too.

The process test runs a real parent shell whose busy child stands in for stress-ng's workers, and checks the child's state in
`ps` (T = stopped) after the driver's own signal_loads, not the code that sends the signal.
"""
import importlib.util
import os
import signal
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("st1i3", os.path.join(ROOT, "results", "nd", "run_st1i3_intel.py"))
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)


def test_hold_pauses_at_95_resumes_at_90_and_keeps_state_between():
    seq, paused, acts = [80, 94.9, 95.0, 101, 93, 90.1, 90.0, 96, None, 89], False, []
    for c in seq:
        a = D.hold_action(c, paused)
        acts.append(a)
        paused = {"pause": True, "resume": False}.get(a, paused)
    assert acts == [None, None, "pause", None, None, None, "resume", "pause", None, "resume"]


def test_arms_are_note3_hot_arms_1200_calls():
    assert [a[0] for a in D.ARMS] == ["H", "P", "A"] and all(a[2] for a in D.ARMS)
    calls = {"H": 25 * 12, "P": 2 * 25 * 12, "A": 50 * 6}           # 12 ST-1 prompts; A uses the 6 longest
    assert sum(calls.values()) == 1200 and [a[3] for a in D.ARMS] == [25, 25, 50]


def _state(pid):
    return subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()


def test_signal_loads_stops_and_continues_the_child_workers():
    p = subprocess.Popen(["sh", "-c", "yes > /dev/null & wait"], start_new_session=True)
    try:
        for _ in range(50):
            kids = subprocess.run(["pgrep", "-P", str(p.pid)], capture_output=True, text=True).stdout.split()
            if kids:
                break
            time.sleep(0.05)
        child = int(kids[0])
        D.signal_loads([p], signal.SIGSTOP)
        time.sleep(0.2)
        assert _state(child).startswith("T")
        D.signal_loads([p], signal.SIGCONT)
        time.sleep(0.2)
        assert not _state(child).startswith("T")
    finally:
        D.signal_loads([p], signal.SIGCONT)
        D.signal_loads([p], signal.SIGTERM)
        p.wait(10)
        time.sleep(0.1)
    assert _state(child) == ""                                        # the whole group is gone
