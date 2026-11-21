"""M9-S119 lever reading and M9-S120 answer reading (bench/nd_litert_s119.py) on synthetic runner rows with known outcomes."""
import json

from bench import nd_litert_s119 as S


def rows(texts):
    return [{"id": str(q), "rep": i, "status": "ok", "reply": t, "latency_ms": 900.0, "tokens": [{"text": t, "score": None}]}
            for i, (q, t) in enumerate(texts)]


def test_lever_readings_from_arm_files():
    hold = rows([(k % 2, f"x{k % 2}") for k in range(12)])
    vary = rows([(k % 2, f"x{k % 2}") for k in range(8)] + [(0, "other")] + [(k % 2, f"x{k % 2}") for k in range(3)])
    r = {a: S.arm_reading(f) for a, f in {"A1": [hold], "A3": [hold], "A2": [hold, vary]}.items()}
    assert r == {"A1": "holds", "A3": "holds", "A2": "varies"}
    assert S.lever(r) == "two processes at once"
    assert S.lever({"A1": "varies", "A3": "holds", "A2": "holds"}) == "heat / back-to-back running (one process)"
    assert S.lever({"A1": "varies", "A3": "holds", "A2": "varies"}) == "heat and two processes (A1 and A2 vary, A3 holds)"
    assert S.lever({"A1": "holds", "A3": "varies", "A2": "varies"}).startswith("long prompts and answers alone")
    assert S.lever({"A1": "holds", "A3": "holds", "A2": "fails"}) == "no single lever: each arm alone holds"


DOC = {"requests": [{"id": 0, "answer": "100"}, {"id": 1, "answer": "1,250"}]}


def test_answers_flip_change_stable_and_no_reading():
    warm = [(0, "x"), (1, "y")]                                         # the 2 set-aside calls
    flip = rows(warm + [(0, "so #### 100"), (1, "#### 1250"), (0, "so #### 90"), (1, "#### 1250")])
    a = S.answers(DOC, [flip])
    assert a["reading"] == "changes flip right and wrong answers" and a["flip_ids"] == ["0"]
    assert a["accuracy"] == 0.75 and a["questions_answer_changes"] == 1
    wrong_change = rows(warm + [(0, "#### 7"), (1, "#### 1250"), (0, "#### 8"), (1, "#### 1250")])
    assert S.answers(DOC, [wrong_change])["reading"] == "final answers change, never across right / wrong"
    stable = rows(warm + [(0, "#### 100"), (1, "#### 1,250.00")])         # "1,250.00" normalises to the gold "1,250"
    s = S.answers(DOC, [stable])
    assert s["reading"] == "final answers stable" and s["accuracy"] == 1.0
    none = rows(warm + [(0, "no number"), (1, "#### 1250"), (0, "still none"), (1, "nothing")])
    assert S.answers(DOC, [none])["reading"] == "no reading (too few final answers)"   # 1 of 4 < 0.5


def test_answers_pool_both_processes(tmp_path):
    a = rows([(0, "w"), (1, "w"), (0, "#### 100"), (1, "#### 1250")])
    b = rows([(0, "w"), (1, "w"), (0, "#### 99"), (1, "#### 1250")])
    r = S.answers(DOC, [a, b])
    assert r["calls_ok"] == 4 and r["flip_ids"] == ["0"]
    p = tmp_path / "q.jsonl"; p.write_text("".join(json.dumps(x) + "\n" for x in a))
    d = tmp_path / "d.json"; d.write_text(json.dumps(DOC))
    assert S.main(["answers", str(d), str(p)]) == 0
