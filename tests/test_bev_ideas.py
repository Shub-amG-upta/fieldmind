"""bev ideas (reports/bev_ideas.md): one switch per bev-decider use.

Assertions are on what an episode publishes, on the board and on the logged
records, never on the arithmetic that produced them. The bev backends here are
mocks in bev-decide's /v1/systemone format: plumbing and rules, not bev.
"""
import json
from pathlib import Path

import pytest
import yaml

from fieldmind.multi.agents import bev as bevmod
from fieldmind.multi.agents.bev import BevAgent, check_answers
from fieldmind.multi.blackboard import Blackboard
from fieldmind.multi.lanes import SimLane
from fieldmind.multi.scheduler import Scheduler
from fieldmind.runtime.llm_backend import LLMReply, MockBackend, call_record

ROOT = Path(__file__).resolve().parent.parent
DEV = ROOT / "data/episodes_dev"
EP = "dev_A01_fcv_seize"
needs_dev = pytest.mark.skipif(not (DEV / EP).exists(), reason="dev episodes not generated")


def cfg_with(overlay="bev3.yaml", backend="mock", decider=False, **switches):
    """bev3.yaml (v3 + the bev lane), the decider off unless asked, the bev
    placement key added, and the given bev switches."""
    from run_demo import _deep_merge
    cfg = yaml.safe_load((ROOT / "configs/base.yaml").read_text())
    _deep_merge(cfg, yaml.safe_load((ROOT / "configs" / overlay).read_text()))
    cfg["llm"]["backend"] = backend
    cfg["agent"]["log_prompts"] = True
    cfg["multi"]["decider"]["enabled"] = decider
    cfg["multi"]["fixed_placement"]["bev"] = "bev"
    cfg["multi"]["bev"].update(switches)
    return cfg


def run(cfg, ep=EP):
    from bench.harness import Episode, run_episode
    return run_episode(Episode(DEV / ep), cfg, arch="multi")


def records(run_, agent, idea=None):
    return [c for a in run_["assessments"] for c in (a.get("multi") or {}).get("compact", [])
            if c.get("agent") == agent and (idea is None or c.get("idea") == idea)]


def published(run_):
    return [([h.get("case_ref") for h in a["hypotheses"]], [x["id"] for x in a["actions"]])
            for a in run_["assessments"]]


def published_full(run_):
    """Every published assessment field (llm_invoked, escalate, confidence,
    unexplained, state, ...) except the model envelopes, the multi telemetry
    and the wall-clock fields. Shadow must leave all of it unchanged
    (review finding 1: a narrower comparison missed llm_invoked)."""
    drop = {"envelopes", "multi", "tick_latency_ms", "deadline_miss"}
    return [{k: v for k, v in a.items() if k not in drop} for a in run_["assessments"]]


# ------------------------------------------------------------- switches
def test_switches_read_yaml_bools_and_refuse_anything_else():
    sw = bevmod.switches({"bev": {"explain": False, "first": "shadow", "actions": True}})
    assert sw["explain"] == "off" and sw["first"] == "shadow" and sw["actions"] == "on"
    assert all(sw[k] == "off" for k in bevmod.IDEAS if k not in ("explain", "first", "actions"))
    with pytest.raises(ValueError, match="must be one of"):
        bevmod.switches({"bev": {"explain": "maybe"}})
    with pytest.raises(ValueError, match="unknown key"):
        bevmod.switches({"bev": {"explian": "on"}})


def test_base_yaml_has_every_switch_off():
    cfg = yaml.safe_load((ROOT / "configs/base.yaml").read_text())
    assert set(bevmod.switches(cfg["multi"]).values()) == {"off"}


@pytest.mark.parametrize("idea", ["first", "rt_fallback"])
def test_first_threshold_has_no_default_when_on(idea):
    cfg = cfg_with(**{idea: "on"})
    with pytest.raises(ValueError, match="first_threshold"):
        BevAgent(MockBackend(), cfg["multi"])
    BevAgent(MockBackend(), cfg_with(**{idea: "shadow"})["multi"])     # shadow needs none
    cfg["multi"]["bev"]["first_threshold"] = 0.6
    BevAgent(MockBackend(), cfg["multi"])


# ---------------------------------------------------------- answer check
SPEC = {"c": {"type": "choice", "options": ["A", "B"]}, "y": {"type": "noul", "options": []}}
GOOD = {"c": {"type": "choice", "choice": "B", "probabilities": {"A": 0.3, "B": 0.7}},
        "y": {"type": "noul", "noul": 0.2}}


def test_check_answers_ranks_choices_and_keeps_yes_no():
    ok, why, out = check_answers(GOOD, SPEC)
    assert ok, why
    assert out["c"]["ranking"] == ["B", "A"] and out["y"]["p"] == 0.2


@pytest.mark.parametrize("bad, why", [
    ({"c": GOOD["c"]}, "asked"),                                            # a question unanswered
    ({**GOOD, "z": GOOD["y"]}, "asked"),                                    # an extra answer
    ({**GOOD, "c": {**GOOD["c"], "choice": "Z"}}, "not offered"),
    ({**GOOD, "c": {**GOOD["c"], "probabilities": {"A": 0.3, "Z": 0.7}}}, "probabilities"),
    ({**GOOD, "c": {**GOOD["c"], "probabilities": {"A": 1.3, "B": 0.7}}}, "probability"),
    ({**GOOD, "y": {"type": "noul", "noul": True}}, "P\\(yes\\)"),
    ({**GOOD, "y": {"type": "noul", "noul": 1.5}}, "P\\(yes\\)"),
    ({**GOOD, "y": {"type": "choice"}}, "not a noul"),
])
def test_check_answers_rejects_the_whole_reply_for_one_bad_question(bad, why):
    ok, msg, out = check_answers(bad, SPEC)
    assert not ok and out == {}
    assert __import__("re").search(why, msg), msg


