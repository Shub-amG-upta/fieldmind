"""bench.nd_genie (task #8): the Genie runner and its analysis, against a fake board (no device needed)."""
from __future__ import annotations

import json

from bench import nd_genie as G

DOC = {"requests": [{"id": i, "prompt": f"prompt number {i}"} for i in range(4)]}


class FakeBoard:
    """Answers each prompt with a fixed text; `wobble` maps a request id to the call indices that answer differently."""

    def __init__(self, wobble=None, push_ok=True):
        self.wobble, self.push_ok = wobble or {}, push_ok
        self.calls: dict = {}
        self.current = None
        self.tags = set()

    def sha256(self, name):
        return "cfgsha"

    def push_prompt(self, text):
        assert text.startswith("<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\n")
        assert text.endswith("<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n")
        self.current = text
        return self.push_ok

    def generate(self, tag):
        assert tag not in self.tags, "a profile file name was reused"
        self.tags.add(tag)
        rid = int(self.current.split("prompt number ")[1].split("<|eot_id|>")[0])
        n = self.calls.get(rid, 0)
        self.calls[rid] = n + 1
        reply = f"answer {rid}" + (" (other)" if n in self.wobble.get(rid, ()) else "")
        return 0, f"Using libGenie.so\n\n[PROMPT]: ...\n\n[BEGIN]: {reply}[END]\n\n", ""

    def profile(self, tag):
        return {"prompt_tokens": 10, "gen_tokens": 3}


def _rows(path):
    return [json.loads(ln) for ln in open(path)]


def test_prompt_wraps_one_user_turn_and_parse_reads_between_the_markers():
    t = G.prompt_text({"prompt": "Hello"})
    assert t.count("Hello") == 1 and t.count("<|start_header_id|>") == 2
    assert G.parse_reply("x\n[BEGIN]: {\"a\": 1}[END]\n") == '{"a": 1}'
    assert G.parse_reply("no markers here") is None
    assert G.parse_reply("[BEGIN]: cut off, no end") is None


def test_a_steady_runtime_reads_fully_identical(tmp_path):
    out = tmp_path / "s.jsonl"
    assert G.run(DOC, FakeBoard(), "S1", 5, str(out)) == {"ok": 20}
    a = G.analyse(_rows(out))["S1"]
    assert a["reply_identical_share"] == 1.0 and a["reply_pairs_differing"] == 0 and a["reply_pairs"] == 40
    assert a["prompts_varying"] == 0 and a["calls_failed"] == 0


def test_one_wobbling_call_marks_its_prompt_and_four_of_its_ten_pairs(tmp_path):
    out = tmp_path / "w.jsonl"
    G.run(DOC, FakeBoard(wobble={2: {3}}), "S1", 5, str(out))
    a = G.analyse(_rows(out))["S1"]
    assert a["prompts_varying"] == 1 and a["reply_identical_share"] == 0.75
    assert a["reply_pairs_differing"] == 4 and a["distinct_replies_per_prompt"]["2"] == 2


def test_a_failed_push_is_an_error_row_not_an_answer_and_a_rerun_resumes(tmp_path):
    out = tmp_path / "f.jsonl"
    assert G.run(DOC, FakeBoard(push_ok=False), "S1", 2, str(out)) == {"error": 8}
    a = G.analyse(_rows(out))["S1"]
    assert a["calls_ok"] == 0 and a["calls_failed"] == 8 and a["reply_identical_share"] is None
    out2 = tmp_path / "r.jsonl"
    G.run(DOC, FakeBoard(), "S1", 2, str(out2))
    b = FakeBoard()
    assert G.run(DOC, b, "S1", 3, str(out2)) == {"ok": 4} and sum(b.calls.values()) == 4   # only rep 2 is new
