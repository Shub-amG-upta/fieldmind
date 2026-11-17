"""bench.nd_safeguard (#57 / M9-53): checks, replayed policies, silent-wrong counting and the reading."""
from __future__ import annotations

from bench import nd_safeguard as G

PROMPT = "FACTS:\n1. f one\n2. f two\n\nRETRIEVED CASES:\n1. RCA-01 a\n2. RCA-02 b\n\nNOTES <<<\n>>>\n"
REQ = {"id": "0", "prompt": PROMPT, "case_ids": ["RCA-01", "RCA-02"], "target": "RCA-01"}
DOC = {"requests": [REQ]}
GMAP, HELD = {"RCA-01": "RCA-01", "RCA-02": "RCA-02"}, {}


def row(reply, rep=0, ok=True, ms=1000.0):
    return {"id": "0", "rep": rep, "status": "ok" if ok else "error", "reply": reply, "latency_ms": ms}


def test_checks_fire_on_failure_unparsable_and_unshown_lines():
    assert not any(G.checks(row('{"r":[[1,[1]]]}'), REQ)[k] for k in ("c1", "c2", "c3"))
    assert G.checks(row(None, ok=False), REQ)["c1"] and G.checks(None, REQ)["c1"]
    assert G.checks(row("not json"), REQ)["c2"]
    assert G.checks(row('{"r":[[1,[3]]]}'), REQ)["c3"]          # fact line 3 was not shown
    assert G.checks(row('{"r":[[3,[1]]]}'), REQ)["c3"]          # case line 3 was not shown


def test_replay_reasks_on_the_fallback_and_charges_its_time():
    base = {("0", 0): row(None, ok=False, ms=500.0)}
    fb = {("0", 0): row('{"r":[[1,[1]]]}', ms=900.0)}
    a = G.replay("X", base, fb, REQ, ("0", 0))
    assert a["decision"] == "RCA-01" and a["time"] == 1400.0 and not a["abstain"]
    both_bad = {("0", 0): row(None, ok=False)}
    assert G.replay("A", both_bad, both_bad, REQ, ("0", 0))["abstain"]
    assert not G.replay("O", base, None, REQ, ("0", 0))["abstain"] and G.replay("O", base, None, REQ, ("0", 0))["failed"]


def test_silent_wrong_counts_wrong_answers_that_pass_every_check():
    warm = [row('{"r":[[1,[1]]]}', rep=9)] * 2
    rows = warm + [row('{"r":[[2,[1]]]}', rep=0), row('{"r":[[1,[1]]]}', rep=1)]
    rows[2] = dict(rows[2], rep=0)
    rows[3] = dict(rows[3], rep=1)
    s = G.score_policy("O", DOC, rows, None, GMAP, HELD)
    assert s["silent_wrong"] == 1 and s["changed"] == 1 and s["accuracy"] == 0.5
    failed = warm + [dict(row(None, ok=False), rep=0), dict(row('{"r":[[1,[1]]]}'), rep=1)]
    f = G.score_policy("O", DOC, failed, None, GMAP, HELD)
    assert f["changed"] == 0 and f["failed"] == 1      # a failed call is not a changed decision


def pol(changed=0, silent=0, failed=0, med=1.0, acc=0.64):
    return {"changed": changed, "silent_wrong": silent, "failed": failed, "median_s": med, "accuracy": acc}


def test_reading_outcomes():
    p = {"O": pol(5, failed=9), "K": pol(0, med=1.1), "L": pol(1), "X": pol(4), "A": pol(0, med=1.2), "S1": pol(0, med=2.0)}
    assert G.reading(p) == "all-in beats each part at less time than always-safe"
    p["A"] = pol(0, med=2.5)                          # slower than always-safe
    assert G.reading(p) == "the kernel fix alone is enough"
    p["A"] = pol(0, med=1.2, acc=0.60)                # all-in loses accuracy
    p["K"] = pol(0, med=1.3, acc=0.60)                # and the kernel fix alone is slower than all-in
    assert G.reading(p) == "other"
    assert G.reading({"O": pol()}) == "incomplete"