# ------------------------------------------------------------- lanes
def lanes():
    return [SimLane("npu", MockBackend(), 909, 13.9), SimLane("cpu", MockBackend(), 126, 42),
            SimLane("bev", MockBackend(), 909, 13.9, kind="decider")]


def test_bev_jobs_go_to_the_bev_lane_by_the_explicit_bev_key():
    s = Scheduler(lanes(), {"placement": "fixed",
                            "fixed_placement": {"diag_water": "npu", "bev": "bev"}})
    assert s.choose_lane(s.new_job("bev_actions", 0, 3, 0, 0.0), 300).name == "bev"
    s2 = Scheduler(lanes(), {"placement": "fixed", "fixed_placement": {"diag_water": "npu"}})
    with pytest.raises(KeyError, match="no lane"):
        s2.choose_lane(s2.new_job("bev_actions", 0, 3, 0, 0.0), 300)
    with pytest.raises(ValueError, match="wrong kind"):
        Scheduler(lanes(), {"placement": "fixed", "fixed_placement": {"bev": "npu"}})
    ef = Scheduler(lanes(), {"placement": "earliest_finish"})
    ef.lanes[2].free_at = 1e9                       # bev lane busy: still the only one
    assert ef.choose_lane(ef.new_job("bev_first", 0, 3, 0, 0.0), 300).name == "bev"


def test_server_timings_reach_the_call_record_only_from_bev():
    assert "server" not in call_record(LLMReply(text="x"))
    r = LLMReply(text="x", server_timings={"tokenize_ms": 1.0, "decode_ms": 20.0, "head_ms": 0.5})
    assert call_record(r)["server"] == {"tokenize_ms": 1.0, "decode_ms": 20.0, "head_ms": 0.5}


def test_mock_bev_answers_every_question_repeatably():
    m = MockBackend()
    hint = {"bev": {"c": {"type": "choice", "options": ["A", "B", "C"], "instructions": "q"},
                    "y": {"type": "noul", "options": [], "instructions": "q2"}}}
    a = json.loads(m.generate("{}", role="decider", mock_hint=hint).text)["answers"]
    b = json.loads(m.generate("{}", role="decider", mock_hint=hint).text)["answers"]
    assert a == b and a["c"]["choice"] == "A" and 0 <= a["y"]["noul"] <= 1
    ok, why, _ = check_answers(a, {k: {"type": v["type"], "options": v["options"]}
                                   for k, v in hint["bev"].items()})
    assert ok, why


# ------------------------------------------------------- orchestrator
def test_a_bev_switch_needs_a_bev_lane_and_its_placement_key():
    from bench.harness import build_multi_agent
    cfg = cfg_with(actions="shadow")
    del cfg["multi"]["fixed_placement"]["bev"]
    with pytest.raises(ValueError, match="fixed_placement.bev"):
        build_multi_agent(cfg, [])
    cfg = cfg_with(overlay="v3.yaml", actions="shadow")      # v3 has no bev lane
    del cfg["multi"]["fixed_placement"]["bev"]
    with pytest.raises(ValueError, match="kind 'decider'"):
        build_multi_agent(cfg, [])
    cfg = cfg_with(overlay="v3.yaml", clear_skip="on")       # code only: no lane needed
    del cfg["multi"]["fixed_placement"]["bev"]
    build_multi_agent(cfg, [])


def test_lockstep_only_ideas_refuse_real_time():
    from bench.harness import build_multi_agent
    orch = build_multi_agent(cfg_with(actions="shadow"), [])[0]
    orch.gate.merge_rule = "model"
    orch.diag.split = orch.diag.on_change = True
    with pytest.raises(NotImplementedError, match="lockstep only"):
        orch.start_realtime(object())


# ------------------------------------------------- commit 3: telemetry
def test_nested_steps_are_timed_exclusively():
    import time
    from fieldmind.agent.world_model import WorldModel
    bb = Blackboard(WorldModel(), audit=True)
    with bb.step("scheduler"):
        time.sleep(0.02)
        with bb.step("diagnostician"):
            time.sleep(0.05)
    stage, audit = bb.take_stage_ms()
    assert 50 <= stage["diagnostician"] < 80
    assert 20 <= stage["scheduler"] < 45            # the child's 50 ms are not the scheduler's
    assert audit >= 0 and bb.take_stage_ms() == ({}, 0.0)


class SleepyMock(MockBackend):
    """The mock's latency_ms is NOMINAL (it adds 5 ms it never spends); this
    one really spends what it reports, so step times can be checked against it."""

    def generate(self, prompt, role="generic", max_tokens=512, mock_hint=None):
        import time
        t0 = time.perf_counter()
        time.sleep(0.004)
        r = super().generate(prompt, role, max_tokens, mock_hint)
        r.latency_ms = (time.perf_counter() - t0) * 1000
        return r


from fieldmind.runtime.llm_backend import register_backend  # noqa: E402
register_backend("mock_sleepy", SleepyMock)


@pytest.fixture(scope="module")
def timed_run():
    if not (DEV / EP).exists():
        pytest.skip("dev episodes not generated")
    return run(cfg_with(decider=True, backend="mock_sleepy"))


def test_stage_times_cover_each_call_and_fit_inside_the_tick(timed_run):
    model_ticks = 0
    for a in timed_run["assessments"]:
        m = a["multi"]
        st = m["stage_ms"]
        assert sum(st.values()) + m["audit_ms"] <= m["tick_ms"] + 1.0
        for agent in ("diagnostician", "decider"):
            calls = [c["latency_ms"] for e in a["envelopes"] if e["agent"] == agent
                     for c in e.get("calls", [])]
            if calls:
                model_ticks += 1
                # the step wraps the call: the backend's own latency is inside it
                assert st[agent] >= sum(calls) - 0.5, (a["tick"], agent, st[agent], calls)
    assert model_ticks > 10


