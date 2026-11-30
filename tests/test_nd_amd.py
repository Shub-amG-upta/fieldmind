"""ST-1amd (AMD NPU via FastFlowLM) client and scorer: outcomes on a fake OpenAI server, not formulas."""
import json

from bench import nd_amd as A

DOC = json.load(open("reports/data/nd_st1a_requests.json"))


def _resp(text, lps):
    return {"choices": [{"message": {"content": text},
                         "logprobs": {"content": [{"token": t, "logprob": lp, "top_logprobs": [{"token": t, "logprob": lp}]}
                                                  for t, lp in zip(text.split(), lps)]}}]}


def _poster(vary_ids=(), lp_only_ids=(), fail_ids=()):
    seen = {}

    def post(url, body):
        m = body["messages"]; key = (m[0]["content"] if len(m) == 2 else None, m[-1]["content"])
        n = seen.get(key, 0); seen[key] = n + 1
        pid = [q["id"] for q in DOC["requests"] if A.split_prompt(q["prompt"]) == key][0]
        if pid in fail_ids:
            raise OSError("server gone")
        text = "a b c" if not (pid in vary_ids and n % 2) else "a b d"
        lp = [-0.1, -0.2, -0.3] if not (pid in lp_only_ids and n % 2) else [-0.1, -0.2, -0.30001]
        return _resp(text, lp)
    return post


def _run(tmp_path, name, **kw):
    p = tmp_path / f"{name}.jsonl"
    A.run(DOC, "http://x", "llama3.2:3b", name, 4, str(p), poster=_poster(**kw))
    return A.load(str(p))


def test_split_keeps_fixed_date_and_user_text():
    long = [q for q in DOC["requests"] if q["id"] == "T1400"][0]
    sy, us = A.split_prompt(long["prompt"])
    assert "Today Date: 23 Sep 2023" in sy and us.startswith("You are a helpful AI chatbot")
    assert A.split_prompt(DOC["requests"][0]["prompt"])[0] is None          # agent prompt: plain user text


def test_prompt_file_is_22_distinct_with_answer_caps():
    assert len({q["prompt"] for q in DOC["requests"]}) == 22
    assert {q["max_tokens"] for q in DOC["requests"]} == {60, 16}


def test_body_is_greedy_with_logprobs():
    b = A.body("m", "s", "u")
    assert b["temperature"] == 0 and b["seed"] == 0 and b["max_tokens"] == 16 and b["logprobs"] and b["top_logprobs"] == 5


def test_holds(tmp_path):
    assert A.arm_reading([_run(tmp_path, "N")])["reading"] == "holds"


def test_text_varies(tmp_path):
    r = A.arm_reading([_run(tmp_path, "N", vary_ids=("A2",))])
    assert r["reading"] == "varies" and r["files"][0]["text"]["varying"] == 1


def test_logprob_only_is_separated(tmp_path):
    r = A.arm_reading([_run(tmp_path, "N", lp_only_ids=("T1900",))])
    assert r["reading"] == "varies (log-probabilities only)" and r["files"][0]["text"]["varying"] == 0


def test_failures_are_fails_not_holds(tmp_path):
    assert A.arm_reading([_run(tmp_path, "N", fail_ids=("A0",))])["reading"] == "fails"


def test_two_process_arm_varies_if_either_file_varies(tmp_path):
    a = _run(tmp_path, "P1"); b = _run(tmp_path, "P2", vary_ids=("A19",))
    assert A.arm_reading([a, b])["reading"] == "varies"


def test_study_reading_names_varying_arm(tmp_path):
    arms = {"N_a": A.arm_reading([_run(tmp_path, "N_a")]), "P": A.arm_reading([_run(tmp_path, "P", vary_ids=("T1400",))])}
    assert A.study_reading(arms) == "the AMD NPU varies (P)"


def test_empty_arm_is_fails():
    assert A.arm_reading([[]])["reading"] == "fails"


def test_text_level_without_logprobs_still_scores(tmp_path):
    rows = [{**r, "tokens": []} for r in _run(tmp_path, "N", vary_ids=("A7",))]
    assert A.arm_reading([rows])["reading"] == "varies"


def test_driver_arm_subset_keeps_registered_order():
    import importlib.util
    import os
    import pytest
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "nd", "run_st1a_amd.py")
    spec = importlib.util.spec_from_file_location("run_st1a_amd", p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.select_arms("P,L,N_b,N_a") == [("N_a", 10, 1, False), ("N_b", 10, 1, False), ("L", 30, 1, False), ("P", 10, 2, False)]
    assert [a[0] for a in m.select_arms(None)] == ["N_a", "N_b", "L", "P", "H"]
    with pytest.raises(SystemExit):
        m.select_arms("N_a,X")


def test_http_error_records_the_server_text(tmp_path):
    import io
    import urllib.error
    def poster(url, b):
        raise urllib.error.HTTPError(url, 500, "Internal Server Error", {}, io.BytesIO(b"npu boom"))
    out = tmp_path / "x.jsonl"
    A.run({"requests": [{"id": "a", "prompt": "hi"}]}, "u", "m", "s", 1, str(out), poster=poster)
    r = A.load(str(out))[0]
    assert r["status"] == "error" and r["error_body"] == "npu boom"
