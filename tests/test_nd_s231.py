"""M9-S231 scorer on synthetic rows (outcomes: the reading for a known race count)."""
import json
from bench import nd_s231 as s


def _rows(n_vary, n=80, reps=2, top_shift=False):
    out = []
    for rep in range(reps):
        for p in range(n):
            x = rep if p < n_vary else 0
            out.append({"id": str(p), "status": "ok", "reply": json.dumps({"r": [["c1", [1]]], "x": x})})
    return out


def _combo(d, n_vary):
    d.mkdir(parents=True)
    (d / "N1.jsonl").write_text("".join(json.dumps(r) + "\n" for r in _rows(0)))
    (d / "D.jsonl").write_text("".join(json.dumps(r) + "\n" for r in _rows(n_vary)))


def test_holds_when_pinned_share_inside_s226_interval(tmp_path):
    _combo(tmp_path / "new/llama1b__Q4_0", 12); _combo(tmp_path / "old/llama1b__Q4_0", 12)
    r = s.read(tmp_path / "new", tmp_path / "old")["llama1b__Q4_0"]["levels"]["text"]
    assert r["R_pinned"]["k"] == 12 and r["reading"] == "S226's race share holds with the date pinned"


def test_differs_when_pinned_share_outside(tmp_path):
    _combo(tmp_path / "new/llama3b__Q4_0", 40); _combo(tmp_path / "old/llama3b__Q4_0", 12)
    r = s.read(tmp_path / "new", tmp_path / "old")["llama3b__Q4_0"]["levels"]["text"]
    assert r["reading"] == "S226's race share differs with the date pinned"


def test_invalid_when_rows_missing(tmp_path):
    _combo(tmp_path / "new/llama1b__F16", 0); _combo(tmp_path / "old/llama1b__F16", 0)
    p = tmp_path / "new/llama1b__F16/D.jsonl"
    rows = [json.loads(x) for x in p.read_text().splitlines()]
    for r in rows[:40]:
        r["status"] = "error"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))
    r = s.read(tmp_path / "new", tmp_path / "old")["llama1b__F16"]["levels"]["top"]
    assert r["reading"] == "no reading: invalid"


def test_not_run_combo_reported(tmp_path):
    (tmp_path / "new").mkdir(); (tmp_path / "old").mkdir()
    assert s.read(tmp_path / "new", tmp_path / "old")["llama3b__Q8_0"]["reading"] == "no reading: not run"