def test_lane_wall_busy_is_the_sum_of_its_calls(timed_run):
    lanes_ = {l["lane"]: l for l in timed_run["multi"]["lanes"]}
    by_lane = {}
    for a in timed_run["assessments"]:
        for e in a["envelopes"]:
            for c in e.get("calls", []):
                lane = "bev" if e["agent"] == "decider" else "npu" if e["agent"] == "diagnostician" else "cpu"
                by_lane[lane] = by_lane.get(lane, 0.0) + c["latency_ms"] / 1000
    for lane, s in by_lane.items():
        assert abs(lanes_[lane]["wall_busy_s"] - s) < 1e-3, lane
    summ = timed_run["multi"]["stage_ms"]
    assert summ["sensor"]["n"] == len(timed_run["assessments"])


# ----------------------------------------------- commit 4: clear_skip
@pytest.fixture(scope="module")
def skip_runs():
    if not (DEV / EP).exists():
        pytest.skip("dev episodes not generated")
    out = {}
    for ep in ("dev_B01_tube_leak", "dev_D01_high_cv_coal"):
        for mode in ("off", "shadow", "on"):
            out[(ep, mode)] = run(cfg_with(clear_skip=mode), ep)
    return out


def _rule(run_):
    return {c["now_tick"]: c for c in records(run_, "rule")}


def test_clear_skip_skips_only_on_clear_ticks_and_makes_no_call_for_that_side(skip_runs):
    n = 0
    for ep in ("dev_B01_tube_leak", "dev_D01_high_cv_coal"):
        r = skip_runs[(ep, "on")]
        rule = _rule(r)
        for a in r["assessments"]:
            for s in [c for c in a["multi"]["compact"] if c.get("idea") == "clear_skip"]:
                n += 1
                assert rule[a["tick"]]["regime"] == "clear"
                assert not rule[a["tick"]]["model_led"]
                sides = [c.get("side") for c in a["multi"]["compact"] if c.get("agent") == "diagnostician"]
                assert s["side"] not in sides                       # no call for it
                merges = [c for c in a["multi"]["compact"] if c.get("agent") == "merge"]
                assert all(s["side"] not in m["order"] for m in merges)   # and no stale re-use
    assert n > 0


def test_clear_skip_saves_calls_and_shadow_changes_nothing(skip_runs):
    for ep in ("dev_B01_tube_leak", "dev_D01_high_cv_coal"):
        off, sh, on = (skip_runs[(ep, m)] for m in ("off", "shadow", "on"))
        assert published_full(sh) == published_full(off)
        assert sh["diag_calls"] == off["diag_calls"]
        assert len(records(sh, "bev", "clear_skip")) > 0                 # would-skips logged
        assert on["diag_calls"] < off["diag_calls"]
        assert on["multi"]["bev"]["per_idea"]["clear_skip"]["used"] == len(records(on, "bev", "clear_skip"))


# -------------------------------------------------- commit 5: explain
class LastOptionBev(MockBackend):
    """bev picks the LAST option of every choice and says yes to every
    yes/no; everything else is the plain mock."""

    def generate(self, prompt, role="generic", max_tokens=512, mock_hint=None):
        if role != "decider" or "bev" not in (mock_hint or {}):
            return super().generate(prompt, role, max_tokens, mock_hint)
        ans = {}
        for qid, q in mock_hint["bev"].items():
            if q["type"] == "noul":
                ans[qid] = {"type": "noul", "noul": 0.9}
            else:
                k = q["options"]
                ans[qid] = {"type": "choice", "choice": k[-1],
                            "probabilities": {o: (0.8 if o == k[-1] else 0.2 / max(1, len(k) - 1)) for o in k}}
        return LLMReply(text=json.dumps({"answers": ans}), backend="mock", model="mock-0",
                        prefill_tokens=None, decode_tokens=0)


class DownBev(MockBackend):
    """bev-decide unreachable; Llama and Gemma answer as the plain mock."""

    def generate(self, prompt, role="generic", max_tokens=512, mock_hint=None):
        if role == "decider":
            return LLMReply(text="", status="error", error="connection: refused", backend="mock",
                            model="mock-0", prefill_tokens=None, decode_tokens=None)
        return super().generate(prompt, role, max_tokens, mock_hint)


register_backend("mock_lastbev", LastOptionBev)
register_backend("mock_downbev", DownBev)
EXPLAIN_EP = "dev_A01_fcv_seize"     # sides show several facts (B01 shows one)


@pytest.fixture(scope="module")
def explain_runs():
    if not (DEV / EXPLAIN_EP).exists():
        pytest.skip("dev episodes not generated")
    return {m: run(cfg_with(explain=m), EXPLAIN_EP) for m in ("off", "shadow", "on")} | {
        "last": run(cfg_with(explain="on", backend="mock_lastbev"), EXPLAIN_EP),
        "down": run(cfg_with(explain="on", backend="mock_downbev"), EXPLAIN_EP)}


def test_explain_shadow_publishes_exactly_off_and_logs_bevs_picks(explain_runs):
    off, sh = explain_runs["off"], explain_runs["shadow"]
    assert published_full(sh) == published_full(off) and sh["diag_calls"] == off["diag_calls"]
    recs = records(sh, "bev", "explain")
    assert len(recs) == sh["diag_calls"] and all(r["status"] == "ok" and "cite_agreement" in r for r in recs)


