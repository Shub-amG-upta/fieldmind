"""bench.conclusion_rules: the RATE-fact rewrite, on the 819 real prompts of the conclusion set. Outcomes, not
formulas: what the rewritten prompt contains, line by line."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from bench import conclusion_rules as R

ROOT = Path(__file__).resolve().parent.parent
REQ = ROOT / "reports/data/conclusion_requests_boiler.json"


@pytest.fixture(scope="module")
def prompts():
    return [r["prompt"] for r in json.loads(REQ.read_text())["requests"]]


def _facts(p):
    return p.split("FACTS:\n", 1)[1].split("\n\n", 1)[0].split("\n")


def test_only_rate_lines_change_and_every_other_byte_is_identical(prompts):
    changed = 0
    for p in prompts:
        c = R.conclusion_form(p)
        a, b = p.split("\n"), c.split("\n")
        assert len(a) == len(b)
        for x, y in zip(a, b):
            if x != y:
                assert R.rate_key(x) is not None and "[RATE/" in x        # only RATE fact lines move
                assert y.split("] ", 1)[0] == x.split("] ", 1)[0]       # line number and [RATE/SEV] kept
                changed += 1
        if not R.has_rate(p):
            assert c == p                                                # no RATE fact: byte-identical
    assert changed > 400


def test_every_rate_line_in_the_set_has_a_rule_and_is_rewritten(prompts):
    keys = {R.rate_key(ln) for p in prompts for ln in _facts(p)} - {None}
    assert keys == set(R.RULES)                                          # all seven kinds occur, all have rules
    for p in prompts:
        for ln in _facts(R.conclusion_form(p)):
            assert R.rate_key(ln) is None                                # no description survives


def test_no_rewritten_line_holds_a_case_id_or_a_word_of_a_single_case_title(prompts):
    banned = R.banned_words()
    assert {"pump", "load", "feeder", "recirculation", "spray"} <= set(banned)   # the rule is live
    for p in prompts:
        for x, y in zip(p.split("\n"), R.conclusion_form(p).split("\n")):
            if x != y:
                assert not re.search(r"RCA-\d", y)
                assert not R._words(y.split("] ", 1)[1]) & set(banned), y


def test_every_rule_lists_several_causes_each_cited_to_the_case_study_pdf():
    for key, rule in R.RULES.items():
        assert len(rule["causes"]) >= 3, key                             # never a single cause
        for text, cite in rule["causes"]:
            assert text and re.fullmatch(r"Case (1[0-8]|[1-9]) s(5|5\.1|6)\b.*", cite), (key, cite)
            for n in re.findall(r"Case (\d+)", cite):
                assert 1 <= int(n) <= 18


def test_directions_agree_with_the_claude_md_sign_list():
    s = {k: R.sentence(k) for k in R.RULES}
    # tube leak -> bed COOLS: no bed-rise sentence names a leak
    for k in (("bed_temp_avg", "short", "UP"), ("bed_temp_avg", "long", "UP")):
        assert "leak" not in s[k]
    # fuel availability capped -> pressure SAGS: both pressure-fall sentences name a coal shortfall
    for k in (("drum_pressure", "short", "DOWN"), ("drum_pressure", "long", "DOWN")):
        assert "coal flow" in s[k]
    # load up -> swell (level rises), load down -> shrink (level falls): the source's opposite claims are left out,
    # so no level sentence names shrink, swell or a load change
    for k in (("drum_level", "short", "DOWN"), ("drum_level", "short", "UP")):
        assert not re.search(r"shrink|swell|load", s[k])
    # rising and falling words match the key
    for (tag, _, d), text in s.items():
        assert (" rising" in text or "creeping up" in text) if d == "UP" else (" falling" in text or "sagging" in text)


def test_a_rate_line_without_a_rule_is_left_unchanged():
    line = "2. [RATE/WATCH] steam_flow +1.20 TPH/min sustained 5 min (noise MAD 0.30)"
    assert R.rate_key(line) == ("steam_flow", "short", "UP") and R.rewrite_line(line) == line
    assert R.rewrite_line("1. [LIMIT/ALARM] drum_level 18.0 % below 20.0") == "1. [LIMIT/ALARM] drum_level 18.0 % below 20.0"


# ---- the conclusion form in bench/reading_test.py ------------------------------------------------------------
import math  # noqa: E402
from types import SimpleNamespace  # noqa: E402

from bench import echo_causes as C  # noqa: E402
from bench import echo_test as E  # noqa: E402
from bench import reading_test as RT  # noqa: E402


@pytest.fixture(scope="module")
def doc():
    return json.loads(REQ.read_text())


def test_the_conclusion_per_case_prompt_differs_from_per_case_only_in_rate_lines(doc):
    n = 0
    for r in doc["requests"][:200]:
        for line in RT.case_texts(r["prompt"]):
            a = RT.per_case_prompt(RT.form_prompt(r["prompt"], "per_case"), line).split("\n")
            b = RT.per_case_prompt(RT.form_prompt(r["prompt"], "conclusion"), line).split("\n")
            assert len(a) == len(b)
            diff = [(x, y) for x, y in zip(a, b) if x != y]
            assert all(R.rate_key(x) for x, _ in diff) and bool(diff) == R.has_rate(r["prompt"])
            n += len(diff)
    assert n > 0


class _Fake:
    """policy(form, req, case id) -> p(yes). Knows which request and case each per-case prompt came from."""

    def __init__(self, doc, policy):
        self.policy, self.calls = policy, 0
        self.key = {}
        for r in doc["requests"]:
            cases = E.case_lines(r["prompt"])
            for f in RT.PER_CASE_FORMS:
                for line in RT.case_texts(r["prompt"]):
                    self.key[RT.per_case_prompt(RT.form_prompt(r["prompt"], f), line)] = (f, r, cases[line])

    def generate(self, prompt, **kw):
        self.calls += 1
        f, r, cid = self.key[prompt]
        py = self.policy(f, r, cid)
        tp = [{"token": "yes", "logprob": math.log(py), "top": [("yes", math.log(py)), ("no", math.log(1 - py))]}]
        return SimpleNamespace(status="ok", text="yes" if py > 0.5 else "no", model="fake.gguf", prefill_tokens=1,
                               decode_tokens=1, latency_ms=1.0, token_probs=tp)


def _in_group(r, cid):
    return bool(C._right(r, cid)[1])


def _rows(doc, tmp_path, policies):
    out = tmp_path / "pc.jsonl"
    for label, pol in policies.items():
        fake = _Fake(doc, pol)
        for f in RT.PER_CASE_FORMS:
            RT.run_per_case(doc, fake, str(out), label, form=f)
    return [json.loads(x) for x in out.read_text().splitlines()]


def test_a_model_that_reads_only_conclusions_raises_the_signal_and_a_form_blind_model_shows_no_effect(doc, tmp_path):
    d = {**doc, "requests": doc["requests"][:300]}
    reader = lambda f, r, cid: (0.9 if _in_group(r, cid) else 0.1) if f == "conclusion" and R.has_rate(r["prompt"]) else 0.5  # noqa: E731
    blind = lambda f, r, cid: 0.9 if _in_group(r, cid) else 0.1                                            # noqa: E731
    rows = _rows(d, tmp_path, {"reader": reader, "blind": blind})
    s = RT.score_conclusion(d, rows, ["reader", "blind"], 200, 1)
    rd = s["rate"]["reader"]
    assert rd["auc"]["a"] == 0.5 and rd["auc"]["b"] == 1.0 and rd["auc"]["diff"] == 0.5
    assert rd["reading"] == "raises the signal" and rd["top_pick"]["diff"] > 0
    assert s["no_rate"]["reader"]["auc"]["diff"] == 0.0 and s["no_rate"]["reader"]["reading"] == "no effect"
    assert s["rate"]["blind"]["reading"] == "no effect" and s["rate"]["blind"]["auc"]["diff"] == 0.0
    assert s["overall"] == "per arm: reader raises the signal, blind no effect"
    assert s["rate"]["requests"] + s["no_rate"]["requests"] == 300 and s["rate"]["requests"] > 50
    only = RT.score_conclusion(d, [x for x in rows if x["label"] == "reader"], ["reader"], 200, 1)
    assert only["overall"] == "confirmed: conclusion form raises the signal"


def test_the_two_forms_share_one_file_and_a_rerun_sends_nothing(doc, tmp_path):
    d = {**doc, "requests": doc["requests"][:20]}
    out = tmp_path / "pc.jsonl"
    fake = _Fake(d, lambda f, r, cid: 0.7)
    for f in RT.PER_CASE_FORMS:
        RT.run_per_case(d, fake, str(out), "x", form=f)
    n = fake.calls
    assert n == len(RT.PER_CASE_FORMS) * sum(len(RT.case_texts(r["prompt"])) for r in d["requests"])
    for f in RT.PER_CASE_FORMS:
        assert RT.run_per_case(d, fake, str(out), "x", form=f) == {}
    assert fake.calls == n
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    assert len(RT.per_case_records(d, rows, "per_case")["x"]) == len(RT.per_case_records(d, rows, "conclusion")["x"]) == 20


@pytest.mark.parametrize("diff, ci, want", [
    (0.12, [0.03, 0.20], "raises the signal"),
    (0.10, [0.001, 0.19], "raises the signal"),
    (0.12, [-0.01, 0.25], "undetermined"),      # interval reaches 0
    (0.08, [0.02, 0.12], "undetermined"),       # below +0.10 and not inside +-0.05
    (0.00, [-0.04, 0.04], "no effect"),
    (0.00, [-0.06, 0.04], "undetermined"),      # reaches outside -0.05
    (-0.20, [-0.30, -0.10], "undetermined"),    # a drop is neither reading
])
def test_the_reading_rule_at_its_edges(diff, ci, want):
    assert RT._conc_reading({"diff": diff, "diff_ci95": ci}) == want
