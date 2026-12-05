"""bench.nd_mmlu (#62 / M9-S65): selection, prompt, letter parsing, per-session scoring and the reading."""
from __future__ import annotations

from bench import nd_mmlu as M


def rows(n=20):
    return [{"question": f"q{i}", "subject": "high_school_physics", "choices": ["a", "b", "c", "d"], "answer": i % 4}
            for i in range(n)]


def test_select_is_fixed_by_the_seed_and_keeps_the_answer_letter():
    a, b = M.select(rows(), n=5, seed=1), M.select(rows(), n=5, seed=1)
    assert a == b and len(a) == 5 and a != M.select(rows(), n=5, seed=2)
    r = a[0]
    assert r["answer"] == "ABCD"[r["row"] % 4] and r["grammar"] == "root ::= [ABCD]"
    assert "high school physics" in r["prompt"] and "\nA. a\nB. b\nC. c\nD. d\nAnswer:" in r["prompt"]


def test_letter_accepts_only_a_to_d():
    assert M.letter(" B") == "B" and M.letter("E") is None and M.letter(None) is None and M.letter("@") is None


def call(sess, qid, rep, reply, ok=True):
    return {"session": sess, "id": qid, "rep": rep, "reply": reply, "status": "ok" if ok else "error"}


def test_score_counts_differing_questions_and_accuracy_per_pass():
    doc = {"requests": [{"id": "0", "answer": "A"}, {"id": "1", "answer": "B"}]}
    rs = [call("D", "0", 0, "A"), call("D", "1", 0, "B"), call("D", "0", 1, "C"), call("D", "1", 1, "B"),
          call("T", "0", 0, "A"), call("T", "1", 0, "B"), call("T", "0", 1, "A"), call("T", "1", 1, "B", ok=False)]
    res = M.score(doc, rs)
    assert res["D"]["questions_with_differing_answers"] == 1 and res["D"]["accuracy_per_pass"] == [1.0, 0.5]
    assert res["T"]["questions_with_differing_answers"] == 0 and res["T"]["calls_failed"] == 1
    assert M.reading(res, ("D",), ("T",)) == "the fix makes MMLU repeatable"
    assert M.reading(res, ("D",), ("D",)) == "other"
    assert M.reading({"T": res["T"]}, ("T",), ("T",)) == "no difference at this depth"