def test_explain_on_asks_llama_for_the_ranking_only(explain_runs):
    envs = [e for a in explain_runs["on"]["assessments"] for e in a["envelopes"]
            if e["agent"] == "diagnostician"]
    assert envs
    for e in envs:
        assert '{"r":[<case line>,...]}' in e["prompt"] and '"sep"' not in e["prompt"]
        assert set(json.loads(e["raw_reply"])) == {"r"}


def test_explain_on_publishes_bevs_citations_through_the_gate(explain_runs):
    from bench.evaluator import evaluate
    r = explain_runs["last"]
    n = 0
    for a in r["assessments"]:
        comp = a["multi"]["compact"]
        for rec in [c for c in comp if c.get("idea") == "explain" and c.get("answers")]:
            expanded = [c for c in comp if c.get("agent") == "diagnostician"
                        and c.get("side") == rec["side"]]
            assert expanded and expanded[0]["answer"] == rec["composed"]   # the gate expanded the rebuilt answer
            for line, cites in rec["composed"]["r"]:
                if f"cite{line}" in rec["answers"]:
                    n += 1
                    assert cites == [int(rec["answers"][f"cite{line}"]["ranking"][0])]
    assert n > 10
    # bev's citations are shown lines, so faithfulness does not fall below
    # the plain run's (A01 is 0.99 there already: the evaluator's own scoring)
    t3 = lambda x: evaluate(x)["T3_faithfulness"]["faithfulness"]     # noqa: E731
    assert t3(r) >= t3(explain_runs["off"])


def test_explain_with_bev_down_keeps_the_ranking_without_citations(explain_runs):
    r = explain_runs["down"]
    recs = records(r, "bev", "explain")
    assert recs and all(x["status"] == "error" for x in recs)
    assert all(all(c == [] for _, c in x["composed"]["r"]) and x["composed"]["sep"] is None
               for x in recs)
    assert published(r) and r["multi"]["bev"]["per_idea"]["explain"]["failed"] == len(recs)


def test_explain_on_decodes_less_on_the_mock_plumbing_only(explain_runs):
    dec = lambda run_: sum((e.get("tokens") or {}).get("decode") or 0          # noqa: E731
                           for a in run_["assessments"] for e in a["envelopes"]
                           if e["agent"] == "diagnostician")
    assert dec(explain_runs["on"]) < dec(explain_runs["off"])   # mock counts: len(text)//4


def test_rank_only_grammar_accepts_rankings_and_nothing_else():
    from fieldmind.multi import grammar
    g = grammar.rank_only(4)
    for ok in ('{"r":[]}', '{"r":[2]}', '{"r":[2,1,4]}'):
        assert grammar.accepts(g, ok), ok
    for bad in ('{"r":[2,2]}', '{"r":[5]}', '{"r":[1,2,3,4]}', '{"r":[[1,[1]]]}', '{"r":[1],"sep":1}'):
        assert not grammar.accepts(g, bad), bad


# ---------------------------------------------------- commit 6: first
FIRST_EP = "dev_D01_high_cv_coal"


@pytest.fixture(scope="module")
def first_runs():
    if not (DEV / FIRST_EP).exists():
        pytest.skip("dev episodes not generated")

    def c(mode, t=None):
        cfg = cfg_with(first=mode)
        cfg["multi"]["bev"]["first_threshold"] = t
        return cfg
    # mock bev: first option highest; top probability 0.5 with 3 options, 1/1 with 2..
    return {"off": run(c("off"), FIRST_EP), "shadow": run(c("shadow"), FIRST_EP),
            "on": run(c("on", 0.4), FIRST_EP), "never": run(c("on", 1.01), FIRST_EP)}


def test_first_asks_only_on_weak_or_tied_ticks_and_shadow_changes_nothing(first_runs):
    off, sh = first_runs["off"], first_runs["shadow"]
    assert published_full(sh) == published_full(off) and sh["diag_calls"] == off["diag_calls"]
    recs = records(sh, "bev", "first")
    assert recs
    rule = _rule(sh)
    assert all(r["regime"] in ("weak", "tie") for r in recs)
    assert all(rule[r["evidence_tick"]]["regime"] == r["regime"] for r in recs)
    assert all("agree_top" in r for r in recs if r.get("p_top") is not None)


def test_first_below_threshold_never_replaces_llama(first_runs):
    never = first_runs["never"]
    assert published_full(never) == published_full(first_runs["off"])
    assert never["diag_calls"] == first_runs["off"]["diag_calls"]
    assert not any(r.get("replaced_llama") for r in records(never, "bev", "first"))


def test_first_on_replaces_the_call_and_leads_with_bevs_pick(first_runs):
    on, off = first_runs["on"], first_runs["off"]
    assert on["diag_calls"] < off["diag_calls"]
    flat = {"RCA-09", "RCA-10", "RCA-15"}
    led = 0
    for a in on["assessments"]:
        comp = a["multi"]["compact"]
        rule = [c for c in comp if c.get("agent") == "rule"]
        for rec in [c for c in comp if c.get("idea") == "first" and c.get("replaced_llama")]:
            stand_in = [e for e in a["envelopes"] if e["agent"] == "diagnostician" and e["backend"] == "bev"]
            assert stand_in and all(not e["calls"] for e in stand_in)        # no Llama call
            bev_top = rec["answers"]["root"]["ranking"][0]
            if rule and rule[0]["model_led"] and bev_top not in flat and len(stand_in) == 1:
                led += 1
                assert a["hypotheses"][0]["case_ref"] == bev_top
    assert led > 0


