"""bench.nd_decisions: across-arm comparison of decisions, checked on outcomes.

Small synthetic runs check the counting (what is a difference, which ticks are
scored, which are excluded); the saved board runs check the replay against the
published runs and against bench/evaluator. All plant data is synthetic.
"""
from __future__ import annotations

import gzip
import json
import os

import pytest

from bench import nd_decisions as nd
from bench import replay_multi
from bench.evaluator import t2_root_cause

SAVED = [f"results/benchmarks/bevideas_{a}" for a in ("A1", "A2", "A3", "A_meas", "A_soak")]
HAVE_SAVED = all(os.path.isdir(f) for f in SAVED)


def _tick(t, top, actions=("ACT-001",), facts=("F1",), reply="r", state="DEVIATION"):
    return {"tick": t, "state": state, "escalate": False, "triage": "WATCH",
            "headline": "h", "actions": [{"id": a} for a in actions],
            "facts": [{"id": f, "check": "RATE", "value": 1.0} for f in facts],
            "hypotheses": [{"case_ref": c, "confidence": 0.5} for c in top],
            "envelopes": [{"agent": "diagnostician", "backend": "npu", "prompt": f"p{t}",
                           "raw_reply": reply}],
            "belief_ranking": [], "multi": {"compact": []}}


def _write(folder, episode, ticks, target="RCA-01", onset=60.0):
    folder.mkdir(exist_ok=True)
    run = {"episode_id": episode, "assessments": ticks,
           "ground_truth": {"root_cause_id": target, "fault_onset_t": onset, "tick_period_s": 30}}
    with gzip.open(folder / f"{episode}_multi.run.json.gz", "wt") as f:
        json.dump(run, f)


def _arms(tmp_path, per_arm):
    """per_arm: list of tick lists, one per arm, all episode dev_X."""
    folders = []
    for i, ticks in enumerate(per_arm):
        d = tmp_path / f"arm{i}"
        _write(d, "dev_X", ticks)
        folders.append(str(d))
    return folders


def _summary(folders):
    arms = nd.load_arms(folders)
    rows = nd.tick_table(arms, ["published"])
    return nd.summarise(rows, len(folders), ["published"]), rows


# RCA-01 and RCA-11 are in different look-alike groups (data/kb/case_groups.json)
def test_groups_assumed_by_these_tests():
    gmap, _, _ = nd._groups()
    assert gmap["RCA-01"] != gmap["RCA-11"]


def test_identical_arms_have_no_difference(tmp_path):
    ticks = [_tick(t, ["RCA-01"]) for t in range(4)]
    s, _ = _summary(_arms(tmp_path, [ticks, ticks, ticks]))
    p = s["rules"]["published"]
    assert (s["reply_differ"], p["top1_differ"], p["top3_differ"], p["right_differ"]) == (0, 0, 0, 0)


def test_top1_change_on_a_scored_tick_flips_right_and_counts_pairs(tmp_path):
    base = [_tick(t, ["RCA-01", "RCA-11"]) for t in range(4)]
    odd = [dict(x) for x in base]
    odd[3] = _tick(3, ["RCA-11", "RCA-01"])           # tick 3: 90 s >= onset 60 s
    s, rows = _summary(_arms(tmp_path, [base, base, odd]))
    p = s["rules"]["published"]
    assert p["top1_differ"] == 1 and p["right_differ"] == 1
    assert p["top1_pairs_differ"] == 2                # arm 2 against each of the other two
    assert p["scored_ticks_by_arms_right"] == {"3": 1, "2": 1}
    assert p["top3_differ"] == 1                      # top 3 is an ordered list: a swap differs


def test_pre_onset_difference_is_not_scored(tmp_path):
    base = [_tick(t, ["RCA-01"]) for t in range(4)]
    odd = [dict(x) for x in base]
    odd[0] = _tick(0, ["RCA-11"])                      # tick 0: before onset
    s, rows = _summary(_arms(tmp_path, [base, odd]))
    p = s["rules"]["published"]
    assert p["top1_differ"] == 1 and p["right_differ"] == 0
    assert rows[0]["scored"] is False and s["ticks_scored"] == 2


def test_misaligned_tick_is_left_out(tmp_path):
    base = [_tick(t, ["RCA-01"]) for t in range(4)]
    odd = [dict(x) for x in base]
    odd[3] = _tick(3, ["RCA-11"], facts=("F1", "F2"))  # different inputs: not an identical request
    s, _ = _summary(_arms(tmp_path, [base, odd]))
    assert s["ticks_misaligned"] == 1
    assert s["rules"]["published"]["top1_differ"] == 0


