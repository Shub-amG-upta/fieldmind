"""bench.nd_public: question selection and the A3 scoring, checked on outcomes."""
from __future__ import annotations

import json
import subprocess
import sys

import pytest

from bench import nd_public, nd_repeat
from fieldmind.multi import grammar  # noqa: F401  (import check only)


def _csv(folder, subject, rows):
    folder.mkdir(exist_ok=True)
    import csv
    with open(folder / f"{subject}_test.csv", "w", newline="") as f:
        csv.writer(f).writerows(rows)


def _questions(tmp_path):
    d = tmp_path / "test"
    _csv(d, "astronomy", [[f"q{i}", "a", "b", "c", "d", "ABCD"[i % 4]] for i in range(6)])
    _csv(d, "high_school_physics", [[f"p{i}", "w", "x", "y", "z", "B"] for i in range(4)])
    return str(d)


def test_select_is_seeded_and_renders_every_option(tmp_path):
    d = _questions(tmp_path)
    a, b = nd_public.select(d, 5, 0, "x"), nd_public.select(d, 5, 0, "x")
    c = nd_public.select(d, 5, 1, "x")
    assert [q["prompt"] for q in a["requests"]] == [q["prompt"] for q in b["requests"]]
    assert [q["prompt"] for q in a["requests"]] != [q["prompt"] for q in c["requests"]]
    assert a["available"] == 10
    q = next(r for r in a["requests"] if r["subject"] == "high_school_physics") \
        if any(r["subject"] == "high_school_physics" for r in a["requests"]) else a["requests"][0]
    for line in ("A. ", "B. ", "C. ", "D. "):
        assert "\n" + line in q["prompt"]
    assert "high school physics" in q["prompt"] or "astronomy" in q["prompt"]
    assert {r["max_tokens"] for r in a["requests"]} == {nd_public.ANSWER_CAP}


def test_malformed_row_is_refused(tmp_path):
    d = tmp_path / "test"
    _csv(d, "bad", [["q", "a", "b", "c", "d", "E"]])
    with pytest.raises(SystemExit, match="answer letter"):
        nd_public.read_questions(str(d))


def test_grammar_admits_exactly_one_letter():
    # the GBNF is checked as text: four alternatives, single letters, nothing else
    alts = [a.strip().strip('"') for a in nd_public.GRAMMAR.split("::=")[1].split("|")]
    assert alts == ["A", "B", "C", "D"]


def _row(i, reply, session="s1", rep=0, status="ok", model="m.gguf", lane="npu"):
    return {"id": i, "lane": lane, "build": "b", "session": session, "rep": rep,
            "status": status, "reply": reply, "model": model}


DOC = {"requests": [{"id": 0, "answer": "A"}, {"id": 1, "answer": "C"}, {"id": 2, "answer": "B"}]}


def test_score_counts_changes_and_flip_directions_in_run_order():
    rows = [_row(0, "A", rep=0), _row(0, "B", rep=1), _row(0, "A", rep=2),   # R W R
            _row(1, "C", rep=0), _row(1, "C", rep=1), _row(1, "C", rep=2),   # same
            _row(2, "A", rep=0), _row(2, "A", rep=1), _row(2, "B", rep=2),   # W W R
            _row(1, "C", rep=3, status="error")]
    got = nd_public.score(DOC, rows)["m.gguf@npu@b"]
    assert got["failed"] == 1
    assert got["questions_letter_changes"] == 2
    assert got["pairs"] == 9 and got["pairs_letter_differ"] == 4
    assert got["questions_right_and_wrong"] == 2
    assert (got["consecutive_right_to_wrong"], got["consecutive_wrong_to_right"]) == (1, 2)
    assert got["accuracy_per_session_rep"] == {"s1/0": 0.6667, "s1/1": 0.3333, "s1/2": 1.0}


def test_run_order_is_session_then_repeat():
    # written out of order: s2 rep 0 first, then s1 rep 1, then s1 rep 0
    rows = [_row(0, "A", session="s2", rep=0), _row(0, "B", session="s1", rep=1),
            _row(0, "A", session="s1", rep=0)]
    got = nd_public.score(DOC, rows)["m.gguf@npu@b"]
    # in run order: s1/0 A (right), s1/1 B (wrong), s2/0 A (right)
    assert (got["consecutive_right_to_wrong"], got["consecutive_wrong_to_right"]) == (1, 1)


def test_models_and_lanes_are_scored_apart():
    rows = [_row(0, "A", model="m.gguf"), _row(0, "B", model="n.gguf", rep=1),
            _row(0, "A", lane="cpu"), _row(0, "A", lane="cpu", rep=1)]
    got = nd_public.score(DOC, rows)
    assert set(got) == {"m.gguf@npu@b", "n.gguf@npu@b", "m.gguf@cpu@b"}
    assert got["m.gguf@cpu@b"]["questions_letter_changes"] == 0


def test_not_a_letter_is_counted_and_never_right():
    rows = [_row(0, " A\n", rep=0), _row(0, "AB", rep=1)]
    got = nd_public.score(DOC, rows)["m.gguf@npu@b"]
    assert got["not_a_letter"] == 1 and got["consecutive_right_to_wrong"] == 1


def test_compare_refuses_two_models_under_one_lane():
    rows = [_row(0, "A", model="m.gguf"), _row(0, "A", model="n.gguf", rep=1)]
    with pytest.raises(SystemExit, match="one model at a time"):
        nd_repeat.compare(rows)


def test_select_runs_isolated(tmp_path):
    d = _questions(tmp_path)
    out = tmp_path / "r.json"
    p = subprocess.run([sys.executable, "-I", "bench/nd_public.py", "select", d, "--tar-sha256", "x",
                        "--n", "3", "--out", str(out)], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    assert len(json.loads(out.read_text())["requests"]) == 3
