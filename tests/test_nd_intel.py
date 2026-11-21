"""ST-1i: OpenVINO rows are fingerprinted by generated token ids and scored by the unchanged ST-1 scorer."""
import json
from bench import nd_stress as S


def _doc():
    return {"requests": [{"id": f"p{i}", "length": 10, "ids": [i, i + 1]} for i in range(3)]}


def _run(tmp_path, flip_at=None):
    n = {"c": 0}

    def caller(_u, ids):
        n["c"] += 1
        g = [ids[0], 7] if n["c"] != flip_at else [ids[0], 8]
        return {"status": "ok", "runtime": "openvino", "gen_ids": g, "reply": json.dumps(g), "tokens": [],
                "latency_ms": 5.0}
    out = str(tmp_path / "x.jsonl")
    S.run(_doc(), "m", "OV", 10, out, "ov_npu", 1000, caller=caller, temp=lambda: {})
    rows = [json.loads(l) for l in open(out)]
    return S.analyse(rows)["OV"]


def test_identical_answers_hold(tmp_path):
    d = _run(tmp_path)
    assert d["reading"] == "holds" and d["odd"] == 0 and d["failed"] == 0 and d["garbage"] == 0


def test_one_changed_token_is_one_odd_call(tmp_path):
    d = _run(tmp_path, flip_at=20)
    assert d["odd"] == 1 and d["varying"] == 1 and d["first_odd_call"] == 19


def test_old_genie_and_llama_keys_unchanged():
    g = {"status": "ok", "runtime": "genie", "reply": "abc"}
    l = {"status": "ok", "tokens": [{"id": 1, "logprob": -0.1}]}
    assert S._key(g) and S._key(l) and S._key(g) != S._key(l)


def test_score_level_catches_a_probability_only_change():
    from bench.nd_intel import score_level
    rows = []
    for rep in range(6):
        for pid in range(2):
            sc = -1.25 if not (rep == 4 and pid == 0) else -1.2500000000000002   # one call: same ids, score bits differ
            rows.append({"id": f"p{pid}", "status": "ok", "gen_ids": [pid, 7], "score_hex": sc.hex()})
    d = score_level(rows)
    assert d["odd_score_level"] == 1 and d["score_only_changes"] == 1 and d["prompts_varying_score_level"] == 1
    assert d["calls_without_score"] == 0
