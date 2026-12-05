"""M9-S117 tier readings (bench/nd_litert_s117.py) on synthetic runner rows with known outcomes."""
import json

from bench import nd_litert_s117 as S


def rows(texts, failed_at=()):
    """texts: list of (prompt id, reply); failed_at: call indexes that failed."""
    out = []
    for i, (pid, t) in enumerate(texts):
        st = "error" if i in failed_at else "ok"
        out.append({"id": pid, "rep": i, "status": st, "reply": t, "latency_ms": 900.0,
                    "tokens": [{"text": t, "score": None}] if st == "ok" else []})
    return out


def write(tmp_path, name, rs):
    p = tmp_path / name
    p.write_text("".join(json.dumps(r) + "\n" for r in rs))
    return str(p)


def test_holds_varies_fails_per_file_and_first_two_calls_aside(tmp_path):
    same = [(k % 3, f"a{k % 3}") for k in range(30)]
    first_two_odd = [(0, "X"), (1, "Y")] + same[2:]                      # odd text only in the 2 set-aside calls
    vary = same[:20] + [(0, "different")] + same[21:]
    fail = same
    r = S.read([f"LITE={write(tmp_path, 'l.jsonl', rows(same))}",
                f"MEDIUM={write(tmp_path, 'm.jsonl', rows(first_two_odd))}",
                f"VERY_HARD={write(tmp_path, 'v1.jsonl', rows(vary))},{write(tmp_path, 'v2.jsonl', rows(fail, failed_at=(10,)))}"])
    assert r["tiers"]["LITE"]["reading"] == "holds"
    assert r["tiers"]["MEDIUM"]["reading"] == "holds"
    assert [f["reading"] for f in r["tiers"]["VERY_HARD"]["files"]] == ["varies", "fails"]
    assert r["tiers"]["VERY_HARD"]["reading"] == "varies"
    assert r["study"] == "LiteRT NPU varies from tier VERY_HARD"


def test_study_reading_orders_tiers():
    h, v, f = {"reading": "holds"}, {"reading": "varies"}, {"reading": "fails"}
    assert S.study_reading({"LITE": h, "MEDIUM": h, "VERY_HARD": h}) == "LiteRT NPU holds at every tier"
    assert S.study_reading({"LITE": h, "MEDIUM": v, "VERY_HARD": v}) == "LiteRT NPU varies from tier MEDIUM"
    assert S.study_reading({"LITE": h, "MEDIUM": h, "VERY_HARD": f}) == "LiteRT NPU holds its text but fails calls from tier VERY_HARD"
    assert S.study_reading({"LITE": h, "MEDIUM": h}) == "holds where run (LITE, MEDIUM)"


def test_cross_process_counts_modal_differences():
    a = rows([(0, "p"), (1, "q"), (0, "p"), (1, "q"), (0, "p"), (1, "q")])
    b = rows([(0, "p"), (1, "q"), (0, "p"), (1, "Z"), (0, "p"), (1, "Z")])
    assert S.cross_process(a, b) == {"prompts_both": 2, "prompts_modal_differs": 1}


def test_valid_rows_needs_95_percent(tmp_path):
    f = write(tmp_path, "l.jsonl", rows([(k % 2, "t") for k in range(284)]))
    assert S.read([f"LITE={f}"], {"LITE": 300})["tiers"]["LITE"]["valid_rows"] is False   # 284 < 285
    f = write(tmp_path, "l2.jsonl", rows([(k % 2, "t") for k in range(285)]))
    assert S.read([f"LITE={f}"], {"LITE": 300})["tiers"]["LITE"]["valid_rows"] is True


def test_tier_reading_separates_failures_from_text_changes():
    assert S.tier_reading(["holds", "fails"]) == "fails"
    assert S.tier_reading(["holds", "varies"]) == "varies"
    assert S.tier_reading(["fails", "varies"]) == "varies"
    assert S.tier_reading(["holds", "holds"]) == "holds"
    assert S.tier_reading([]) == "not run"
