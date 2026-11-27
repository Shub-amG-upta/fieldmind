"""M9-S203 (A3): a public multi-step agent benchmark, ALFWorld (amendment M9-S203, reports/nd/m9_cause_prereg.md; written before any call).

Host side; runs under the ALFWorld venv (~/alfworld-venv312, Python 3.12), not the project's .venv. ALFWorld text games, eval split valid_unseen,
the first 20 solvable games by sorted path (ALFWorld's own filters: task types 1-6, no 'movable' / 'Sliced', solvable). A ReAct-style
prompt (task, the admissible commands, the last 8 steps) to the NPU lane's llama-server, greedy (temperature 0, seed 0, no prompt cache),
at most 30 steps per game, the reply's first line is the action. Date pinned through the chat template as every agent run.

    python -m bench.nd_s203 run <label> <out dir> [--url URL] [--data DIR]       one run over the 20 games
    python -m bench.nd_s203 score <out dir>                                         runs D1..D5, C1..C5
"""
from __future__ import annotations

import itertools
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

N_GAMES, MAX_STEPS, HISTORY, MAX_TOKENS = 20, 30, 8, 24
SPLIT_MIN = 3                       # registered: >= 3 of 20 games split under the default
TASK_TYPES = {"pick_and_place_simple", "look_at_obj_in_light", "pick_clean_then_place_in_recep",
              "pick_heat_then_place_in_recep", "pick_cool_then_place_in_recep", "pick_two_obj_and_place"}
DATE = "26 Jul 2024"


def games(data_dir: str, n: int = N_GAMES) -> list[str]:
    root = Path(data_dir) / "json_2.1.1" / "valid_unseen"
    out = []
    for traj in sorted(root.rglob("traj_data.json")):
        d = traj.parent
        if "movable" in str(d) or "Sliced" in str(d):
            continue
        gf = d / "game.tw-pddl"
        if not gf.exists():
            continue
        if json.loads(traj.read_text()).get("task_type") not in TASK_TYPES:
            continue
        if not json.loads(gf.read_text()).get("solvable"):
            continue
        out.append(str(gf))
    return sorted(out)[:n]


def make_env(gamefile: str):
    import textworld
    import textworld.gym
    from alfworld.agents.environment.alfred_tw_env import AlfredDemangler, AlfredInfos
    infos = textworld.EnvInfos(won=True, admissible_commands=True, extras=["gamefile"])
    env_id = textworld.gym.register_games([gamefile], infos, batch_size=1, asynchronous=False, max_episode_steps=MAX_STEPS,
                                          wrappers=[AlfredDemangler(shuffle=False), AlfredInfos])
    return textworld.gym.make(env_id)


def build_prompt(intro: str, history: list[tuple[str, str]], admissible: list[str]) -> str:
    h = "".join(f"> {a}\n{o.strip()}\n" for a, o in history[-HISTORY:])
    cmds = ", ".join(admissible)
    return ("You are an agent in a household text game. Reply with exactly one command from the list, nothing else.\n\n"
            f"{intro.strip()}\n\n{h}Available commands: {cmds}\n> ")


def parse_action(reply: str) -> str:
    line = (reply or "").strip().splitlines()[0] if (reply or "").strip() else ""
    return line.lstrip("> ").strip().rstrip(".")


