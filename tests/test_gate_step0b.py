"""bench.gate_step0b: call counting from merge records, the code trick, the gate estimate, energy and the decision."""
from __future__ import annotations

from bench import evaluator as EV
from bench import gate_step0b as S

GMAP, _, _ = EV._groups("boiler")
OTHER = next(c for c, g in GMAP.items() if g != GMAP["RCA-01"] and c not in ("RCA-09", "RCA-10", "RCA-15"))


def tick(t, regime, pub="RCA-01", det="RCA-01", merge=None):
    comp = ([merge] if merge else []) + [{"agent": "rule", "regime": regime}]
    return {"tick": t, "hypotheses": [{"case_ref": pub}], "belief_ranking": [{"case_ref": det, "log_odds": 1.0}],
            "multi": {"compact": comp, "deterministic": {"rank1": det}}}


def fresh(t, sides=("water",)):
    return {"agent": "merge", "now_tick": t, "evidence_ticks": [t] * len(sides), "order": list(sides), "reused": []}


def reused(t, ev, side="water"):
    return {"agent": "merge", "now_tick": t, "evidence_ticks": [ev], "order": [side], "reused": [side]}


def run(ep, ticks, diag=None, target="RCA-01"):
    return {"ground_truth": {"episode_id": ep, "root_cause_id": target, "fault_onset_t": 0.0, "tick_period_s": 30.0,
                             "asset": "boiler"}, "assessments": ticks, "diag_calls": diag}


def test_calls_are_distinct_fresh_answers_with_the_regime_of_their_evidence_tick():
    r = run("e", [tick(1, "clear", merge=fresh(1)), tick(2, "tie", merge=reused(2, 1)),
                  tick(3, "tie", merge=fresh(3, ("water", "steam"))), tick(4, "clear", merge=fresh(3))])
    cs = S.calls(r)
    assert [(c["side"], c["evidence_tick"], c["regime"]) for c in cs] == \
        [("water", 1, "clear"), ("steam", 3, "tie"), ("water", 3, "tie")]


def test_trick_takes_the_first_non_flat_case_line():
    prompt = "x\nRETRIEVED CASES:\n1. RCA-09 flat\n2. RCA-04 moving\n3. RCA-01 moving\n\nANSWER"
    assert S.trick(prompt, frozenset({"RCA-09", "RCA-10", "RCA-15"}), "RCA-13") == "RCA-04"
    only_flat = "RETRIEVED CASES:\n1. RCA-09 a\n2. RCA-15 b\n"
    assert S.trick(only_flat, frozenset({"RCA-09", "RCA-15"}), "RCA-13") == "RCA-13"


def test_analyse_saving_gate_estimate_trick_energy_and_decision():
    runs = {}
    for e in range(6):
        ticks = []
        for t in range(10):
            reg = "tie" if t < 5 else "clear"
            # unsure ticks: published right, code wrong; clear ticks: both right except one where published is right
            ticks.append(tick(t, reg, pub="RCA-01", det=OTHER if reg == "tie" or t == 9 else "RCA-01",
                              merge=fresh(t)))
        runs[f"e{e}"] = run(f"e{e}", ticks, diag=10)
    reqs = [{"episode": f"e{e}", "evidence_tick": "2", "asset": "boiler",
             "prompt": "RETRIEVED CASES:\n1. RCA-09 a\n2. RCA-01 b\n"} for e in range(6)]
    out = S.analyse(runs, reqs, {"boiler": frozenset({"RCA-09", "RCA-10", "RCA-15"})}, 0.2)
    a = out["a_calls"]
    assert a["calls"] == 60 and a["skipped_by_gate"] == 30 and a["saving_share"] == 0.5
    assert a["count_check"]["equal"] == 6 and a["count_check"]["differ"] == {}
    assert out["c_gate_minus_always"]["diff"] == -0.1          # tick 9: the code is wrong where published was right
    assert out["b_trick"]["diff"] == 0.0 and out["b_trick"]["reading"] == "the code trick matches the agent"
    assert out["d_energy"]["saved_j_total"] == 6.0 and out["d_energy"]["saved_j_per_tick"] == 0.1
    assert out["decision"] == "build stage 1"


def test_decision_stops_when_the_saving_is_small_and_the_trick_loses():
    runs = {f"e{e}": run(f"e{e}", [tick(t, "tie", pub="RCA-01", det=OTHER, merge=fresh(t)) for t in range(10)], diag=10)
            for e in range(6)}
    reqs = [{"episode": f"e{e}", "evidence_tick": "2", "asset": "boiler",
             "prompt": f"RETRIEVED CASES:\n1. {OTHER} a\n"} for e in range(6)]
    out = S.analyse(runs, reqs, {"boiler": frozenset()}, None)
    assert out["a_calls"]["saving_share"] == 0.0 and out["b_trick"]["reading"] == "the agent (with the LLM) beats the code trick"
    assert out["decision"] == "stop: write up stage 0" and out["d_energy"]["saved_j_total"] is None


def test_a_reused_answer_is_not_a_new_call_even_without_its_original_in_the_trace():
    r = run("e", [tick(2, "tie", merge=reused(2, 0)), tick(3, "clear", merge=fresh(3))])
    assert [(c["side"], c["evidence_tick"]) for c in S.calls(r)] == [("water", 3)]


def test_a_saving_of_at_least_one_fifth_builds_stage_1_even_when_the_trick_loses():
    def runs_with(clear_n):
        return {f"e{e}": run(f"e{e}", [tick(t, "clear" if t < clear_n else "tie", pub="RCA-01", det=OTHER,
                                            merge=fresh(t)) for t in range(10)], diag=10) for e in range(6)}
    reqs = [{"episode": f"e{e}", "evidence_tick": "8", "asset": "boiler",
             "prompt": f"RETRIEVED CASES:\n1. {OTHER} a\n"} for e in range(6)]
    three = S.analyse(runs_with(3), reqs, {"boiler": frozenset()}, None)
    assert three["a_calls"]["saving_share"] == 0.3 and three["b_trick"]["reading"].startswith("the agent")
    assert three["decision"] == "build stage 1"
    assert S.analyse(runs_with(1), reqs, {"boiler": frozenset()}, None)["decision"] == "stop: write up stage 0"