# ------------------------------------------- commit 7: actions, unknown
class NayBev(MockBackend):
    """bev says no to every yes/no (0.1) and puts NONE first in every choice
    that offers it: the harshest case for the action and unknown rules."""

    def generate(self, prompt, role="generic", max_tokens=512, mock_hint=None):
        if role != "decider" or "bev" not in (mock_hint or {}):
            return super().generate(prompt, role, max_tokens, mock_hint)
        ans = {}
        for qid, q in mock_hint["bev"].items():
            if q["type"] == "noul":
                ans[qid] = {"type": "noul", "noul": 0.1}
            else:
                k = q["options"]
                top = "NONE" if "NONE" in k else k[0]
                ans[qid] = {"type": "choice", "choice": top,
                            "probabilities": {o: (0.7 if o == top else 0.3 / max(1, len(k) - 1)) for o in k}}
        return LLMReply(text=json.dumps({"answers": ans}), backend="mock", model="mock-0",
                        prefill_tokens=None, decode_tokens=0)


register_backend("mock_naybev", NayBev)
ACT_EP = "dev_A01_fcv_seize"


def _catalogue():
    from fieldmind.agent.l6_gate import ActionCatalogue
    return ActionCatalogue(ROOT / "data/kb/action_catalogue.json")


@pytest.fixture(scope="module")
def act_runs():
    if not (DEV / ACT_EP).exists():
        pytest.skip("dev episodes not generated")
    return {"off": run(cfg_with(), ACT_EP),
            "shadow": run(cfg_with(actions="shadow", unknown="shadow", backend="mock_naybev"), ACT_EP),
            "on": run(cfg_with(actions="on", unknown="on", backend="mock_naybev"), ACT_EP)}


def test_actions_and_unknown_shadow_change_nothing_published(act_runs):
    sh = act_runs["shadow"]
    assert published_full(sh) == published_full(act_runs["off"])
    assert records(sh, "bev", "actions") and records(sh, "bev", "unknown")
    assert not any("bev_flags" in a["multi"] for a in sh["assessments"])


def test_protected_actions_are_never_asked_about_nor_dropped(act_runs):
    from fieldmind.multi.agents.bev import protected
    from fieldmind.agent.l6_gate import Action
    cat = _catalogue()
    for rec in records(act_runs["on"], "bev", "actions"):
        for q in rec["about"]:
            e = cat.lookup(q[4:])
            assert e and not protected(Action(id=e["id"], text=e["text"], urgency=e["urgency"],
                                              source="catalogue"), e), q
    dropped_any = False
    for a_off, a_on in zip(act_runs["off"]["assessments"], act_runs["on"]["assessments"]):
        off_ids = [x["id"] for x in a_off["actions"]]
        on_ids = [x["id"] for x in a_on["actions"]]
        assert set(on_ids) <= set(off_ids) and a_on["escalate"] == a_off["escalate"]
        for gone in set(off_ids) - set(on_ids):
            dropped_any = True
            e = cat.lookup(gone)
            assert e["urgency"] != "NOW" and e["category"] not in ("ESCALATION", "MITIGATION")
        for x in a_off["actions"]:
            if x["urgency"] == "NOW":
                assert x["id"] in on_ids
    assert dropped_any


def test_finalize_keeps_a_protected_action_even_when_told_to_drop_it():
    from fieldmind.multi.agents.bev import protected
    cat = _catalogue()
    now = [a for a in cat.all if a["urgency"] == "NOW"][0]
    soon = [a for a in cat.all if a["urgency"] != "NOW"
            and a["category"] not in ("ESCALATION", "MITIGATION")][0]
    from fieldmind.agent.l6_gate import Action
    mk = lambda e: Action(id=e["id"], text=e["text"], urgency=e["urgency"], source="catalogue")  # noqa: E731
    assert protected(mk(now), now) and not protected(mk(soon), soon)
    assert protected(mk(soon), None)                      # unknown to the catalogue: kept


def test_unknown_flags_without_touching_the_ranking(act_runs):
    on, off = act_runs["on"], act_runs["off"]
    assert [p[0] for p in published(on)] == [p[0] for p in published(off)]
    flags = [a["multi"]["bev_flags"] for a in on["assessments"] if "bev_flags" in a["multi"]]
    assert flags and all(f["unknown_fault"] and f["p_none"] >= 0.5 for f in flags)


def test_unknown_flag_stays_down_when_none_is_unlikely():
    if not (DEV / ACT_EP).exists():
        pytest.skip("dev episodes not generated")
    r = run(cfg_with(unknown="on"), ACT_EP)       # plain mock: NONE is the last option, lowest
    flags = [a["multi"]["bev_flags"] for a in r["assessments"] if "bev_flags" in a["multi"]]
    assert flags and all(not f["unknown_fault"] and f["p_none"] < 0.5 for f in flags)


# ------------------------------------------------- commit 8: verifier
VER_EP = "dev_A03_bfp_suction"     # verifier runs and ticks have several facts (mock)


@pytest.fixture(scope="module")
def ver_runs():
    if not (DEV / VER_EP).exists():
        pytest.skip("dev episodes not generated")
    return {"off": run(cfg_with(), VER_EP),
            "shadow": run(cfg_with(verifier="shadow"), VER_EP),
            "nay": run(cfg_with(verifier="on", backend="mock_naybev"), VER_EP)}


def test_bev_verifier_shadow_changes_nothing_and_logs_agreement(ver_runs):
    sh, off = ver_runs["shadow"], ver_runs["off"]
    assert published_full(sh) == published_full(off)
    assert [a["unexplained"] for a in sh["assessments"]] == [a["unexplained"] for a in off["assessments"]]
    recs = records(sh, "bev", "verifier")
    claim_recs = [r for r in recs if any(k.startswith("claim") for k in (r.get("answers") or {}))]
    assert claim_recs and all("agree" in r for r in claim_recs)


