"""bench/nd_agent_spread.py on synthetic tick rows: outcomes, not formulas."""
from bench.nd_agent_spread import spread

RULES = ("published", "model")


def tick(ep, k, reply=False, aligned=True, top1=False, top3=False, actions=False, model_top3=False):
    r = {x: {"top1": False, "top3": False} for x in RULES}
    r["published"] |= {"top1": top1, "top3": top3}
    r["model"] |= {"top1": top1, "top3": top3 or model_top3}
    return {"episode": ep, "tick": k, "reply": reply, "aligned": aligned, "rules": r,
            "state": False, "escalate": False, "actions": actions}


def test_carried_decision_after_a_reply_change():
    ts = [tick("e", 1), tick("e", 2, reply=True, top1=True), tick("e", 3, top1=True, actions=True),
          tick("e", 4, top1=True), tick("e", 5)]
    s = spread(ts)
    assert s["reply_ticks"] == 1 and s["decision_ticks"] == 3
    assert s["decision_same_tick"] == 1 and s["decision_carried"] == 2
    assert s["carried_lags"] == [1, 2] and s["longest_carried_run"] == 2
    assert s["different_at_episode_end"] == []


def test_input_difference_lag_and_unhealed_end():
    ts = [tick("a", 1, reply=True), tick("a", 2, aligned=False), tick("b", 1), tick("b", 2, top3=True)]
    s = spread(ts)
    assert s["input_ticks"] == 1 and s["input_lags"] == [1]
    assert s["carried_lags"] == [None]          # a decision difference with no reply difference before it
    assert sorted(s["different_at_episode_end"]) == ["a", "b"]


def test_rule_choice_matters():
    ts = [tick("e", 1, reply=True, model_top3=True), tick("e", 2, model_top3=True)]
    assert spread(ts, "published")["decision_ticks"] == 0
    m = spread(ts, "model")
    assert m["decision_ticks"] == 2 and m["decision_carried"] == 1


def test_episodes_sorted_by_tick():
    ts = [tick("e", 3, top1=True), tick("e", 1), tick("e", 2, reply=True)]
    assert spread(ts)["carried_lags"] == [1]


def test_actions_count_only_for_the_published_run():
    ts = [tick("e", 1, reply=True), tick("e", 2, actions=True)]
    assert spread(ts, "published")["decision_carried"] == 1
    assert spread(ts, "model")["decision_ticks"] == 0
