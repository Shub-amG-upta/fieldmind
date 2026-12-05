"""M9-S226 scorer: outcomes on synthetic arms written to disk."""
import json

from bench import nd_s226 as s


def _rep(top, extra=0):
    return json.dumps({"r": [[top, [1]]], "sep": 1 + extra, "n": [], "x": []})


def _write(d, name, rows):
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def _arm(answers, reps=2):
    return [{"id": str(p), "rep": k, "status": "ok", "reply": answers[p][k % len(answers[p])]}
            for p in range(len(answers)) for k in range(reps)]


def _setup(tmp_path, n=40, race_k=0, quant_k=0, extra_only=False):
    base = [[_rep(1)] for _ in range(n)]
    for fmt in ("Q4_0", "F16"):
        d = tmp_path / f"m__{fmt}"
        own = [[_rep(2) if (fmt == "F16" and p < quant_k) else _rep(1)] for p in range(n)]
        if extra_only and fmt == "F16":
            own = [[_rep(1, extra=1) if p < quant_k else _rep(1)] for p in range(n)]
        _write(d, "N1", _arm(own))
        dflt = [[own[p][0], _rep(3)] if (fmt == "Q4_0" and p < race_k) else own[p] for p in range(n)]
        _write(d, "D", _arm(dflt))
    return base


def test_race_larger(tmp_path):
    _setup(tmp_path, race_k=30, quant_k=2)
    r = s.read(tmp_path)["models"]["m"]["reading"]
    assert r["text"] == "the race changes more answers" and r["against"] == "F16"


def test_quant_larger(tmp_path):
    _setup(tmp_path, race_k=0, quant_k=30)
    assert s.read(tmp_path)["models"]["m"]["reading"]["top"] == "quantization changes more answers"


def test_comparable(tmp_path):
    _setup(tmp_path, race_k=10, quant_k=10)
    assert s.read(tmp_path)["models"]["m"]["reading"]["json"] == "comparable"


def test_top_level_ignores_non_top_changes(tmp_path):
    _setup(tmp_path, quant_k=30, extra_only=True)
    q = s.read(tmp_path)["models"]["m"]["quant"]["F16|Q4_0"]
    assert q["text"]["k"] == 30 and q["top"]["k"] == 0


def test_fix_not_repeating_makes_combo_invalid(tmp_path):
    _setup(tmp_path)
    d = tmp_path / "m__Q4_0"
    _write(d, "N1", _arm([[_rep(1), _rep(5)] for _ in range(40)]))
    out = s.read(tmp_path)
    assert out["combos"]["m__Q4_0"]["valid"] is False
    assert out["models"]["m"]["reading"].startswith("no reading")


def test_unanswered_arm_invalid(tmp_path):
    _setup(tmp_path)
    rows = _arm([[_rep(1)] for _ in range(40)])
    for r in rows[:10]:
        r["status"] = "error"
    _write(tmp_path / "m__F16", "D", rows)
    assert s.read(tmp_path)["combos"]["m__F16"]["valid"] is False


def test_overlapping_intervals_are_comparable_even_if_race_higher(tmp_path):
    _setup(tmp_path, race_k=14, quant_k=8)
    assert s.read(tmp_path)["models"]["m"]["reading"]["text"] == "comparable"