def test_bev_verifier_on_replaces_gemma_and_its_fails_reach_the_claims(ver_runs):
    nay = ver_runs["nay"]
    gemma_calls = [e for a in nay["assessments"] for e in a["envelopes"]
                   if e["agent"] == "verifier" and e["calls"]]
    assert gemma_calls == []                                     # Gemma never called
    n = nc = 0
    for a in nay["assessments"]:
        verdicts = [c for c in a["multi"]["compact"] if c.get("idea") == "verifier" and c.get("verdict")]
        if not verdicts:
            continue
        n += 1
        assert all(v == "f" for _, v in verdicts[0]["verdict"]["v"])   # bev said no to every claim
        contra = [c for c in a["multi"]["compact"] if c.get("idea") == "verifier"
                  and "contra" in (c.get("answers") or {})]
        if contra:                                                    # the contradiction is bev's pick
            nc += 1
            assert verdicts[0]["verdict"]["c"] == int(contra[0]["answers"]["contra"]["ranking"][0])
        else:
            assert verdicts[0]["verdict"]["c"] is None
        shown = a["hypotheses"][:3]
        assert any(h.get("verifier") == "failed check" for h in shown)
        if contra:
            assert any(u.startswith("verifier contradiction") for u in a["unexplained"])
    assert n > 0 and nc > 0


# ---------------------------------------------- commit 9: notes routing
def _note_bev(side, p_instr):
    class NoteBev(MockBackend):
        def generate(self, prompt, role="generic", max_tokens=512, mock_hint=None):
            if role != "decider" or "bev" not in (mock_hint or {}):
                return super().generate(prompt, role, max_tokens, mock_hint)
            ans = {}
            for qid, q in mock_hint["bev"].items():
                if q["type"] == "noul":
                    ans[qid] = {"type": "noul", "noul": p_instr}
                else:
                    k = q["options"]
                    top = side if side in k else k[0]
                    ans[qid] = {"type": "choice", "choice": top,
                                "probabilities": {o: (0.7 if o == top else 0.1) for o in k}}
            return LLMReply(text=json.dumps({"answers": ans}), backend="mock", model="mock-0",
                            prefill_tokens=None, decode_tokens=0)
    return NoteBev


register_backend("mock_notes_heat", _note_bev("heat", 0.1))
register_backend("mock_notes_instr", _note_bev("water", 0.9))
NOTE_EP = "dev_A01_fcv_seize"


def _prompts_by_side(run_):
    out = {"water": [], "heat": []}
    for a in run_["assessments"]:
        for e in a["envelopes"]:
            if e["agent"] == "diagnostician" and e.get("prompt"):
                side = "water" if "WATER side only" in e["prompt"] else "heat"
                out[side].append(e["prompt"])
    return out


@pytest.fixture(scope="module")
def note_runs():
    if not (DEV / NOTE_EP).exists():
        pytest.skip("dev episodes not generated")
    return {"off": run(cfg_with(), NOTE_EP),
            "shadow": run(cfg_with(notes="shadow", backend="mock_notes_heat"), NOTE_EP),
            "heat": run(cfg_with(notes="on", backend="mock_notes_heat"), NOTE_EP),
            "instr": run(cfg_with(notes="on", backend="mock_notes_instr"), NOTE_EP)}


def test_notes_shadow_reads_each_note_once_and_changes_nothing(note_runs):
    sh = note_runs["shadow"]
    assert published_full(sh) == published_full(note_runs["off"])
    ids = [r["about"] for r in records(sh, "bev", "notes")]
    assert ids and len(ids) == len(set(ids))
    assert _prompts_by_side(sh) == _prompts_by_side(note_runs["off"])


register_backend("mock_notes_water", _note_bev("water", 0.1))


def test_notes_on_route_each_note_to_bevs_side():
    """D01 runs the heat side only, and the tag rule sends its notes there.
    bev saying heat keeps every one; bev saying water takes every one out."""
    ep = "dev_D01_high_cv_coal"
    if not (DEV / ep).exists():
        pytest.skip("dev episodes not generated")
    count = lambda run_: sum("[note," in p for p in _prompts_by_side(run_)["heat"])   # noqa: E731
    off = count(run(cfg_with(), ep))
    assert off > 0
    assert count(run(cfg_with(notes="on", backend="mock_notes_heat"), ep)) == off
    assert count(run(cfg_with(notes="on", backend="mock_notes_water"), ep)) == 0


def test_notes_that_instruct_reach_no_prompt(note_runs):
    pr = _prompts_by_side(note_runs["instr"])
    assert pr["water"] or pr["heat"]
    assert not any("[note," in p for p in pr["water"] + pr["heat"])


# ------------------------------------------- commit 9b: bev text reader
TR_EP = "dev_A01_fcv_seize"


@pytest.fixture(scope="module")
def tr_runs():
    if not (DEV / TR_EP).exists():
        pytest.skip("dev episodes not generated")
    c = lambda mode, b="mock": cfg_with(overlay="bev.yaml", text_reader=mode, backend=b)   # noqa: E731
    return {"off": run(c("off"), TR_EP), "shadow": run(c("shadow"), TR_EP),
            "on": run(c("on"), TR_EP), "down": run(c("on", "mock_downbev"), TR_EP)}


def _notefacts(run_):
    return [t["notefact"] for a in run_["assessments"] for t in a["multi"]["text"]]


def test_bev_text_reader_shadow_changes_nothing(tr_runs):
    off, sh = tr_runs["off"], tr_runs["shadow"]
    assert published_full(sh) == published_full(off) and _notefacts(sh) == _notefacts(off)
    recs = [r for r in records(sh, "bev", "text_reader") if "reading" in r]
    assert recs and all("agree_kind" in r for r in recs)


