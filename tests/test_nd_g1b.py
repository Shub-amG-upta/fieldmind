"""M9-G1b runner (bench.nd_genie_pair) and scorer (bench.nd_g1b): outcome tests on a fake board and synthetic rows."""
from __future__ import annotations

import json
import threading
import time

from bench import nd_g1b, nd_genie_pair as P

REQS = {"requests": [{"id": f"T1400_s{i}", "prompt": f"q{i}"} for i in range(6)]}


def test_plan_is_balanced_over_prompts_modes_and_slots():
    pl = P.plan(6)
    assert len(pl) == 144
    for i in range(6):
        for m in ("con", "seq"):
            assert sum(1 for _, mm, a, _ in pl if mm == m and a == i) == 12
            assert sum(1 for _, mm, _, b in pl if mm == m and b == i) == 12
    assert all(b == (a + 3) % 6 for _, _, a, b in pl)


class FakeBoard:
    """generate() sleeps; with `mix`, a call that overlaps another one returns a different reply."""
    active = 0
    lock = threading.Lock()

    def __init__(self, name, mix=False, dt=0.05):
        self.name, self.mix, self.dt, self.prompt_file = name, mix, dt, P.PF[name]
        self.last = None

    def push_prompt(self, text):
        self.last = text
        return True

    def generate(self, tag):
        with FakeBoard.lock:
            FakeBoard.active += 1
        time.sleep(self.dt)
        with FakeBoard.lock:
            both = FakeBoard.active > 1
            FakeBoard.active -= 1
        word = "garbled" if (self.mix and both) else "answer"
        return 0, f"[BEGIN]: {word} {self.last[-60:]}[END]", ""


def run_fake(tmp_path, mix, steps=24):
    FakeBoard.active = 0
    out = tmp_path / "pairs.jsonl"
    P.run(REQS, {k: FakeBoard(k, mix) for k in ("A", "B")}, str(out), hold_c=80.0, temp=lambda: {"cpu_max_c": 50.0}, steps=steps)
    return [json.loads(x) for x in open(out)]


def test_runner_overlaps_concurrent_pairs_only(tmp_path):
    rows = run_fake(tmp_path, mix=False)
    assert len(rows) == 48 and {r["mode"] for r in rows} == {"con", "seq"}
    pairs = {}
    for r in rows:
        pairs.setdefault((r["mode"], r["step"]), {})[r["slot"]] = r
    con = [nd_g1b._ov(p["A"], p["B"]) for (m, _), p in pairs.items() if m == "con"]
    seq = [nd_g1b._ov(p["A"], p["B"]) for (m, _), p in pairs.items() if m == "seq"]
    assert all(con) and not any(seq)


def test_runner_resumes_without_redoing_steps(tmp_path):
    run_fake(tmp_path, mix=False, steps=8)
    rows = run_fake(tmp_path, mix=False, steps=12)
    assert len(rows) == 24 and len({(r["step"], r["slot"]) for r in rows}) == 24


def test_gate_waits_until_cool():
    seq = iter([90.0, 85.0, 79.0])
    c, w = P.gate(lambda: {"cpu_max_c": next(seq)}, 80.0, sleep=lambda s: None, poll_s=5.0)
    assert c == 79.0 and w == 10.0


def test_scorer_reads_a_concurrency_effect_from_the_fake(tmp_path):
    rows = run_fake(tmp_path, mix=True, steps=144)
    r = nd_g1b.read(rows)
    assert all(r["validity"].values()), r["validity"]
    assert r["reading"] == "concurrent Genie calls change their answers more often"


def test_scorer_no_effect_when_both_modes_agree(tmp_path):
    rows = run_fake(tmp_path, mix=False, steps=144)
    r = nd_g1b.read(rows)
    assert r["reading"] == "no concurrency effect shown" and r["concurrent"]["changed"] == 0


def synthetic(con_overlap=True, seq_overlap=False, start_c=70.0, con_changed=0, seq_changed=0, fail=0):
    rows, t = [], 0.0
    for s, mode, a, b in P.plan(6):
        for k, i in (("A", a), ("B", b)):
            st = t if (mode == "con" and con_overlap) or (mode == "seq" and seq_overlap) else t + (0 if k == "A" else 10)
            rows.append({"step": s, "mode": mode, "slot": k, "id": f"T1400_s{i}", "status": "ok", "reply": f"r{i}",
                         "t_start_s": st, "t_end_s": st + 5, "start_cpu_c": start_c})
        t += 100
    for r in [x for x in rows if x["mode"] == "con"][:con_changed]:
        r["reply"] = "other"
    for r in [x for x in rows if x["mode"] == "seq"][:seq_changed]:
        r["reply"] = "other"
    for r in rows[:fail]:
        r |= {"status": "error", "reply": None}
    return rows


def test_lower_reading_reachable():
    assert nd_g1b.read(synthetic(seq_changed=40))["reading"] == "concurrent Genie calls change their answers less often"


def test_invalid_if_concurrent_pairs_did_not_overlap():
    r = nd_g1b.read(synthetic(con_overlap=False, con_changed=40))
    assert r["validity"]["concurrent_overlap"] is False and r["reading"].startswith("no reading")


def test_invalid_if_sequential_pairs_overlapped():
    assert nd_g1b.read(synthetic(seq_overlap=True))["validity"]["sequential_apart"] is False


def test_invalid_if_not_held():
    assert nd_g1b.read(synthetic(start_c=90.0))["validity"]["held"] is False


def test_invalid_if_many_calls_failed():
    assert nd_g1b.read(synthetic(fail=60))["validity"]["answered"] is False
