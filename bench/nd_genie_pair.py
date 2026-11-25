"""M9-G1b runner: Genie calls in pairs, run either at the same moment (concurrent) or one after the other (sequential), same heat gate.

    python -m bench.nd_genie_pair run reports/data/nd_stress_genie_1400.json --out results/nd/m9_g1b_sm8750/pairs.jsonl \
        --serial 1d9c8f40 --ld-path ... --adsp-path ... --config genie_config_nd_cap200_sm8750.json --hold-c 80

Step s (0 .. STEPS-1): prompt pair (i, i+3 mod 6) with i = s mod 6; mode from the repeating block con, seq, seq, con. Over 144 steps every
prompt is in each slot and each mode equally often (12 x each). Concurrent: wait until cpu_max_c <= hold, then start both calls in two
threads (each its own prompt file on the board). Sequential: wait for the gate, call A; wait for the gate again, call B. One row per call
with the laptop wall-clock start / end, the start temperature, step, mode and slot. Resumable by (step, slot). Registered in
reports/nd/m9_cause_prereg.md, "Amendment M9-G1b", before any call.
"""
from __future__ import annotations

import argparse
import json
import os
import threading
import time

from bench.nd_genie import Board, CONFIG, BUNDLE, parse_reply, prompt_text

STEPS = 144
MODES = ("con", "seq", "seq", "con")
PF = {"A": "_nd_genie_prompt_g1bA.txt", "B": "_nd_genie_prompt_g1bB.txt"}


def plan(n_prompts: int, steps: int = STEPS) -> list[tuple[int, str, int, int]]:
    """(step, mode, prompt index A, prompt index B)."""
    return [(s, MODES[s % len(MODES)], s % n_prompts, (s % n_prompts + n_prompts // 2) % n_prompts) for s in range(steps)]


def _call(board, req: dict, tag: str, clock=time.time) -> dict:
    if not board.push_prompt(prompt_text(req)):
        return {"status": "error", "error": "prompt push: sha256 mismatch", "reply": None}
    t0 = clock()
    rc, out, err = board.generate(tag)
    t1 = clock()
    reply = parse_reply(out)
    return {"status": "ok" if rc == 0 and reply is not None else "error", "rc": rc, "reply": reply,
            "t_start_s": t0, "t_end_s": t1, "latency_ms": (t1 - t0) * 1000, "stderr_tail": err[-300:]}


def gate(temp, hold_c: float, sleep=time.sleep, poll_s: float = 5.0) -> tuple[float | None, float]:
    waited, c = 0.0, temp().get("cpu_max_c")
    while c is None or c > hold_c:
        sleep(poll_s)
        waited += poll_s
        c = temp().get("cpu_max_c")
    return c, waited


def run(doc: dict, boards: dict, out_path: str, hold_c: float = 80.0, temp=None, steps: int = STEPS,
        sleep=time.sleep, clock=time.time, poll_s: float = 5.0) -> dict:
    if temp is None:
        def temp():
            from bench.board import chip_temperature
            return {"cpu_max_c": chip_temperature().get("cpu_max_c")}
    reqs = doc["requests"]
    done = set()
    if os.path.exists(out_path):
        for ln in open(out_path):
            r = json.loads(ln)
            done.add((r["step"], r["slot"]))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    counts = {"ok": 0, "error": 0}
    with open(out_path, "a") as f:
        def write(row):
            counts[row["status"]] += 1
            f.write(json.dumps(row) + "\n")
            f.flush()
        for s, mode, ia, ib in plan(len(reqs), steps):
            if (s, "A") in done and (s, "B") in done:
                continue
            base = {"step": s, "mode": mode, "runtime": "genie"}
            if mode == "con":
                c, w = gate(temp, hold_c, sleep, poll_s)
                res = {}
                th = {k: threading.Thread(target=lambda k=k, i=i: res.__setitem__(k, _call(boards[k], reqs[i], f"g1b_{s}_{k}_{time.time_ns()}", clock)))
                      for k, i in (("A", ia), ("B", ib))}
                for t in th.values():
                    t.start()
                for t in th.values():
                    t.join()
                for k, i in (("A", ia), ("B", ib)):
                    write(base | {"slot": k, "id": reqs[i]["id"], "session": f"{mode}_{k}", "start_cpu_c": c, "hold_wait_s": w} | res[k])
            else:
                for k, i in (("A", ia), ("B", ib)):
                    c, w = gate(temp, hold_c, sleep, poll_s)
                    write(base | {"slot": k, "id": reqs[i]["id"], "session": f"{mode}_{k}", "start_cpu_c": c, "hold_wait_s": w}
                          | _call(boards[k], reqs[i], f"g1b_{s}_{k}_{time.time_ns()}", clock))
    return counts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    r = sub.add_parser("run")
    r.add_argument("requests"); r.add_argument("--out", required=True)
    r.add_argument("--serial", default=os.environ.get("ANDROID_SERIAL", "1d9c8f40"))
    r.add_argument("--bundle", default=BUNDLE); r.add_argument("--config", default=CONFIG)
    r.add_argument("--ld-path", default=None); r.add_argument("--adsp-path", default=None)
    r.add_argument("--hold-c", type=float, default=80.0); r.add_argument("--steps", type=int, default=STEPS)
    a = ap.parse_args(argv)
    boards = {k: Board(a.serial, a.bundle, a.config, a.ld_path, a.adsp_path, PF[k]) for k in ("A", "B")}
    print(run(json.load(open(a.requests)), boards, a.out, hold_c=a.hold_c, steps=a.steps))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