def test_bev_text_reader_on_writes_bevs_reading_and_calls_no_gemma(tr_runs):
    on = tr_runs["on"]
    assert on["multi"]["text_calls"] == 0
    readings = {r["about"]: r["reading"] for r in records(on, "bev", "text_reader") if "reading" in r}
    nfs = _notefacts(on)
    assert nfs and len(nfs) == len(_notefacts(tr_runs["off"]))
    for nf in nfs:
        assert nf["status"] == "ok"
        got = readings[str(nf["note_id"])]
        assert nf["kind"] == got["k"] and [list(p) for p in nf["pairs"]] == got["s"]
        assert len(nf["pairs"]) <= 1
    # against bev's own answers in the gate's log, not our composed reading:
    kinds = {r["about"]: r["answers"]["kind"]["ranking"][0]
             for r in records(on, "bev", "text_reader") if "kind" in (r.get("answers") or {})}
    states = {r["about"]: r["answers"]["state"]["ranking"][0]
              for r in records(on, "bev", "text_reader") if "state" in (r.get("answers") or {})}
    assert states
    for nf in nfs:
        assert nf["kind"] == kinds[str(nf["note_id"])]
        if nf["pairs"]:
            assert nf["pairs"][0][1] == states[str(nf["note_id"])]


def test_bev_text_reader_down_rejects_once_per_note(tr_runs):
    nfs = _notefacts(tr_runs["down"])
    assert nfs and all(nf["status"] == "rejected" for nf in nfs)
    ids = [nf["note_id"] for nf in nfs]
    assert len(ids) == len(set(ids))                          # never read again


# ------------------------------------------------ commit 10: rt_fallback
class SlowLlama:
    """Wraps the lane facade: Llama (diagnostician) slower than a tick, bev
    and everything else as fast as the mock."""

    def __init__(self, inner, delay=0.5):
        self.inner, self.delay = inner, delay

    def generate(self, prompt, role="generic", max_tokens=512, mock_hint=None):
        import time
        if role == "diagnostician":
            time.sleep(self.delay)
        return self.inner.generate(prompt, role=role, max_tokens=max_tokens, mock_hint=mock_hint)

    def close(self):
        self.inner.close()


def rt_cfg(mode, threshold=0.4):
    from run_demo import _deep_merge
    cfg = yaml.safe_load((ROOT / "configs/base.yaml").read_text())
    _deep_merge(cfg, yaml.safe_load((ROOT / "configs/fast.yaml").read_text()))
    cfg["llm"]["backend"] = "mock"
    cfg["multi"]["lanes"]["bev"] = {"kind": "decider", "url": "http://localhost:8082",
                                    "prefill_tok_s": 909, "decode_tok_s": 13.9}
    cfg["multi"]["fixed_placement"]["bev"] = "bev"
    cfg["multi"]["bev"].update(rt_fallback=mode, first_threshold=threshold)
    return cfg


@pytest.fixture(scope="module")
def rt_runs():
    from bench.harness import Episode, run_episode
    ep = "dev_B01_tube_leak"
    if not (DEV / ep).exists():
        pytest.skip("dev episodes not generated")
    go = lambda mode: run_episode(Episode(DEV / ep), rt_cfg(mode), arch="multi",   # noqa: E731
                                  wrap_backend=lambda b: SlowLlama(b), mode="realtime", tick_s=0.2)
    return {"on": go("on"), "shadow": go("shadow")}


def test_rt_fallback_answers_a_side_before_llama_and_llama_still_arrives(rt_runs):
    on = rt_runs["on"]
    used = [r for r in records(on, "bev", "rt_fallback") if r.get("used")]
    assert used
    for a in on["assessments"]:
        comp = a["multi"]["compact"]
        for rec in [c for c in comp if c.get("idea") == "rt_fallback" and c.get("used")]:
            assert rec["llama_pending"]
            stand = [c for c in comp if c.get("agent") == "diagnostician" and c.get("side") == rec["side"]]
            assert stand and all(cites == [] for _, cites in stand[0]["answer"]["r"])   # bev's: no citations
            merge = [c for c in comp if c.get("agent") == "merge"]
            assert merge and rec["side"] in merge[0]["order"]
    llama = [e for a in on["assessments"] for e in a["envelopes"]
             if e["agent"] == "diagnostician" and e["calls"]]
    assert llama                                                  # Llama's answers still come in


def test_rt_fallback_shadow_never_stands_in(rt_runs):
    recs = records(rt_runs["shadow"], "bev", "rt_fallback")
    assert recs and not any(r.get("used") for r in recs)
    assert not any(e["agent"] == "diagnostician" and e["backend"] == "bev"
                   for a in rt_runs["shadow"]["assessments"] for e in a["envelopes"])


class SlowBev(SlowLlama):
    """bev slower than Llama: its ranking always comes after Llama's answer."""

    def generate(self, prompt, role="generic", max_tokens=512, mock_hint=None):
        import time
        if role == "decider":
            time.sleep(self.delay)
        return self.inner.generate(prompt, role=role, max_tokens=max_tokens, mock_hint=mock_hint)


def test_rt_fallback_never_stands_in_once_llamas_answer_is_in():
    from bench.harness import Episode, run_episode
    ep = "dev_B01_tube_leak"
    if not (DEV / ep).exists():
        pytest.skip("dev episodes not generated")
    r = run_episode(Episode(DEV / ep), rt_cfg("on"), arch="multi",
                    wrap_backend=lambda b: SlowBev(b, delay=0.1), mode="realtime", tick_s=0.2)
    recs = [x for x in records(r, "bev", "rt_fallback") if "llama_pending" in x]
    assert recs and any(not x["llama_pending"] for x in recs)
    assert not any(x["used"] for x in recs if not x["llama_pending"])


