"""M9-S201 arm runner: guard v2 (bench/nd_s201.py). One arm per call; the driver does cooling and package checks.

    env -u PYTHONPATH .venv/bin/python -m bench.nd_s201_run <arm> <out dir> <board package dir>
Same arms as M9-S183 (C, D, G1, G3, G1c). The canary (G1 / G1c: one; G3: three) starts with prompt 17 (G3: 17, then the first two others).
Calls go one at a time so the 60 C temperature check can fall between calls. Rows carry "block" and "after_switch"; events carry "trigger".
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from bench.nd_s183_run import CANARIES, FIX_ON_AT_START, MODEL, REQ, WARMUP, BoardOps, BoardSwitch, Guard, NoFixInBuild, SwitchFailed, \
    chat_call, kind_of
from bench.nd_s201 import CANARY_ID, TEMP_CHECK_C

BLOCKS = 5


def canary_requests(doc: dict, n: int) -> list[dict]:
    reqs = doc["requests"]
    first = next(r for r in reqs if str(r["id"]) == CANARY_ID)
    order = [first] + [r for r in reqs if r is not first]
    return [{"prompt": r["prompt"], "max_tokens": r["max_tokens"], "grammar": r.get("grammar")} for r in order[:n]]


def run_arm(arm: str, out: Path, ops, doc: dict, one_call, call_fn=chat_call, blocks: int = BLOCKS, date_string: str | None = None) -> dict:
    kind = kind_of(arm)
    if kind not in ("C", "D") and kind not in CANARIES:
        raise ValueError(f"unknown arm {arm!r}")
    out.mkdir(parents=True, exist_ok=True)
    rows_path, ev_path = out / f"{arm}.jsonl", out / f"{arm}.events.jsonl"
    for p in (rows_path, ev_path):
        if p.exists():
            raise RuntimeError(f"{p} exists: an arm is never overwritten")
    canaries = canary_requests(doc, CANARIES.get(kind, 1))
    kw = {"date_string": date_string} if date_string else {}
    sw = BoardSwitch(ops, arm, out)
    ops.start(["ND_HMX_NHVX=1"] if kind in FIX_ON_AT_START else [])
    for _ in range(WARMUP):
        call_fn(ops.url, canaries[0], **kw)
    guard = Guard(ops.url, canaries, sw, startup_log=ops.log, call_fn=call_fn, date_string=date_string) if kind in CANARIES else None
    switched, temp_done, err = kind in FIX_ON_AT_START, False, None

    def check(k: int, trigger: str) -> None:
        nonlocal switched, err
        try:
            ev = guard.before_block()
        except (NoFixInBuild, SwitchFailed) as e:
            ev = {"switched": False, "guard_error": f"{type(e).__name__}: {e}"}
            err = ev["guard_error"]
        ev = ev | {"block": k, "trigger": trigger, "cpu_max_c": ops.temp(), "laptop_time": time.strftime("%F %T")}
        if ev.get("switched"):
            switched = True
        with open(ev_path, "a") as f:
            f.write(json.dumps(ev) + "\n")

    for k in range(blocks):
        if guard is not None:
            check(k, "block")
        for req in doc["requests"]:
            if err:
                break
            if guard is not None and not temp_done and not (switched and kind != "G1c"):
                t = ops.temp()
                if t is not None and t >= TEMP_CHECK_C:
                    temp_done = True
                    check(k, "temp")
            r = one_call(ops.url, arm, req)
            with open(rows_path, "a") as f:
                f.write(json.dumps(r | {"block": k, "after_switch": switched and kind not in FIX_ON_AT_START}) + "\n")
        if err:
            break
    sw.save_log()
    ops.stop()
    (out / f"{arm}.done").write_text("done\n" if not err else f"guard error: {err}\n")
    return {"arm": arm, "segments": sw.seg + 1, "error": err, "temp_check": temp_done}


def probs_one(model: str, build: str):
    from bench import nd_probs

    def one(url: str, arm: str, req: dict) -> dict:
        tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"nd_s201_{os.getpid()}_{arm}.jsonl"
        nd_probs.run({"requests": [req]}, url, "npu", model, build, arm, 1, str(tmp))
        rows = [json.loads(x) for x in open(tmp) if x.strip()]
        tmp.unlink()
        return rows[0]
    return one


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arm"); ap.add_argument("out"); ap.add_argument("pkg"); ap.add_argument("--model", default=MODEL)
    ap.add_argument("--build", default="6da564e17")
    a = ap.parse_args(argv)
    doc = json.load(open(REQ))
    ops = BoardOps(a.model, a.pkg)
    try:
        r = run_arm(a.arm, Path(a.out), ops, doc, probs_one(a.model, a.build), date_string=os.environ.get("ND_DATE_STRING") or None)
    except Exception as e:
        print(json.dumps({"arm": a.arm, "fatal": f"{type(e).__name__}: {e}"}))
        return 2
    print(json.dumps(r))
    return 1 if r["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
