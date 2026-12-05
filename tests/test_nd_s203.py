"""M9-S203 harness (bench/nd_s203.py): the step loop on a fake environment, prompt bounds, and the registered reading."""
from bench import nd_s203 as S


class FakeEnv:
    """Win after the action 'go to goal'; admissible commands fixed."""

    def __init__(self):
        self.n = 0

    def reset(self):
        return ["You are in a room. Your task is to: reach the goal."], {"admissible_commands": [["look", "go to goal"]], "won": [False]}

    def step(self, acts):
        self.n += 1
        won = acts[0] == "go to goal"
        return [f"obs {self.n}"], [0], [won], {"admissible_commands": [["look", "go to goal"]], "won": [won]}


def test_run_game_stops_on_win_and_records_actions():
    replies = iter(["look", "> go to goal.\nextra"])
    res = S.run_game(FakeEnv(), lambda p: {"status": "ok", "reply": next(replies)})
    assert [s["action"] for s in res["steps"]] == ["look", "go to goal"] and res["won"]


def test_run_game_caps_steps():
    res = S.run_game(FakeEnv(), lambda p: {"status": "ok", "reply": "look"})
    assert len(res["steps"]) == S.MAX_STEPS and not res["won"]


def test_prompt_keeps_only_the_last_8_steps():
    hist = [(f"a{i}", f"o{i}") for i in range(20)]
    p = S.build_prompt("intro", hist, ["look"])
    assert "> a19" in p and "> a12" in p and "> a11" not in p


def runs(d_split=3, c_split=0, n=20):
    out = {}
    for kind, k in (("D", d_split), ("C", c_split)):
        for i in range(1, 6):
            out[f"{kind}{i}"] = {f"g{j}": {"actions": ["a", "b", "x" if (j < k and i == 2) else "c"], "won": False} for j in range(n)}
    return out


def test_reading_rules():
    assert S.score(runs(3, 0))["reading"] == "a changed answer changes the agent's path"
    assert S.score(runs(2, 0))["reading"] == "partly"
    assert S.score(runs(3, 1))["reading"] == "partly"
    assert S.score(runs(0, 0))["reading"] == "no split"
    r = runs(3, 0); del r["C5"]
    assert S.score(r)["reading"] == "no reading: incomplete"


def test_first_split_step_and_length_difference():
    assert S.first_split(["a", "b"], ["a", "c"]) == 1
    assert S.first_split(["a"], ["a", "b"]) == 1
    assert S.first_split(["a", "b"], ["a", "b"]) is None
    assert S.score(runs(3, 0))["D"]["first_split_step"] == [2, 2, 2]
