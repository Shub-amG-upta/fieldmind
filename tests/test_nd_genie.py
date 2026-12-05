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


# M9-S52 (#26, length part): prompts cut to lengths up to 1,900 tokens, sent raw; cells varying by reply text.
import pytest  # noqa: E402


def fake_post(break_at=None):
    """detokenize: ids -> 'a.b.c'; tokenize: the inverse; break_at=(T) returns one wrong id for that length."""
    def post(path, body):
        if path == "/detokenize":
            return {"content": ".".join(map(str, body["tokens"]))}
        ids = [int(x) for x in body["content"].split(".")]
        if break_at is not None and len(ids) == break_at:
            ids[-1] += 1
        return {"tokens": ids}
    return post


IDS = {"sources": [{"source": k, "ids": list(range(k * 10_000, k * 10_000 + 2100))} for k in range(2)]}


def test_prepare_lengths_round_trips_every_cell_and_refuses_otherwise():
    doc = G.prepare_lengths(IDS, fake_post())
    assert len(doc["requests"]) == 2 * len(G.GENIE_LENGTHS) and max(r["length"] for r in doc["requests"]) == 1900
    r = next(x for x in doc["requests"] if x["id"] == "T75_s1")
    assert r["raw"] and r["prompt"].split(".") == [str(i) for i in range(10_000, 10_075)]
    with pytest.raises(ValueError):
        G.prepare_lengths(IDS, fake_post(break_at=330))
    with pytest.raises(ValueError):
        G.prepare_lengths({"sources": [{"source": 0, "ids": list(range(1500))}]}, fake_post())


def test_order_lengths_follows_the_pass_order():
    doc = G.prepare_lengths(IDS, fake_post())
    a = [r["length"] for r in G.order_lengths(doc, "A")["requests"]][::2]
    b = [r["length"] for r in G.order_lengths(doc, "B")["requests"]][::2]
    assert a == G.GENIE_LENGTHS and b == G.GENIE_LENGTHS[::-1]


class RawBoard(FakeBoard):
    def push_prompt(self, text):
        assert not text.startswith("<|begin_of_text|><|start_header_id|>user"), "raw text must not be wrapped again"
        self.current = text
        return True

    def generate(self, tag):
        n = self.calls.get(self.current, 0)
        self.calls[self.current] = n + 1
        return 0, f"[BEGIN]: reply to {len(self.current)}[END]", ""


def test_raw_requests_are_sent_unchanged_and_rows_carry_the_length(tmp_path):
    doc = G.order_lengths(G.prepare_lengths(IDS, fake_post()), "A")
    out = tmp_path / "g.jsonl"
    G.run({"requests": doc["requests"][:3]}, RawBoard(), "GA", 2, str(out))
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    assert len(rows) == 6 and rows[0]["length"] == 700 and all(r["status"] == "ok" for r in rows)


def lrow(sess, T, s, reply, status="ok", pt=None):
    return {"session": sess, "id": f"T{T}_s{s}", "length": T, "reply": reply, "status": status,
            "prompt_tokens": T if pt is None else pt}


def test_analyse_lengths_counts_cells_long_cells_failures_and_token_gap():
    rows = [lrow("P", 50, 0, "x"), lrow("P", 50, 0, "y"),          # short cell varies
            lrow("P", 700, 0, "x"), lrow("P", 700, 0, "z"),        # long cell varies
            lrow("P", 1900, 1, "x"), lrow("P", 1900, 1, "x", pt=1903),
            lrow("P", 1000, 1, None, status="error")]
    v = G.analyse_lengths(rows)["P"]
    assert (v["cells"], v["varying"], v["long_cells"], v["long_varying"]) == (3, 2, 2, 1)
    assert v["failed_calls"] == 1 and v["max_prompt_token_gap"] == 3


def test_genie_long_reading_outcomes_and_edges():
    p = lambda var, lv: {"varying": var, "long_varying": lv}            # noqa: E731
    assert G.genie_long_reading([p(0, 0), p(0, 0)]) == "Genie is repeatable up to 1,900 tokens"
    assert G.genie_long_reading([p(1, 0), p(0, 0)]) == "partial"          # a short cell varies once
    assert G.genie_long_reading([p(9, 4), p(5, 5)]) == "Genie varies on long prompts"
    assert G.genie_long_reading([p(9, 3), p(5, 5)]) == "partial"          # 3 is below MIN_VARY
    assert G.genie_long_reading([p(0, 0)]) == "incomplete"


# #26 SM8750 part: bundle / config / context options; the defaults must reproduce M9-S52 exactly.
def test_lengths_follow_the_context_and_the_default_is_m9_s52s():
    assert G.lengths_for() == G.GENIE_LENGTHS                     # 2,048: M9-S52's 11 lengths, same order
    l4 = G.lengths_for(4096)
    assert 2500 in l4 and len(l4) == 12 and l4[:4] == [700, 50, 1400, 160]
    ids = {"sources": [{"source": 0, "ids": list(range(2600))}]}
    assert max(r["length"] for r in G.prepare_lengths(ids, fake_post(), 4096)["requests"]) == 2500
    assert max(r["length"] for r in G.prepare_lengths(ids, fake_post())["requests"]) == 1900


