import json
from pathlib import Path

from bench import nd_s234


def _w(d: Path, arm: str, answers: dict[int, list[str]], status="ok"):
    d.mkdir(parents=True, exist_ok=True)
    with open(d / f"{arm}.jsonl", "w") as f:
        for rep in (0, 1):
            for i, a in answers.items():
                f.write(json.dumps({"id": i, "rep": rep, "status": status, "reply": a[rep]}) + "\n")


def _old(tmp, n=10):
    o = tmp / "old" / "m__F16"
    _w(o, "N1", {i: ["one", "one"] for i in range(n)})
    _w(o, "D", {i: ["dflt", "dflt"] for i in range(n)})
    return o


def test_new_session_repeating_old_default_reads_deterministic(tmp_path):
    o = _old(tmp_path)
    nw = tmp_path / "new" / "m__F16"
    _w(nw, "N1", {i: ["one", "one"] for i in range(10)})
    _w(nw, "D", {i: ["dflt", "dflt"] for i in range(10)})
    r = nd_s234.read(tmp_path / "new", [o])["m__F16"]
    assert r["P"] == 10 and r["same_D"] == 10 and r["reading"].startswith("deterministic")


def test_new_session_with_other_default_answers_reads_session_fixed(tmp_path):
    o = _old(tmp_path)
    nw = tmp_path / "new" / "m__F16"
    _w(nw, "N1", {i: ["one", "one"] for i in range(10)})
    _w(nw, "D", {i: (["dflt", "dflt"] if i < 3 else ["other", "other"]) for i in range(10)})
    r = nd_s234.read(tmp_path / "new", [o])["m__F16"]
    assert r["same_D"] == 3 and r["cross_D"] == 7 and r["reading"].startswith("session-fixed")


def test_middle_share_is_mixed(tmp_path):
    o = _old(tmp_path)
    nw = tmp_path / "new" / "m__F16"
    _w(nw, "N1", {i: ["one", "one"] for i in range(10)})
    _w(nw, "D", {i: (["dflt", "dflt"] if i < 7 else ["other", "other"]) for i in range(10)})
    assert nd_s234.read(tmp_path / "new", [o])["m__F16"]["reading"] == "mixed"


def test_one_new_rep_differing_does_not_count_as_same(tmp_path):
    o = _old(tmp_path)
    nw = tmp_path / "new" / "m__F16"
    _w(nw, "N1", {i: ["one", "one"] for i in range(10)})
    _w(nw, "D", {i: ["dflt", "other"] for i in range(10)})
    assert nd_s234.read(tmp_path / "new", [o])["m__F16"]["same_D"] == 0


def test_prompts_where_old_default_varied_or_matched_n1_are_excluded(tmp_path):
    o = tmp_path / "old" / "m__F16"
    _w(o, "N1", {i: ["one", "one"] for i in range(8)})
    _w(o, "D", {0: ["one", "one"], 1: ["a", "b"], **{i: ["dflt", "dflt"] for i in range(2, 8)}})
    nw = tmp_path / "new" / "m__F16"
    _w(nw, "N1", {i: ["one", "one"] for i in range(8)})
    _w(nw, "D", {i: ["dflt", "dflt"] for i in range(8)})
    assert nd_s234.read(tmp_path / "new", [o])["m__F16"]["P"] == 6


def test_too_few_prompts(tmp_path):
    o = tmp_path / "old" / "m__F16"
    _w(o, "N1", {i: ["one", "one"] for i in range(10)})
    _w(o, "D", {i: (["dflt", "dflt"] if i < 4 else ["one", "one"]) for i in range(10)})
    nw = tmp_path / "new" / "m__F16"
    _w(nw, "N1", {i: ["one", "one"] for i in range(10)})
    _w(nw, "D", {i: ["dflt", "dflt"] for i in range(10)})
    assert nd_s234.read(tmp_path / "new", [o])["m__F16"]["reading"] == "no reading: too few prompts"


def test_unanswered_new_arm_is_invalid(tmp_path):
    o = _old(tmp_path)
    nw = tmp_path / "new" / "m__F16"
    _w(nw, "N1", {i: ["one", "one"] for i in range(10)})
    _w(nw, "D", {i: [None, None] for i in range(10)}, status="error")
    assert nd_s234.read(tmp_path / "new", [o])["m__F16"]["reading"] == "no reading: invalid"


def test_new_one_thread_not_repeating_is_invalid(tmp_path):
    o = _old(tmp_path)
    nw = tmp_path / "new" / "m__F16"
    _w(nw, "N1", {i: ["one", "x"] for i in range(10)})
    _w(nw, "D", {i: ["dflt", "dflt"] for i in range(10)})
    assert nd_s234.read(tmp_path / "new", [o])["m__F16"]["reading"] == "no reading: invalid"
