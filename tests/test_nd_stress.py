"""ST-1 (bench/nd_stress.py): readings from emitted rows, run() row/temperature output, prompt preparation."""
import json

from bench import nd_stress as S


def _row(i, pid, tok=1, status="ok", lp=-0.1, reply="x"):
    return {"id": pid, "length": 1400, "session": "A", "call": i, "status": status, "reply": reply,
            "tokens": [] if status != "ok" else [{"id": tok, "logprob": lp}], "latency_ms": 1000.0}


def _session(odd_at=(), n=300, fail_at=()):
    return [_row(i, f"p{i % 12}", tok=2 if i in odd_at else 1, status="error" if i in fail_at else "ok")
            for i in range(n)]


def test_holds():
    a = S.analyse_session(_session())
    assert (a["reading"], a["varying"], a["odd"], a["failed"]) == ("holds", 0, 0, 0)


def test_late_failures_only_after_call_100():
    a = S.analyse_session(_session(odd_at=(150, 250)))
    assert a["reading"] == "late failures" and a["odd"] == 2 and a["first_odd_call"] == 150 and a["odd_after_100"] == 2


def test_early_odd_call_varies():
    assert S.analyse_session(_session(odd_at=(40,)))["reading"] == "varies"


def test_odd_call_at_99_is_not_late():
    assert S.analyse_session(_session(odd_at=(99,)))["reading"] == "varies"


def test_first_two_calls_set_aside():
    assert S.analyse_session(_session(odd_at=(0, 1)))["reading"] == "holds"


def test_failed_call_is_not_holds():
    a = S.analyse_session(_session(fail_at=(200,)))
    assert a["failed"] == 1 and a["reading"] == "varies"


def test_garbage_detected():
    rows = _session()
    rows[50]["reply"] = "@@@@"
    rows[60]["tokens"][0]["logprob"] = None
    assert S.analyse_session(rows)["garbage"] == 2


def test_genie_rows_keyed_by_reply():
    rows = [{"id": f"p{i % 12}", "session": "G", "call": i, "status": "ok", "runtime": "genie",
             "reply": "b" if i == 120 else "a", "latency_ms": 5000.0} for i in range(300)]
    a = S.analyse_session(rows)
    assert a["reading"] == "late failures" and a["odd"] == 1


def test_run_writes_rows_and_temps(tmp_path):
    doc = {"requests": [{"id": f"p{k}", "length": 1400, "ids": [k]} for k in range(12)]}
    out = str(tmp_path / "A.jsonl")
    res = S.run(doc, "u", "A", 2, out, "npu", temp_every=12,
                caller=lambda url, ids: {"status": "ok", "tokens": [{"id": ids[0], "logprob": -0.1}], "latency_ms": 1.0},
                temp=lambda: {"cpu_max_c": 40.0, "npu_max_c": 39.0})
    rows = [json.loads(l) for l in open(out)]
    temps = [json.loads(l) for l in open(out.replace(".jsonl", ".temps.jsonl"))]
    assert res == {"ok": 24} and [r["call"] for r in rows] == list(range(24)) and [t["call"] for t in temps] == [0, 12]
    assert S.analyse(rows)["A"]["reading"] == "holds"


def test_prepare_cuts_lengths():
    doc = S.prepare({"sources": [{"source": s, "n_tokens": 2600, "ids": list(range(2600))} for s in range(6)]})
    assert sorted({len(r["ids"]) for r in doc["requests"]}) == [1400, 2500] and len(doc["requests"]) == 12
