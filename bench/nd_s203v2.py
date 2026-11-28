"""M9-S203v2 (amendment M9-S203v2, reports/nd/m9_cause_prereg.md; written before any S203v2 board call).

S203's agent looped (run D1: 0 / 20 won, 1-3 distinct commands per game), so a split there says little. v2 makes the agent play and
makes every reply long enough to study where a changed answer starts:
- one solved example game of the same task type in the prompt (ALFWorld's planner on the first solvable TRAIN game of that type,
  sorted path; never an eval game), with a short templated "Think:" line before every "Act:";
- the reply is "Think: ...\\nAct: <command>", up to 96 tokens (S203: 24), greedy, seed 0, no prompt cache, date pinned;
- every call logs the prompt's sha256, the reply, its tokens with log-probabilities and the top-2 alternatives.
Eval games, step cap, history (last 8 actions) and environment: S203's (bench/nd_s203.py), unchanged.

    python -m bench.nd_s203v2 run <label> <out dir> [--url URL] [--data DIR] [--games N] [--split valid_unseen|dev]
    python -m bench.nd_s203v2 score <out dir>
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

from bench import nd_s203 as S

MAX_TOKENS = 96
DEMO_OBS_CHARS = 160
DEMO_GAMES = {   # first solvable train game per task type, sorted path (fixed 2026-11-28 before any S203v2 call)
    "look_at_obj_in_light": "look_at_obj_in_light-AlarmClock-None-DeskLamp-301/trial_T20190907_174127_043461",
    "pick_and_place_simple": "pick_and_place_simple-AlarmClock-None-Desk-307/trial_T20190907_072303_146844",
    "pick_clean_then_place_in_recep": "pick_clean_then_place_in_recep-Apple-None-DiningTable-19/trial_T20190907_230021_185388",
    "pick_cool_then_place_in_recep": "pick_cool_then_place_in_recep-Apple-None-CounterTop-14/trial_T20190909_044958_536304",
    "pick_heat_then_place_in_recep": "pick_heat_then_place_in_recep-Apple-None-CounterTop-2/trial_T20190908_112534_364453",
    "pick_two_obj_and_place": "pick_two_obj_and_place-AlarmClock-None-Desk-304/trial_T20190907_215326_695860",
}
INSTR = ("You are an agent in a household text game. Each turn, write one short thought about what you have seen and what to do "
         "next, then one command copied exactly from the list of available commands.\nReply in exactly this form:\n"
         "Think: <your thought>\nAct: <command>\n")


def task_type(gamefile: str) -> str:
    return json.loads((Path(gamefile).parent / "traj_data.json").read_text())["task_type"]


def thought(action: str, task: str) -> str:
    """Templated demo thought for a planner action (scaffolding for the example only; never scored)."""
    a = action.split()
    if action.startswith("go to "):
        return f"My task is to {task}. I have not checked {action[6:]} yet, so I go there next."
    if a[0] == "take":
        return f"I see the {a[1]} here and the task needs it, so I take it."
    if a[0] == "move":
        return f"I am holding the {a[1]} and the task wants it at {action.split(' to ')[-1]}, so I put it there."
    if a[0] in ("heat", "cool", "clean"):
        return f"The task needs the {a[1]} {a[0]}ed before placing it, and {action.split(' with ')[-1]} can do that, so I use it."
    if a[0] == "use":
        return f"I hold the object and the {' '.join(a[1:])} is here; turning it on lets me look at the object in its light."
    if a[0] == "open":
        return f"The {' '.join(a[1:])} is closed, so I open it to see inside."
    return "This step moves the task forward."


def task_of(intro: str) -> str:
    m = re.search(r"Your task is to: (.*?)\.?\s*$", intro.strip())
    return m.group(1) if m else "finish the task"


def make_env(gamefile: str, policy: bool = False):
    import textworld
    import textworld.gym
    from alfworld.agents.environment.alfred_tw_env import AlfredDemangler, AlfredInfos
    infos = textworld.EnvInfos(won=True, admissible_commands=True, policy_commands=policy, extras=["gamefile"])
    env_id = textworld.gym.register_games([gamefile], infos, batch_size=1, asynchronous=False, max_episode_steps=S.MAX_STEPS,
                                          wrappers=[AlfredDemangler(shuffle=False), AlfredInfos])
    return textworld.gym.make(env_id)


def demo_text(data_dir: str, ttype: str) -> str:
    gf = str(Path(data_dir) / "json_2.1.1" / "train" / DEMO_GAMES[ttype] / "game.tw-pddl")
    env = make_env(gf, policy=True)
    obs, inf = env.reset()
    intro, plan, lines = obs[0].strip(), list(inf["policy_commands"][0]), []
    task = task_of(intro)
    won = False
    for act in plan:
        obs, _, dones, inf = env.step([act])
        lines.append(f"Think: {thought(act, task)}\nAct: {act}\n{obs[0].strip()[:DEMO_OBS_CHARS]}")
        won = bool(inf["won"][0])
        if dones[0]:
            break
    env.close()
    assert won, f"planner demo did not win: {ttype}"
    intro = intro.split("-= Welcome to TextWorld, ALFRED! =-")[-1].strip()
    return f"{intro}\n" + "\n".join(lines) + "\n"


def build_prompt(demo: str, intro: str, history: list[tuple[str, str]], admissible: list[str]) -> str:
    h = "".join(f"Act: {a}\n{o.strip()}\n" for a, o in history[-S.HISTORY:])
    intro = intro.split("-= Welcome to TextWorld, ALFRED! =-")[-1].strip()
    return (f"{INSTR}\nA solved example game:\n{demo}\nYour game:\n{intro}\n{h}"
            f"Available commands: {', '.join(admissible)}\n")


def parse_action(reply: str) -> str:
    for line in (reply or "").splitlines():
        if line.strip().lower().startswith("act:"):
            return line.strip()[4:].strip().rstrip(".")
    return S.parse_action((reply or "").replace("Think:", ""))


def http_call(url: str):
    def call(prompt: str) -> dict:
        body = {"messages": [{"role": "user", "content": prompt}], "temperature": 0, "seed": 0, "max_tokens": MAX_TOKENS,
                "cache_prompt": False, "logprobs": True, "top_logprobs": 2,
                "chat_template_kwargs": {"date_string": os.environ.get("ND_DATE_STRING", S.DATE)}}
        t0 = time.perf_counter()
        req = urllib.request.Request(url + "/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=600) as f:
                r = json.loads(f.read())
            u, ch = r.get("usage") or {}, r["choices"][0]
            toks = [{"t": c.get("token"), "id": c.get("id"), "lp": c.get("logprob"),
                     "top": [[x.get("token"), x.get("logprob")] for x in (c.get("top_logprobs") or [])[:2]]}
                    for c in ((ch.get("logprobs") or {}).get("content") or [])]
            return {"status": "ok", "reply": ch["message"]["content"], "tokens": toks, "prompt_tokens": u.get("prompt_tokens"),
                    "answer_tokens": u.get("completion_tokens"), "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}
        except Exception as e:
            return {"status": "error", "error": str(e)[:300], "reply": "", "tokens": [], "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}
    return call


def run_game(env, call, demo: str) -> dict:
    obs, infos = env.reset()
    intro, history, steps, won = obs[0], [], [], False
    for k in range(S.MAX_STEPS):
        adm = list(infos["admissible_commands"][0])
        prompt = build_prompt(demo, intro, history, adm)
        res = call(prompt)
        action = parse_action(res.get("reply", ""))
        obs, _, dones, infos = env.step([action])
        won = bool(infos["won"][0])
        steps.append({"step": k, "action": action, "admissible": action in adm, "obs": obs[0][:300],
                      "prompt_sha": hashlib.sha256(prompt.encode()).hexdigest()[:16]}
                     | {x: res.get(x) for x in ("status", "reply", "tokens", "prompt_tokens", "answer_tokens", "latency_ms")})
        history.append((action, obs[0]))
        if dones[0]:
            break
    return {"steps": steps, "won": won}


PER_TYPE = 4      # M9-S203v2e: 4 games per task type x 6 types = 24


def balanced_games(data_dir: str, per_type: int = PER_TYPE) -> list[str]:
    """M9-S203v2e: valid_unseen, S203's filters; per task type, cycle through that type's rooms (scene number, sorted) and take the
    next game by sorted path in each, until per_type games. Fixed by rule before any S203v2e call."""
    root = Path(data_dir) / "json_2.1.1" / "valid_unseen"
    by: dict = {}
    for traj in sorted(root.rglob("traj_data.json")):
        d = traj.parent
        if "movable" in str(d) or "Sliced" in str(d) or not (d / "game.tw-pddl").exists():
            continue
        tt = json.loads(traj.read_text()).get("task_type")
        if tt in S.TASK_TYPES and json.loads((d / "game.tw-pddl").read_text()).get("solvable"):
            scene = d.parent.name.split("-")[-1]
            by.setdefault(tt, {}).setdefault(scene, []).append(str(d / "game.tw-pddl"))
    out = []
    for tt in sorted(by):
        rooms = sorted(by[tt], key=lambda x: int(x)) ; picked, k = [], 0
        while len(picked) < per_type and any(by[tt][r] for r in rooms):
            r = rooms[k % len(rooms)]; k += 1
            if by[tt][r]:
                picked.append(by[tt][r].pop(0))
        out += picked
    return out


def dev_games(data_dir: str, n: int = 3) -> list[str]:
    """Train games for the laptop prompt check: the first solvable train game of three task types, after the demo game."""
    root, out, used = Path(data_dir) / "json_2.1.1" / "train", [], {v.split("/")[0] for v in DEMO_GAMES.values()}   # demo scenes
    want = ["pick_and_place_simple", "pick_heat_then_place_in_recep", "look_at_obj_in_light"][:n]
    for traj in sorted(root.rglob("traj_data.json")):
        d = traj.parent
        rel = str(d.relative_to(root))
        if rel.split("/")[0] in used or "movable" in rel or "Sliced" in rel or not (d / "game.tw-pddl").exists():
            continue
        tt = json.loads(traj.read_text()).get("task_type")
        if tt in want and json.loads((d / "game.tw-pddl").read_text()).get("solvable"):
            out.append(str(d / "game.tw-pddl")); want.remove(tt)
        if not want:
            break
    return out


# ---------- scoring ----------

def first_token_diff(ta: list[dict], tb: list[dict]) -> int | None:
    for i, (x, y) in enumerate(itertools.zip_longest(ta, tb)):
        if (x or {}).get("t") != (y or {}).get("t"):
            return i
    return None


def gap(tok: dict) -> float | None:
    top = tok.get("top") or []
    if len(top) < 2 or top[0][1] is None or top[1][1] is None:
        return None
    return float(top[0][1]) - float(top[1][1])


def mann_whitney_less(x: list[float], y: list[float]) -> float:
    """One-sided p that x tends to be smaller than y (normal approximation with tie correction)."""
    n1, n2 = len(x), len(y)
    if n1 == 0 or n2 == 0:
        return float("nan")
    allv = sorted([(v, 0) for v in x] + [(v, 1) for v in y])
    ranks, i, ties = [0.0] * len(allv), 0, 0.0
    while i < len(allv):
        j = i
        while j + 1 < len(allv) and allv[j + 1][0] == allv[i][0]:
            j += 1
        r = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[k] = r
        t = j - i + 1; ties += t ** 3 - t; i = j + 1
    r1 = sum(r for r, (_, g) in zip(ranks, allv) if g == 0)
    u1 = r1 - n1 * (n1 + 1) / 2
    n = n1 + n2
    sd = math.sqrt(n1 * n2 / 12 * ((n + 1) - ties / (n * (n - 1)))) if n > 1 else 0
    if sd == 0:
        return float("nan")
    z = (u1 - n1 * n2 / 2 + 0.5) / sd
    return 0.5 * math.erfc(-z / math.sqrt(2))


def score(runs: dict[str, dict[str, dict]], n_games: int = S.N_GAMES) -> dict:
    """runs: label -> game -> {"won": bool, "steps": [...]}; labels D* (default) and C* (cap)."""
    out: dict = {}
    near_first, all_gaps = [], []
    for kind in ("D", "C"):
        labels = sorted(x for x in runs if x.startswith(kind))
        gs = sorted(set().union(*(runs[x].keys() for x in labels))) if labels else []
        split_games, firsts, pairs_same_prompt, reply_pairs, reply_diff, act_diff, in_act = [], [], 0, 0, 0, 0, 0
        len_bins = {"<=24": [0, 0], "25-48": [0, 0], "49-96": [0, 0]}
        first_diff_prompt_same, first_diff_total = 0, 0
        for g in gs:
            fs = []
            for a, b in itertools.combinations(labels, 2):
                if g not in runs[a] or g not in runs[b]:
                    continue
                sa, sb = runs[a][g]["steps"], runs[b][g]["steps"]
                f = S.first_split([s["action"] for s in sa], [s["action"] for s in sb])
                if f is not None:
                    fs.append(f)
                first_reply = None
                for x, y in zip(sa, sb):
                    if x["prompt_sha"] != y["prompt_sha"]:
                        break
                    pairs_same_prompt += 1; reply_pairs += 1
                    n = max(len(x.get("tokens") or []), len(y.get("tokens") or []))
                    bin_ = "<=24" if n <= 24 else "25-48" if n <= 48 else "49-96"
                    len_bins[bin_][0] += 1
                    if x["reply"] != y["reply"]:
                        reply_diff += 1; len_bins[bin_][1] += 1
                        act_diff += x["action"] != y["action"]
                        i = first_token_diff(x.get("tokens") or [], y.get("tokens") or [])
                        if i is not None:
                            pre = "".join(t.get("t") or "" for t in (x.get("tokens") or [])[:i])
                            in_act += "Act:" in pre
                        if first_reply is None:
                            first_reply = (x, y, i)
                if f is not None:
                    first_diff_total += 1
                    if first_reply is not None:
                        first_diff_prompt_same += 1
                        if kind == "D":
                            x, y, i = first_reply
                            gs_ = [gap(t[i]) for t in (x.get("tokens") or [], y.get("tokens") or []) if i is not None and i < len(t)]
                            gs_ = [v for v in gs_ if v is not None]
                            if gs_:
                                near_first.append(min(gs_))     # both runs share the prefix; the closer of their top-2 gaps
            if fs:
                split_games.append(g); firsts.append(min(fs))
        if kind == "D":
            for x in labels:
                for g in runs[x]:
                    for s in runs[x][g]["steps"]:
                        all_gaps += [v for v in (gap(t) for t in (s.get("tokens") or [])) if v is not None]
        acts = [len({s["action"] for s in runs[x][g]["steps"]}) for x in labels for g in runs[x]]
        steps = [s for x in labels for g in runs[x] for s in runs[x][g]["steps"]]
        out[kind] = {"runs": len(labels), "games": len(gs), "games_split": len(split_games), "first_split_step": firsts,
                     "wins_per_run": [sum(runs[x][g]["won"] for g in runs[x]) for x in labels],
                     "median_distinct_actions": sorted(acts)[len(acts) // 2] if acts else None,
                     "admissible_share": round(sum(s.get("admissible", False) for s in steps) / len(steps), 3) if steps else None,
                     "errors": sum(s.get("status") != "ok" for s in steps), "calls": len(steps),
                     "identical_prompt_pairs": pairs_same_prompt, "reply_pairs_differing": reply_diff,
                     "differing_with_action_changed": act_diff, "first_difference_inside_act": in_act,
                     "reply_diff_by_length": {k: v for k, v in len_bins.items()},
                     "splits_with_identical_prompt_first_difference": [first_diff_prompt_same, first_diff_total],
                     "split_game_ids": split_games}
    d, c = out["D"]["games_split"], out["C"]["games_split"]
    complete = (out["D"]["runs"] == 4 and out["C"]["runs"] == 4 and out["D"]["games"] == n_games and out["C"]["games"] == n_games
                and all(out[k]["errors"] <= 0.01 * max(out[k]["calls"], 1) for k in ("D", "C")))
    if not complete:
        out["reading"] = "no reading: incomplete"
    elif d >= S.SPLIT_MIN and c == 0:
        out["reading"] = "a changed answer changes the agent's path"
    elif d == 0:
        out["reading"] = "no split"
    else:
        out["reading"] = "partly"
    out["competence"] = ("agent plays" if (out["D"]["median_distinct_actions"] or 0) >= 5 or sum(out["D"]["wins_per_run"]) > 0
                         else "agent degenerate")
    p = mann_whitney_less(near_first, all_gaps)
    med = lambda v: sorted(v)[len(v) // 2] if v else None
    out["mechanism"] = {"first_difference_gaps": len(near_first), "median_gap_first_difference": med(near_first),
                        "median_gap_all_tokens": med(all_gaps), "p_one_sided": p,
                        "reading": ("divergence starts at near-ties" if near_first and p < 0.05
                                    else "no near-tie signal" if near_first else "no reading: no first differences")}
    return out


def load_runs(d: Path) -> dict:
    runs: dict = {}
    for p in sorted(d.glob("*.jsonl")):
        for line in open(p):
            if line.strip():
                r = json.loads(line)
                runs.setdefault(p.stem, {})[r["game"]] = {"won": r["won"], "steps": r["steps"]}
    return runs


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("label"); r.add_argument("out", type=Path)
    r.add_argument("--url", default="http://127.0.0.1:8080")
    r.add_argument("--data", default=os.environ.get("ALFWORLD_DATA", str(Path.home() / "alfworld-data")))
    r.add_argument("--split", choices=("valid_unseen", "dev", "balanced"), default="valid_unseen")
    s = sub.add_parser("score"); s.add_argument("out", type=Path); s.add_argument("--n-games", type=int, default=S.N_GAMES)
    a = ap.parse_args(argv)
    if a.cmd == "score":
        print(json.dumps(score(load_runs(a.out), a.n_games), indent=1)); return 0
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / f"{a.label}.jsonl"
    if path.exists():
        print(f"{path} exists: a run is never overwritten"); return 1
    gl = S.games(a.data) if a.split == "valid_unseen" else balanced_games(a.data) if a.split == "balanced" else dev_games(a.data)
    if a.split == "valid_unseen" and len(gl) < S.N_GAMES:
        print(f"only {len(gl)} games found under {a.data}"); return 1
    demos: dict = {}
    call = http_call(a.url)
    with open(path, "a") as f:
        for g in gl:
            tt = task_type(g)
            if tt not in demos:
                demos[tt] = demo_text(a.data, tt)
            env = make_env(g)
            res = run_game(env, call, demos[tt])
            env.close()
            f.write(json.dumps({"game": str(Path(g).parent.relative_to(Path(a.data))), "won": res["won"], "steps": res["steps"]}) + "\n")
            f.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
