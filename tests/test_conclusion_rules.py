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
