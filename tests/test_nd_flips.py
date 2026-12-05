"""Task 11.26 analysis (bench/nd_flips.py) on synthetic passes."""
import pytest

from bench import nd_flips as F


def test_p_wrong_enumerates_ordered_pairs():
    a = [0.50, 0.60, 0.70]
    # ordered differences: +-0.10 (x2 each), +-0.20 (x1 each); with d = 0.10: > 0.10 -> one (0.20); == 0.10 -> two, half each
    assert F.p_wrong(a, 0.10) == pytest.approx((1 + 0.5 * 2) / 6)
    assert F.p_wrong(a, 0.25) == 0.0
    assert F.p_wrong([0.7] * 5, 0.01) == 0.0                     # no spread, no wrong order


def test_compare_counts_wrong_and_ties():
    r = F.compare([0.70, 0.72], [0.69, 0.71, 0.72])
    assert r["wrong"] == 2 and r["tie"] == 1 and r["pairs"] == 6   # A's mean 0.71 > B's 0.7067: pairs with a < b are wrong
    assert F.compare([0.5, 0.5], [0.5])["wrong"] is None          # equal means: no right order to get wrong


def test_passes_are_one_per_repeat(tmp_path):
    import json
    doc = {"requests": [{"id": 0, "answer": "5"}, {"id": 1, "answer": "7"}]}
    (tmp_path / "q.json").write_text(json.dumps(doc))
    rows = [{"id": 0, "session": "s1", "rep": 0, "status": "ok", "reply": "#### 5"},
            {"id": 1, "session": "s1", "rep": 0, "status": "ok", "reply": "#### 8"},
            {"id": 0, "session": "s1", "rep": 1, "status": "ok", "reply": "#### 5"},
            {"id": 1, "session": "s1", "rep": 1, "status": "error", "reply": None}]   # failed calls are left out
    (tmp_path / "x.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    assert F.passes([tmp_path / "x.jsonl"], str(tmp_path / "q.json"), "gsm8k") == [0.5, 1.0]