def http_call(url: str):
    def call(prompt: str) -> dict:
        body = {"messages": [{"role": "user", "content": prompt}], "temperature": 0, "seed": 0, "max_tokens": MAX_TOKENS,
                "cache_prompt": False, "chat_template_kwargs": {"date_string": os.environ.get("ND_DATE_STRING", DATE)}}
        t0 = time.perf_counter()
        req = urllib.request.Request(url + "/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as f:
                r = json.loads(f.read())
            u = r.get("usage") or {}
            return {"status": "ok", "reply": r["choices"][0]["message"]["content"], "prompt_tokens": u.get("prompt_tokens"),
                    "answer_tokens": u.get("completion_tokens"), "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}
        except Exception as e:
            return {"status": "error", "error": str(e)[:300], "reply": "", "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}
    return call


def run_game(env, call) -> dict:
    obs, infos = env.reset()
    intro, history, steps, won = obs[0], [], [], False
    for k in range(MAX_STEPS):
        adm = list(infos["admissible_commands"][0])
        res = call(build_prompt(intro, history, adm))
        action = parse_action(res.get("reply", ""))
        obs, _, dones, infos = env.step([action])
        won = bool(infos["won"][0])
        steps.append({"step": k, "action": action, "obs": obs[0][:300]} | {x: res.get(x) for x in ("status", "reply", "prompt_tokens", "answer_tokens", "latency_ms")})
        history.append((action, obs[0]))
        if dones[0]:
            break
    return {"steps": steps, "won": won}


# ---------- scoring ----------

def first_split(a: list[str], b: list[str]) -> int | None:
    for i, (x, y) in enumerate(itertools.zip_longest(a, b)):
        if x != y:
            return i
    return None


def score(runs: dict[str, dict[str, dict]]) -> dict:
    """runs: label -> game -> {"actions": [...], "won": bool}. Labels D* (default) and C* (cap)."""
    out: dict = {}
    for kind in ("D", "C"):
        labels = sorted(x for x in runs if x.startswith(kind))
        gs = sorted(set().union(*(runs[x].keys() for x in labels))) if labels else []
        split_games, firsts = [], []
        for g in gs:
            fs = [first_split(runs[a][g]["actions"], runs[b][g]["actions"]) for a, b in itertools.combinations(labels, 2)
                  if g in runs[a] and g in runs[b]]
            fs = [f for f in fs if f is not None]
            if fs:
                split_games.append(g)
                firsts.append(min(fs))
        wins = [sum(runs[x][g]["won"] for g in runs[x]) for x in labels]
        out[kind] = {"runs": len(labels), "games": len(gs), "games_split": len(split_games), "first_split_step": firsts,
                     "wins_per_run": wins, "split_game_ids": split_games}
    d, c = out["D"]["games_split"], out["C"]["games_split"]
    complete = out["D"]["runs"] == 5 and out["C"]["runs"] == 5 and out["D"]["games"] == N_GAMES and out["C"]["games"] == N_GAMES
    if not complete:
        out["reading"] = "no reading: incomplete"
    elif d >= SPLIT_MIN and c == 0:
        out["reading"] = "a changed answer changes the agent's path"
    elif d == 0:
        out["reading"] = "no split"
    else:
        out["reading"] = "partly"
    return out


def load_runs(d: Path) -> dict:
    runs: dict = {}
    for p in sorted(d.glob("*.jsonl")):
        label = p.stem
        for line in open(p):
            if line.strip():
                r = json.loads(line)
                runs.setdefault(label, {})[r["game"]] = {"actions": [s["action"] for s in r["steps"]], "won": r["won"]}
    return runs


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("label"); r.add_argument("out", type=Path)
    r.add_argument("--url", default="http://127.0.0.1:8080"); r.add_argument("--data", default=os.environ.get("ALFWORLD_DATA", str(Path.home() / "alfworld-data")))
    s = sub.add_parser("score"); s.add_argument("out", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "score":
        print(json.dumps(score(load_runs(a.out)), indent=1))
        return 0
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / f"{a.label}.jsonl"
    if path.exists():
        print(f"{path} exists: a run is never overwritten"); return 1
    gl = games(a.data)
    if len(gl) < N_GAMES:
        print(f"only {len(gl)} games found under {a.data}"); return 1
    call = http_call(a.url)
    with open(path, "a") as f:
        for g in gl:
            env = make_env(g)
            res = run_game(env, call)
            env.close()
            f.write(json.dumps({"game": str(Path(g).parent.relative_to(Path(a.data))), "won": res["won"], "steps": res["steps"]}) + "\n")
            f.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
