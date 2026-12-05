"""M9-S203v2 harness (bench/nd_s203v2.py): Think/Act parsing, the step loop, the registered reading, the near-tie mechanism test."""
from bench import nd_s203v2 as V


class FakeEnv:
    def __init__(self):
        self.n = 0

    def reset(self):
        return ["-= Welcome to TextWorld, ALFRED! =-\nRoom.\n\nYour task is to: reach the goal."], {"admissible_commands": [["look", "go to goal"]], "won": [False]}

    def step(self, acts):
        self.n += 1
        won = acts[0] == "go to goal"
        return [f"obs {self.n}"], [0], [won], {"admissible_commands": [["look", "go to goal"]], "won": [won]}


def test_think_act_parsing_and_loop():
    replies = iter(["Think: first look.\nAct: look", "Think: the goal is near.\nAct: go to goal."])
    res = V.run_game(FakeEnv(), lambda p: {"status": "ok", "reply": next(replies), "tokens": []}, "DEMO")
    assert [s["action"] for s in res["steps"]] == ["look", "go to goal"] and res["won"] and all(s["admissible"] for s in res["steps"])
    assert res["steps"][0]["prompt_sha"] != res["steps"][1]["prompt_sha"]
    assert V.parse_action("go to goal") == "go to goal"


def test_prompt_has_demo_instruction_and_commands():
    p = V.build_prompt("DEMO-GAME", "-= Welcome to TextWorld, ALFRED! =-\nRoom. Your task is to: x.", [("look", "o")], ["look", "go to goal"])
    assert "A solved example game:\nDEMO-GAME" in p and "Act: look\no" in p and p.endswith("Available commands: look, go to goal\n")
    assert "Welcome" not in p and "Think: <your thought>" in p


def tok(t, gap=5.0):
    return {"t": t, "lp": -0.01, "top": [[t, -0.01], ["z", -0.01 - gap]]}


def step(action, reply, toks, sha):
    return {"action": action, "reply": reply, "tokens": toks, "prompt_sha": sha, "status": "ok", "admissible": True}


def game(split_at=None, near=0.05):
    """5 identical steps; in the 'other' variant the reply differs at step split_at with a near-tie at the first differing token."""
    base = [step(f"a{k}", f"Think: t\nAct: a{k}", [tok("Think"), tok(":"), tok(f"a{k}")], f"s{k}") for k in range(5)]
    if split_at is None:
        return base, base
    other = [dict(s) for s in base]
    other[split_at] = step("b", "Think: u\nAct: b", [tok("Think"), tok(":"), tok("b")], f"s{split_at}")
    base = [dict(s) for s in base]
    base[split_at] = dict(base[split_at], tokens=[tok("Think"), tok(":"), tok(f"a{split_at}", near)])
    for k in range(split_at + 1, 5):
        other[k] = dict(other[k], prompt_sha=f"o{k}")
    return base, other


def world(d_split=3, c_split=0, near=0.05, n=20):
    runs = {}
    for kind, k in (("D", d_split), ("C", c_split)):
        for i in range(1, 5):
            runs[f"{kind}{i}"] = {}
            for j in range(n):
                a, b = game(2 if j < k else None, near)
                runs[f"{kind}{i}"][f"g{j}"] = {"won": False, "steps": b if (j < k and i == 2) else a}
    return runs


def test_reading_rules():
    assert V.score(world(3, 0))["reading"] == "a changed answer changes the agent's path"
    assert V.score(world(2, 0))["reading"] == "partly"
    assert V.score(world(3, 1))["reading"] == "partly"
    assert V.score(world(0, 0))["reading"] == "no split"
    r = world(3, 0); del r["C4"]
    assert V.score(r)["reading"] == "no reading: incomplete"


def test_first_difference_has_an_identical_prompt_and_mechanism_reads_near_ties():
    out = V.score(world(3, 0, near=0.05))
    assert out["D"]["splits_with_identical_prompt_first_difference"] == [9, 9]
    assert out["mechanism"]["median_gap_first_difference"] == 0.05 and out["mechanism"]["reading"] == "divergence starts at near-ties"
    out = V.score(world(3, 0, near=5.0))
    assert out["mechanism"]["reading"] == "no near-tie signal"


def test_competence_flag():
    assert V.score(world())["competence"] == "agent plays"        # 5 distinct actions per game
    r = world()
    for x in r:
        for g in r[x]:
            r[x][g]["steps"] = [dict(s, action="look") for s in r[x][g]["steps"]]
    assert V.score(r)["competence"] == "agent degenerate"


def test_mann_whitney_direction():
    assert V.mann_whitney_less([0.1, 0.2, 0.3], [5, 6, 7, 8, 9]) < 0.05
    assert V.mann_whitney_less([5, 6, 7], [0.1, 0.2, 0.3, 0.4]) > 0.5


def test_a_split_after_a_prompt_change_is_not_counted_as_identical_prompt():
    r = world(3, 0)
    for j in range(3):                                    # D2's split games: its prompts differ from step 0 (e.g. another observation)
        r["D2"][f"g{j}"]["steps"] = [dict(s, prompt_sha="x" + s["prompt_sha"]) for s in r["D2"][f"g{j}"]["steps"]]
    out = V.score(r)
    assert out["D"]["splits_with_identical_prompt_first_difference"] == [0, 9]
    assert out["mechanism"]["reading"] == "no reading: no first differences"


def test_balanced_games_cycle_rooms_per_type(tmp_path):
    import json as J
    root = tmp_path / "json_2.1.1" / "valid_unseen"
    spec = {"pick_and_place_simple": {"10": 3, "219": 1, "308": 2}, "look_at_obj_in_light": {"308": 6}}
    for tt, rooms in spec.items():
        for room, n in rooms.items():
            for i in range(n):
                d = root / f"{tt}-Obj-None-Rec-{room}" / f"trial_{i}"
                d.mkdir(parents=True)
                (d / "traj_data.json").write_text(J.dumps({"task_type": tt}))
                (d / "game.tw-pddl").write_text(J.dumps({"solvable": True}))
    g = V.balanced_games(str(tmp_path), per_type=4)
    rooms = [x.split("/")[-3].split("-")[-1] for x in g]
    assert len(g) == 8 and rooms[:4] == ["308"] * 4 and rooms[4:] == ["10", "219", "308", "10"]


def test_score_uses_the_given_game_count():
    r = world(3, 0, n=24)
    assert V.score(r)["reading"] == "no reading: incomplete" and V.score(r, 24)["reading"] == "a changed answer changes the agent's path"
