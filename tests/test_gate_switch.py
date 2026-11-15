"""Gate stage 1 switches (reports/gate_plan.md): multi.bev.unsure_only, multi.bev.no_llm and merge_rule first_shown.
Unit checks of the rule, then real dev episodes on the mock backend, asserting on the emitted runs."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from fieldmind.multi import merge_rules as MR
from fieldmind.multi.agents import bev as bevmod

ROOT = Path(__file__).resolve().parent.parent
DEV = ROOT / "data/episodes_dev"
EPS = ("dev_B01_tube_leak", "dev_D01_high_cv_coal")


def H(ref, lo):
    return SimpleNamespace(case_ref=ref, log_odds=lo, confidence=round(1 / (1 + 2.718281828 ** -lo), 6), cause=ref,
                           supports=[], discriminator="", retired=False)


def test_first_shown_leads_with_the_first_live_non_flat_shown_case_only_when_belief_is_unsure():
    tie = [H("RCA-02", 1.0), H("RCA-05", 0.9), H("RCA-09", 0.2)]
    hyps, info = MR.first_shown(tie, ["RCA-09", "RCA-77", "RCA-05", "RCA-02"], frozenset({"RCA-09"}))
    assert [h["case_ref"] for h in hyps][:2] == ["RCA-05", "RCA-02"]          # flat skipped, not-live skipped
    assert info["rule"] == "first_shown" and info["regime"] == "tie" and info["model_led"]
    assert "shown order first" in info["why"]
    clear = [H("RCA-02", 2.0), H("RCA-05", 0.5)]
    hyps, info = MR.first_shown(clear, ["RCA-05", "RCA-02"], frozenset())
    assert [h["case_ref"] for h in hyps][:2] == ["RCA-02", "RCA-05"] and not info["model_led"]


def test_switches_know_the_new_ideas_off_by_default_and_refuse_bad_modes():
    sw = bevmod.switches({})
    assert sw["unsure_only"] == "off" and sw["no_llm"] == "off"
    assert bevmod.switches({"bev": {"unsure_only": True}})["unsure_only"] == "on"
    with pytest.raises(ValueError):
        bevmod.switches({"bev": {"no_llm": "maybe"}})
    assert "first_shown" in MR.RULES


def cfg(**kw):
    from run_demo import _deep_merge
    c = yaml.safe_load((ROOT / "configs/base.yaml").read_text())
    _deep_merge(c, yaml.safe_load((ROOT / "configs/v3.yaml").read_text()))
    c["llm"]["backend"] = "mock"
    rule = kw.pop("merge_rule", None)
    if rule:
        c["multi"]["merge_rule"] = rule
    c["multi"]["bev"].update(kw)
    return c


def run(c, ep):
    from bench.harness import Episode, run_episode
    return run_episode(Episode(DEV / ep), c, arch="multi")


def recs(r, **match):
    return [c for a in r["assessments"] for c in a["multi"]["compact"]
            if all(c.get(k) == v for k, v in match.items())]


def published(r):
    return [[h.get("case_ref") for h in a["hypotheses"]] for a in r["assessments"]]


def test_unsure_only_needs_split():
    from fieldmind.multi.agents.diagnostician import DiagnosticianAgent
    c = cfg(unsure_only="on")
    c["multi"]["split"] = False
    c["multi"]["split_on_change"] = False
    with pytest.raises(ValueError, match="unsure_only needs multi.split"):
        DiagnosticianAgent(None, c["agent"] | {"max_tokens": 60}, mcfg=c["multi"])


@pytest.fixture(scope="module")
def arms():
    if not (DEV / EPS[0]).exists():
        pytest.skip("dev episodes not generated")
    spec = {"off": {}, "gate_shadow": {"unsure_only": "shadow"}, "gate": {"unsure_only": "on"},
            "never": {"no_llm": "on"}, "trick": {"no_llm": "on", "merge_rule": "first_shown"}}
    return {(ep, k): run(cfg(**v), ep) for ep in EPS for k, v in spec.items()}


def test_the_gate_skips_only_on_clear_ticks_and_saves_calls(arms):
    for ep in EPS:
        off, on = arms[(ep, "off")], arms[(ep, "gate")]
        skips = recs(on, idea="unsure_only")
        assert skips and all(s["regime"] == "clear" and s["mode"] == "on" for s in skips)
        rule = {c["now_tick"]: c for c in recs(on, agent="rule")}
        assert all(rule[s["evidence_tick"]]["regime"] == "clear" for s in skips if s["evidence_tick"] in rule)
        made = {(c.get("side"), a["tick"]) for a in on["assessments"] for c in a["multi"]["compact"]
                if c.get("agent") == "diagnostician"}
        assert not ({(s["side"], s["evidence_tick"]) for s in skips} & made)        # a skipped side made no call
        assert on["diag_calls"] < off["diag_calls"]
        assert on["multi"]["bev"]["per_idea"]["unsure_only"]["used"] == len(skips)


def test_gate_shadow_changes_nothing_but_logs_the_would_be_skips(arms):
    for ep in EPS:
        off, sh = arms[(ep, "off")], arms[(ep, "gate_shadow")]
        assert published(sh) == published(off) and sh["diag_calls"] == off["diag_calls"]
        assert recs(sh, idea="unsure_only") and all(s["mode"] == "shadow" for s in recs(sh, idea="unsure_only"))


def test_never_and_trick_make_no_model_call_and_trick_leads_with_shown_order_on_some_unsure_tick(arms):
    for ep in EPS:
        never, trick = arms[(ep, "never")], arms[(ep, "trick")]
        assert never["diag_calls"] == 0 and trick["diag_calls"] == 0
        assert not any(c.get("model_led") for c in recs(never, agent="rule"))
        assert all(c["rule"] == "first_shown" for c in recs(trick, agent="rule"))
    assert any(c.get("model_led") for ep in EPS for c in recs(arms[(ep, "trick")], agent="rule"))
    for ep in EPS:                                                      # on clear ticks the trick publishes belief's order
        never, trick = arms[(ep, "never")], arms[(ep, "trick")]
        rn = {c["now_tick"]: c for c in recs(trick, agent="rule")}
        for a_n, a_t in zip(never["assessments"], trick["assessments"]):
            if rn.get(a_t["tick"], {}).get("regime") == "clear" and a_t["hypotheses"]:
                assert a_t["hypotheses"][0]["case_ref"] == a_n["hypotheses"][0]["case_ref"]
