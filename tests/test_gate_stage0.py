"""bench.gate_stage0: per-tick records from a saved run, the tie-fair code credit, and the pre-registered reading."""
from __future__ import annotations

from bench import evaluator as EV
from bench import gate_stage0 as G


def _run(ep, ticks, target="RCA-01", onset=60.0):
    return {"ground_truth": {"episode_id": ep, "root_cause_id": target, "fault_onset_t": onset, "tick_period_s": 30.0,
                             "asset": "boiler"},
            "assessments": ticks}


def _tick(t, published, belief, regime):
    return {"tick": t, "hypotheses": [{"case_ref": published}],
            "belief_ranking": [{"case_ref": c, "log_odds": lo} for c, lo in belief],
            "multi": {"compact": [{"agent": "merge"}, {"agent": "rule", "regime": regime}]}}


def test_tick_records_score_from_onset_with_the_agents_regime_and_tie_fair_code():
    gmap, _, _ = EV._groups("boiler")
    other = next(c for c, g in gmap.items() if g != gmap["RCA-01"])
    run = _run("e1", [_tick(1, "RCA-01", [("RCA-01", 1.0)], "clear"),                       # before onset (60 s)
                      _tick(2, "RCA-01", [(other, 0.5), ("RCA-01", 0.5)], "tie"),
                      _tick(3, other, [("RCA-01", 2.0), (other, 0.1)], "clear"),
                      {"tick": 4, "hypotheses": [{"case_ref": "RCA-01"}], "belief_ranking": [], "multi": {}}])
    recs = G.tick_records(run)
    assert [r["tick"] for r in recs] == [2, 3, 4]
    assert recs[0] == {"episode": "e1", "asset": "boiler", "tick": 2, "regime": "tie", "agent": 1.0, "code": 0.5}
    assert recs[1]["agent"] == 0.0 and recs[1]["code"] == 1.0 and recs[1]["regime"] == "clear"
    assert recs[2]["regime"] == "no_rule_record" and recs[2]["code"] == 0.0


def test_no_fault_episodes_give_no_records():
    assert G.tick_records(_run("n", [_tick(5, "RCA-01", [("RCA-01", 1)], "clear")], target="NONE")) == []


def _recs(n_eps, regime, agent, code, ticks=10):
    return [{"episode": f"{regime}{e}", "asset": "boiler", "tick": t, "regime": regime, "agent": agent, "code": code}
            for e in range(n_eps) for t in range(ticks)]


def test_reading_follows_the_rule():
    gate = G.summarise(_recs(8, "tie", 1.0, 0.5) + _recs(8, "clear", 0.7, 0.7))
    assert gate["reading"] == "gate worth building" and gate["by_class"]["unsure"]["diff"] == 0.5
    assert G.summarise(_recs(8, "tie", 1.0, 0.5) + _recs(8, "clear", 1.0, 0.5))["reading"] == \
        "the model helps on clear ticks too: no gate"
    assert G.summarise(_recs(8, "weak", 0.5, 0.5) + _recs(8, "clear", 0.5, 0.5))["reading"] == "the model helps nowhere"
    small = G.summarise(_recs(8, "tie", 0.54, 0.5) + _recs(8, "clear", 0.5, 0.5))      # +0.04: below the +0.05 margin
    assert small["reading"] == "undetermined"
    assert G.summarise(_recs(8, "tie", 1.0, 0.5))["reading"] == "incomplete"


def test_weak_and_tie_pool_into_unsure_and_the_interval_resamples_episodes():
    s = G.summarise(_recs(4, "tie", 1.0, 0.0) + _recs(4, "weak", 0.0, 0.0) + _recs(8, "clear", 0.5, 0.5))
    u = s["by_class"]["unsure"]
    assert u["ticks"] == 80 and u["episodes"] == 8 and u["diff"] == 0.5
    assert u["ci95"][0] < 0.5 < u["ci95"][1]            # episodes differ, so the interval has width
