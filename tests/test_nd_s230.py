"""M9-S230 scorer on synthetic rows."""
import json
from bench import nd_s230 as s


def _rows(n_vary, n=80, reps=4):
    rows = []
    for rep in range(reps):
        for p in range(n):
            top = "c1" if p >= n_vary or rep == 0 else f"c{rep + 1}"
            rows.append({"id": str(p), "status": "ok", "reply": json.dumps({"r": [[top, [1]]], "x": rep if p < n_vary else 0})})
    return rows


def _s226(qk_text, qk_top):
    w = s.wilson
    lv = lambda k: {"k": k, "n": 80, "share": k / 80, "ci": w(k, 80)}
    return {"models": {m: {"reading": {"against": "F16"}, "quant": {"F16|Q4_0": {"text": lv(qk_text), "top": lv(qk_top)}}}
                       for m in s.MODELS}}


def _write(tmp, rows):
    for m in s.MODELS:
        d = tmp / f"{m}__Q4_0"; d.mkdir()
        (d / "H.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_race_more_and_quant_more(tmp_path):
    _write(tmp_path, _rows(60))
    r = s.read(tmp_path, _s226(10, 70))
    e = r["models"]["llama3b"]["levels"]
    assert e["text"]["R_hot"]["k"] == 60 and e["text"]["reading"] == "the race changes more answers"
    assert e["top"]["reading"] == "comparable"


def test_quant_more_when_rerun_rare(tmp_path):
    _write(tmp_path, _rows(2))
    assert s.read(tmp_path, _s226(70, 0))["models"]["qwen3"]["levels"]["text"]["reading"] == "quantization changes more answers"


def test_invalid_when_calls_missing(tmp_path):
    _write(tmp_path, _rows(5)[:200])
    assert s.read(tmp_path, _s226(10, 1))["models"]["gemma1b"]["levels"]["text"]["reading"].startswith("no reading: invalid")


def test_failed_calls_not_counted_as_change(tmp_path):
    rows = _rows(0)
    rows[100] = {"id": rows[100]["id"], "status": "error", "reply": None}
    assert s.rerun_share(rows, "text")["k"] == 0


def test_two_distinct_answers_count_as_change():
    rows = [{"id": "0", "status": "ok", "reply": "a" if rep < 3 else "b"} for rep in range(4)]
    assert s.rerun_share(rows, "text")["k"] == 1


def _n1(answers):
    return [{"id": str(p), "status": "ok", "reply": a} for rep in range(2) for p, a in enumerate(answers)]


def test_part_b_holds_and_differs(tmp_path):
    for m, ref in s.PAIRS.items():
        for f in ("Q4_0", ref):
            d = tmp_path / f"B_{m}__{f}"; d.mkdir()
            base = [f"x{p}" for p in range(80)]
            ans = base if f == ref else [f"y{p}" if p < (20 if m == "llama1b" else 70) else f"x{p}" for p in range(80)]
            (d / "N1.jsonl").write_text("".join(json.dumps(r) + "\n" for r in _n1(ans)))
    s226 = {"models": {"llama1b": {"reading": {"against": "F16"}, "quant": {"F16|Q4_0": {"text": {"k": 21, "n": 80, "share": 0.2625, "ci": s.wilson(21, 80)}, "top": {"k": 0, "n": 80, "share": 0, "ci": s.wilson(0, 80)}}}},
                       "llama3b": {"reading": {"against": "Q8_0"}, "quant": {"Q4_0|Q8_0": {"text": {"k": 21, "n": 80, "share": 0.2625, "ci": s.wilson(21, 80)}, "top": {"k": 0, "n": 80, "share": 0, "ci": s.wilson(0, 80)}}}}}}
    b = s.part_b(tmp_path, s226)
    assert b["llama1b"]["levels"]["text"]["Q_pinned"]["k"] == 20 and b["llama1b"]["levels"]["text"]["reading"] == "S226's share holds with the date pinned"
    assert b["llama3b"]["levels"]["text"]["reading"] == "S226's share differs with the date pinned"
