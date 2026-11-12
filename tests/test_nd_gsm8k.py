"""bench.nd_gsm8k: answer reading, question selection and scoring, checked on outcomes."""
from __future__ import annotations

import json
import subprocess
import sys

import pytest

from bench import nd_gsm8k


def test_gold_reads_the_final_line_and_normalises():
    assert nd_gsm8k.gold("a = <<2*3=6>>6\nso 1,250 total\n#### 1,250") == "1250"
    assert nd_gsm8k.gold("x\n#### 7.50") == "7.5"
    with pytest.raises(SystemExit, match="####"):
        nd_gsm8k.gold("no final line, answer 7")


def test_final_number_takes_the_last_marked_line_only():
    assert nd_gsm8k.final_number("first try #### 3\nno wait\n#### $18.00") == "18"
    assert nd_gsm8k.final_number("the answer is 42") is None
    assert nd_gsm8k.final_number(None) is None
    assert nd_gsm8k.final_number("#### -4") == "-4"
    # the fallback reads any trailing number; the strict reading does not
    assert nd_gsm8k.last_number("the answer is 42.") == "42"


def _jsonl(tmp_path, n=8):
    p = tmp_path / "test.jsonl"
    p.write_text("\n".join(json.dumps({"question": f"q{i}?", "answer": f"w\n#### {i}"})
                           for i in range(n)) + "\n")
    return str(p)


def test_select_is_seeded_without_grammar(tmp_path):
    p = _jsonl(tmp_path)
    a, b, c = (nd_gsm8k.select(p, 4, s, "x") for s in (0, 0, 1))
    assert [r["prompt"] for r in a["requests"]] == [r["prompt"] for r in b["requests"]]
    assert [r["prompt"] for r in a["requests"]] != [r["prompt"] for r in c["requests"]]
    assert a["available"] == 8
    for r in a["requests"]:
        assert r["grammar"] is None and r["max_tokens"] == nd_gsm8k.ANSWER_CAP
        assert r["prompt"].endswith(f"Problem: q{r['row']}?") and r["answer"] == str(r["row"])


def _row(i, reply, session="s1", rep=0, status="ok", model="m.gguf", lane="npu", decode=10):
    return {"id": i, "lane": lane, "build": "b", "session": session, "rep": rep,
            "status": status, "reply": reply, "model": model, "decode": decode}


DOC = {"requests": [{"id": 0, "answer": "5", "max_tokens": 256},
                    {"id": 1, "answer": "3", "max_tokens": 256}]}


def test_score_separates_text_changes_from_answer_changes():
    rows = [_row(0, "a\n#### 5", rep=0), _row(0, "a\n#### 5", rep=1),
            _row(0, "b\n#### 5", session="s2", rep=0),
            _row(1, "x #### 3", rep=0), _row(1, "x #### 4", rep=1, decode=256),
            _row(1, "x #### 3", session="s2", rep=0),
            _row(1, "", rep=2, status="timeout")]
    s = nd_gsm8k.score(DOC, rows)["m.gguf@npu@b"]
    assert s["calls"] == 7 and s["failed"] == 1
    assert s["pairs"] == 6
    assert s["pairs_text_differ"] == 4          # q0: 2 of 3 pairs; q1: 2 of 3 pairs
    assert s["questions_text_changes"] == 2
    assert s["pairs_answer_differ"] == 2        # only q1's numbers differ
    assert s["questions_answer_changes"] == 1
    assert s["text_differing_pairs_whose_answer_differs"] == 2
    # run order for q1 is s1/0 (right), s1/1 (wrong), s2/0 (right)
    assert (s["consecutive_right_to_wrong"], s["consecutive_wrong_to_right"]) == (1, 1)
    assert s["questions_right_and_wrong"] == 1
    assert s["truncated_at_cap"] == 1
    assert s["accuracy_per_session_rep"] == {"s1/0": 1.0, "s1/1": 0.5, "s2/0": 1.0}
    # q0 parts at index 0, q1 at index 7 ("x #### " is shared), twice each
    assert s["first_split_chars_median"] == 3.5


def test_score_flip_directions_follow_run_order():
    # The case above has one flip each way, so it cannot tell the two counters apart.
    # Here q0 runs wrong, right, right (one wrong->right) and q1 runs right, wrong, wrong
    # (one right->wrong) given out of order, so the counts also depend on sorting by
    # (session, rep).
    rows = [_row(0, "#### 5", session="s2", rep=0), _row(0, "#### 4", rep=0), _row(0, "#### 5", rep=1),
            _row(1, "#### 9", rep=1), _row(1, "#### 3", rep=0), _row(1, "#### 9", session="s2", rep=0),
            _row(1, "#### 3", rep=2, model="other.gguf")]
    flips = {}
    for q in (0, 1):
        s = nd_gsm8k.score(DOC, [r for r in rows if r["id"] == q])["m.gguf@npu@b"]
        flips[q] = (s["consecutive_right_to_wrong"], s["consecutive_wrong_to_right"])
    assert flips == {0: (0, 1), 1: (1, 0)}


def test_score_keeps_models_and_lanes_apart():
    rows = [_row(0, "#### 5", model="a.gguf"), _row(0, "#### 6", model="a.gguf", rep=1),
            _row(0, "#### 5", model="b.gguf"), _row(0, "#### 5", model="b.gguf", rep=1),
            _row(0, "#### 5", lane="cpu"), _row(0, "#### 5", lane="cpu", rep=1)]
    s = nd_gsm8k.score(DOC, rows)
    assert s["a.gguf@npu@b"]["pairs_answer_differ"] == 1
    assert s["b.gguf@npu@b"]["pairs_answer_differ"] == 0
    assert s["m.gguf@cpu@b"]["pairs_text_differ"] == 0


def test_cli_select_runs_isolated(tmp_path):
    p = _jsonl(tmp_path)
    out = tmp_path / "req.json"
    subprocess.run([sys.executable, "-I", "bench/nd_gsm8k.py", "select", p, "--sha256", "x",
                    "--n", "3", "--seed", "0", "--out", str(out)], check=True, capture_output=True)
    assert len(json.loads(out.read_text())["requests"]) == 3