# ------------------------------------------- commit 11: CLI and overlay
def test_bev_flag_sets_switches_and_thresholds_and_refuses_typos():
    from run_demo import apply_bev
    cfg = yaml.safe_load((ROOT / "configs/base.yaml").read_text())
    apply_bev(cfg, "explain=on, actions=shadow,first_threshold=0.6")
    b = cfg["multi"]["bev"]
    assert b["explain"] == "on" and b["actions"] == "shadow" and b["first_threshold"] == 0.6
    with pytest.raises(ValueError):
        apply_bev(cfg, "explian=on")
    with pytest.raises(SystemExit):
        apply_bev(cfg, "explain")


def test_bev_ideas_yaml_is_v3_plus_the_bev_lane_and_placement_only():
    v3 = yaml.safe_load((ROOT / "configs/v3.yaml").read_text())
    bi = yaml.safe_load((ROOT / "configs/bev_ideas.yaml").read_text())
    assert bi["multi"]["lanes"]["bev"]["kind"] == "decider"
    assert {k: v for k, v in bi["multi"]["fixed_placement"].items() if k not in ("bev", "decider")} \
        == v3["multi"]["fixed_placement"]
    strip = lambda c: {**c, "multi": {k: v for k, v in c["multi"].items()                 # noqa: E731
                                      if k not in ("lanes", "fixed_placement")}}
    assert strip(bi) == strip(v3)
    assert {k: v for k, v in bi["multi"]["lanes"].items() if k != "bev"} == v3["multi"]["lanes"]


# ------------------------------------------------- review fixes (commit 13)
def test_every_switch_off_reproduces_a8eddfe():
    """Off-switch identity, test-enforced (review finding 2): per-tick
    fingerprints of mock dev runs of commit a8eddfe (before any bev idea),
    timing fields and the new telemetry removed (tests/data)."""
    import hashlib
    import re
    from run_demo import load_config
    from bench.harness import Episode, run_episode
    ref = json.loads((ROOT / "tests/data/bev_ideas_identity.json").read_text())["runs"]
    timing = re.compile(r"(_ms|_ms_p50|_ms_p95|_ms_max|wall_clock_s|wall_busy_s|_wall_s)$")
    drop = {"p0_ms", "hard_ms", "tick_latency_ms", "latency_ms", "deadline_miss", "p0_deadline_miss",
            "stage_ms", "bev", "audit_ms", "tick_ms", "audit_ms_total", "wall_calls", "bev_shadow"}

    def canon(o, key=""):
        if isinstance(o, dict):
            return {k: canon(v, k) for k, v in o.items() if not (timing.search(k) or k in drop
                    or (key == "section_writes" and k in ("bev_notes", "bev_flags")))}
        if isinstance(o, list):
            return [canon(x, key) for x in o]
        return o
    h = lambda o: hashlib.sha256(json.dumps(canon(o), sort_keys=True).encode()).hexdigest()[:16]  # noqa: E731
    for key, want in ref.items():
        ov, ep = key.split("/")
        if not (DEV / ep).exists():
            pytest.skip("dev episodes not generated")
        cfg = load_config(str(ROOT / "configs/base.yaml"), "mock", str(ROOT / f"configs/{ov}.yaml"))
        cfg.setdefault("agent", {})["log_prompts"] = False
        r = run_episode(Episode(DEV / ep), cfg, arch="multi")
        got = [h(a) for a in r["assessments"]]
        first = next((i for i, (x, y) in enumerate(zip(got, want["ticks"])) if x != y), None)
        assert len(got) == len(want["ticks"]) and first is None, f"{key}: first differing tick index {first}"
        assert h({k: v for k, v in r.items() if k not in ("assessments", "wall_clock_s")}) == want["run"], key


def test_finalize_drops_no_protected_action_even_when_bev_is_asked_about_it(monkeypatch):
    """The defence-in-depth re-check in GateMemoryAgent.finalize (review
    finding 3): make the question builder ask about EVERY action, protected
    ones too, and let bev say no to all; finalize must still keep them."""
    if not (DEV / ACT_EP).exists():
        pytest.skip("dev episodes not generated")
    from fieldmind.multi.agents import bev as b
    monkeypatch.setattr(b, "action_questions", lambda agent, actions, cat, top: {
        f"act_{a.id}": b.noul(agent.q("q_action", cause=top, action=a.text)) for a in actions})
    on = run(cfg_with(actions="on", backend="mock_naybev"), ACT_EP)
    off = run(cfg_with(), ACT_EP)
    asked_now = 0
    cat = _catalogue()
    for a_off, a_on in zip(off["assessments"], on["assessments"]):
        on_ids = {x["id"] for x in a_on["actions"]}
        for x in a_off["actions"]:
            e = cat.lookup(x["id"])
            if x["urgency"] == "NOW" or e["category"] in ("ESCALATION", "MITIGATION"):
                asked_now += 1
                assert x["id"] in on_ids, (a_on["tick"], x["id"])
    assert asked_now > 0


def test_rt_fallback_refuses_lockstep():
    cfg = cfg_with(rt_fallback="shadow")
    with pytest.raises(ValueError, match="real time only"):
        run(cfg)


def test_an_oversized_bev_request_is_flagged_and_counted():
    from fieldmind.agent.world_model import WorldModel
    agent = BevAgent(MockBackend(), cfg_with(actions="shadow")["multi"])
    s = Scheduler(lanes(), {"placement": "fixed", "fixed_placement": {"bev": "bev"}})
    bb = Blackboard(WorldModel(), audit=False)
    small = agent.make_job(bb, s, "actions", 1, "short", {"y": bevmod.noul("ok?")}, 0.0)
    big = agent.make_job(bb, s, "actions", 1, "x " * 4000, {"y": bevmod.noul("ok?")}, 0.0)
    assert not small.line_map["over_limit"] and big.line_map["over_limit"]
    assert agent.stats["actions"]["over_limit"] == 1