def test_reply_text_difference_without_decision_change(tmp_path):
    base = [_tick(t, ["RCA-01"]) for t in range(4)]
    odd = [dict(x) for x in base]
    odd[2] = _tick(2, ["RCA-01"], reply="other")
    s, _ = _summary(_arms(tmp_path, [base, odd]))
    assert s["reply_differ"] == 1
    assert s["rules"]["published"]["top1_differ"] == 0
    assert s["rules"]["published"]["top1_differ_no_reply_difference_this_tick"] == 0


def test_actions_difference_is_counted(tmp_path):
    base = [_tick(t, ["RCA-01"]) for t in range(4)]
    odd = [dict(x) for x in base]
    odd[1] = _tick(1, ["RCA-01"], actions=("ACT-002",))
    s, _ = _summary(_arms(tmp_path, [base, odd]))
    assert s["published_only"]["actions"] == 1 and s["published_only"]["state"] == 0


def test_reporting_episode_and_mismatched_arms_are_refused(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    _write(a, "ep_A01", [_tick(0, ["RCA-01"])])
    _write(b, "ep_A01", [_tick(0, ["RCA-01"])])
    with pytest.raises(SystemExit, match="not a dev episode"):
        nd.load_arms([str(a), str(b)])
    c, d = tmp_path / "c", tmp_path / "d"
    _write(c, "dev_X", [_tick(0, ["RCA-01"])])
    _write(d, "dev_Y", [_tick(0, ["RCA-01"])])
    with pytest.raises(SystemExit, match="episodes differ"):
        nd.load_arms([str(c), str(d)])


def test_unfaithful_replay_stops_the_tool(tmp_path):
    # synthetic runs hold no model answers or belief: replaying 'hybrid' cannot
    # give back their published ranking, so the tool must refuse to go on
    ticks = [_tick(t, ["RCA-01"]) for t in range(2)]
    folders = _arms(tmp_path, [ticks, ticks])
    with pytest.raises(SystemExit, match="not faithful"):
        nd.main(folders + ["--recorded-rule", "hybrid", "--rules", "published,hybrid",
                           "--out", str(tmp_path / "o.json")])


@pytest.mark.skipif(not HAVE_SAVED, reason="saved board runs not present")
def test_saved_runs_replay_and_score_like_the_evaluator():
    arms = nd.load_arms(SAVED[:2])
    assert nd.check_recorded_rule(arms, "hybrid") == 0
    per_arm = nd.per_arm_group_top1(arms, ["published"])["published"]
    for i, folder in enumerate(SAVED[:2]):
        n = hits = 0
        for runs in arms.values():
            t = t2_root_cause(runs[i])
            if t.get("applicable"):
                n += t["n_scored"]
                hits += round(t["group_top1"] * t["n_scored"])
        assert per_arm["scored_ticks"] == n
        assert per_arm["group_top1"][i] == round(hits / n, 4)


@pytest.mark.skipif(not HAVE_SAVED, reason="saved board runs not present")
def test_belief_only_never_differs_and_reply_rank1_matches_the_raw_answer():
    arms = nd.load_arms(SAVED[:2])
    rows = nd.tick_table(arms, ["belief_only"])
    assert sum(r["rules"]["belief_only"]["top1"] for r in rows) == 0
    run = arms["dev_B01_tube_leak"][0]
    n = 0
    for a in run["assessments"]:
        got = {(s, e): k for s, e, k in nd.reply_rank1(a)}
        for rec in a["multi"].get("compact", []):
            if rec.get("agent") == "diagnostician" and rec.get("answer"):
                r = rec["answer"]["r"]
                want = rec["case_ids"][r[0][0] - 1] if r else None
                assert got[(rec["side"], rec["evidence_tick"])] == want
                n += 1
    assert n > 0


def test_consecutive_differences_are_one_incident(tmp_path):
    base = [_tick(t, ["RCA-01"]) for t in range(6)]
    odd = [dict(x) for x in base]
    for t in (1, 2, 4):                                 # ticks 1-2 one event, tick 4 another
        odd[t] = _tick(t, ["RCA-11"])
    s, _ = _summary(_arms(tmp_path, [base, odd]))
    p = s["rules"]["published"]
    assert p["top1_differ"] == 3 and p["top1_incidents"] == 2