def test_order_lengths_handles_a_2500_token_request_file():
    ids = {"sources": [{"source": k, "ids": list(range(2600))} for k in range(2)]}
    doc = G.prepare_lengths(ids, fake_post(), 4096)
    a = [r["length"] for r in G.order_lengths(doc, "A")["requests"]][::2]
    assert a == G.lengths_for(4096) and [r["length"] for r in G.order_lengths(doc, "B")["requests"]][::2] == a[::-1]


def test_the_m9_s52_request_file_orders_exactly_as_before():
    import json as _j
    doc = _j.load(open("reports/data/nd_genie_length_requests.json"))
    got = [r["id"] for r in G.order_lengths(doc, "A")["requests"]]
    want = [f"T{T}_s{s}" for T in G.GENIE_LENGTHS for s in range(6)]
    assert got == want


def test_board_uses_the_given_bundle_and_config(monkeypatch):
    seen = []
    class P:
        returncode, stdout, stderr = 0, "[BEGIN]: x[END]", ""
    monkeypatch.setattr(G, "_sh", lambda serial, cmd, timeout=0: (seen.append(cmd), P())[1])
    b = G.Board("s", "/data/local/tmp/other_bundle", "text-generator-cap60.json")
    b.generate("t1")
    assert "cd /data/local/tmp/other_bundle" in seen[0] and "-c text-generator-cap60.json" in seen[0]
    G.Board("s").generate("t2")
    assert f"cd {G.BUNDLE}" in seen[1] and f"-c {G.CONFIG}" in seen[1]


def test_board_library_paths_default_to_the_bundle_and_can_be_set(monkeypatch):
    """M9-48: the SM8750 bundle keeps its libraries elsewhere; the default command is unchanged."""
    seen = []
    monkeypatch.setattr(G, "_sh", lambda serial, cmd, timeout=0: seen.append(cmd) or type("P", (), {"returncode": 0, "stdout": "", "stderr": ""})())
    G.Board("s").generate("t")
    G.Board("s", "/b", "c.json", "/q/lib", "/q/dsp").generate("t")
    assert "LD_LIBRARY_PATH=/data/local/tmp/genie_bundle ADSP_LIBRARY_PATH=/data/local/tmp/genie_bundle " in seen[0]
    assert "cd /b && LD_LIBRARY_PATH=/q/lib ADSP_LIBRARY_PATH=/q/dsp ./genie-t2t-run -c c.json " in seen[1]


def test_run_logs_chip_temperature_every_12_calls(tmp_path):
    out = tmp_path / "S1.jsonl"
    doc = {"requests": [{"id": k, "prompt": f"prompt number {k}"} for k in range(12)]}
    G.run(doc, FakeBoard(), "S1", 3, str(out), temp=lambda: {"cpu_max_c": 50.0, "npu_max_c": 49.0})
    temps = [json.loads(l) for l in open(str(out).replace(".jsonl", ".temps.jsonl"))]
    assert [t["call"] for t in temps] == [0, 12, 24] and temps[1]["cpu_max_c"] == 50.0


# M9-S121: the cool hold (every call starts only at cpu_max_c <= hold_c)
def _temps(seq):
    it = iter(seq)
    last = [None]

    def temp():
        try:
            last[0] = next(it)
        except StopIteration:
            pass
        return {"cpu_max_c": last[0], "npu_max_c": None}
    return temp


def test_hold_waits_until_the_chip_is_at_or_below_the_limit_and_records_it(tmp_path):
    out = tmp_path / "c.jsonl"
    slept = []
    # call 1 starts at 90 -> waits 3 polls (85, 81, 80.0); the rest start at 79 / 80 (no wait). None counts as "not yet".
    temps = _temps([60.0, 90.0, 85.0, None, 80.0, 79.0, 80.0, 70.0])   # the first value is the every-N logger's (call 0)
    doc = {"requests": DOC["requests"][:2]}
    G.run(doc, FakeBoard(), "C", 2, str(out), temp=temps, temp_every=10**6, hold_c=80.0, sleep=slept.append, poll_s=5.0)
    rows = _rows(out)
    assert [r["start_cpu_c"] for r in rows] == [80.0, 79.0, 80.0, 70.0]
    assert [r["hold_wait_s"] for r in rows] == [15.0, 0.0, 0.0, 0.0] and slept == [5.0, 5.0, 5.0]
    assert all(r["start_cpu_c"] <= 80.0 for r in rows)


def test_no_hold_never_waits_but_can_log_every_start_temperature(tmp_path):
    out = tmp_path / "b.jsonl"
    slept = []
    G.run({"requests": DOC["requests"][:2]}, FakeBoard(), "B", 2, str(out), temp=_temps([60.0, 95.0, 99.0, 101.0, 97.0]),   # 60.0: the every-N logger's reading at call 0
          temp_every=10**6, temp_each_call=True, sleep=slept.append)
    rows = _rows(out)
    assert [r["start_cpu_c"] for r in rows] == [95.0, 99.0, 101.0, 97.0] and slept == []
    assert all(r["hold_wait_s"] == 0.0 for r in rows)


def test_default_rows_are_unchanged_by_the_hold_feature(tmp_path):
    out = tmp_path / "d.jsonl"
    G.run({"requests": DOC["requests"][:2]}, FakeBoard(), "D", 1, str(out), temp=_temps([50.0]), temp_every=10**6)
    assert all("start_cpu_c" not in r and "hold_wait_s" not in r for r in _rows(out))
