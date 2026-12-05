"""M9-S187r thermal pause (bench/nd_queue_followups.make_caller): outcomes on a fake clock and fake temperatures."""
import pytest

from bench import nd_queue_followups as Q


class World:
    def __init__(self, temps):
        self.temps, self.i, self.t, self.calls = list(temps), 0, 0.0, []

    def read(self):
        v = self.temps[min(self.i, len(self.temps) - 1)]; self.i += 1; return v

    def clock(self): return self.t
    def sleep(self, s): self.t += s
    def call(self, url, req): self.calls.append(req); self.t += 31; return {"status": "ok"}


def caller(w, resume_c, pauses=None):
    return Q.make_caller("C_a", w.read, w.call, 40.0, resume_c=resume_c, pauses=pauses, clock=w.clock, sleep=w.sleep)


def test_old_rule_stops_at_the_safety_limit():
    w = World([80.0, 98.4])
    c = caller(w, None)
    c("u", 1); c("u", 2)
    with pytest.raises(RuntimeError, match="thermal stop"):
        c("u", 3)
    assert len(w.calls) == 2


def test_pause_rule_waits_until_cool_then_finishes_every_call():
    w = World([80.0, 98.4, 90.0, 75.0, 59.5, 70.0, 80.0])
    pauses = []
    c = caller(w, 60.0, pauses)
    for k in range(6):
        c("u", k)
    assert len(w.calls) == 6
    assert len(pauses) == 1 and pauses[0]["hit_c"] == 98.4 and pauses[0]["resume_c"] <= 60.0 and pauses[0]["seconds"] == 90


def test_no_call_is_sent_while_hot():
    w = World([98.4, 96.0, 61.0, 60.0])
    seen = []
    c = Q.make_caller("C_a", w.read, lambda u, r: seen.append(w.temps[w.i - 1]) or {}, 40.0, resume_c=60.0,
                      clock=w.clock, sleep=w.sleep)
    w.t = 30; c("u", 0)
    assert seen == [60.0]


def test_a_pause_that_never_cools_ends_the_arm():
    w = World([98.4, 97.0])
    c = caller(w, 60.0)
    w.t = 30
    with pytest.raises(RuntimeError, match="did not cool"):
        c("u", 0)


def test_the_pause_is_registered_only_for_s187r_and_its_resume():
    assert Q.PAUSE_RUNS == {"M9-S187r": 60.0, "M9-S187s": 60.0, "M9-S196": 60.0, "M9-S196r": 60.0} and Q.RUNS["M9-S187r"] == ("matched-context", "1d9c8f40")
    assert Q.SAFETY_C == 95
