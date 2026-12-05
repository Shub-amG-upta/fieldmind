"""M9-S185 arm runner: one arm of "does F16 vary when hot" on a board (amendment M9-S185, reports/nd/m9_cause_prereg.md).

    env -u PYTHONPATH .venv/bin/python -m bench.nd_s185_run <arm> <out dir> <board package dir>
Arm name = <C|D><4|h>[c|h]_<a|b> (see bench/nd_s185.py). A hot arm first runs a HEAT PHASE: the lane (same model, default environment) serves the 20 agent prompts
back to back until cpu_max_c >= 74.5 C or 15 min have passed, is stopped, and the arm starts at once; no heat step starts at cpu >= 95 C. Cooling before cool arms is
the driver's job. Writes <arm>.jsonl, <arm>.lane.log, <arm>.start.json (cpu_max_c just before the first counted call, the heat phase record), <arm>.done.
Two warm-up calls of the first prompt follow every start (sent, not used). Never overwrites an arm.
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path

from bench.nd_s185 import HOT_C, RETRY_BASELINES_C, SAFE_C

HEAT_MAX_S, WARMUP = 900, 2
MODELS = {"4": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "h": "gemma-3-1b-it-qat-F16.gguf"}
REQ = "reports/data/nd_m9_first20.json"


class BaselineTooWarm(RuntimeError):
    """The loaded arm missed its registered baseline temperature."""


def check_safe_temp(temp: float | None) -> None:
    if temp is None or not math.isfinite(temp) or temp >= SAFE_C:
        raise RuntimeError(f"Missing or unsafe CPU temperature: {temp}")


class BoardOps:
    def __init__(self, pkg: str):
        from bench import board
        self.board, self.pkg = board, pkg
        self.url = f"http://localhost:{board.LANE_PORT['npu'] + board.host_port_offset()}"

    def start(self, model: str, env: list[str]) -> None:
        info, rc = self.board.guarded_start("npu", model, pkg=self.pkg, nd_env=tuple(env))
        if rc:
            raise RuntimeError(f"board start refused or failed: {info.get('guard')}")

    def stop(self) -> None:
        rec, rc = self.board.checked_stop()
        if rc:
            raise RuntimeError(f"llama-server still running after stop: {rec}")

    def log(self) -> str:
        return self.board.lane_log("npu")

    def temp(self) -> float | None:
        try:
            return self.board.chip_temperature().get("cpu_max_c")
        except Exception:
            return None


def heat_phase(ops, model: str, block, hot_c: float = HOT_C, max_s: float = HEAT_MAX_S, clock=time.monotonic) -> dict:
    """Serve prompts back to back until hot enough or out of time. Returns the record; raises if the chip is already at the safety limit."""
    t0 = ops.temp()
    if t0 is not None and t0 >= SAFE_C:
        raise RuntimeError(f"cpu_max_c {t0} >= {SAFE_C}: no heat step starts this hot")
    ops.start(model, [])
    start, passes, t = clock(), 0, t0
    while True:
        t = ops.temp()
        if t is not None and t >= hot_c:
            break
        if clock() - start >= max_s:
            break
        if t is not None and t >= SAFE_C:
            break
        block(ops.url, "heat", passes)
        passes += 1
    ops.stop()
    return {"start_c": t0, "end_c": t, "passes": passes, "seconds": round(clock() - start, 1), "reached": bool(t is not None and t >= hot_c)}


def heat_topup(ops, block, hot_c: float = HOT_C, max_s: float = HEAT_MAX_S, clock=time.monotonic) -> dict:
    """M9-S185 r3: on the loaded arm's own server, after the warm-ups, serve uncounted 20-prompt passes until cpu_max_c >= hot_c
    (or max_s passes, or the safety limit). Rows are discarded; nothing here is counted."""
    start, passes = clock(), 0
    t = ops.temp()
    t0 = t
    while t is not None and t < hot_c and t < SAFE_C and clock() - start < max_s:
        block(ops.url, "heat", passes)
        passes += 1
        t = ops.temp()
    return {"start_c": t0, "end_c": t, "passes": passes, "seconds": round(clock() - start, 1), "reached": bool(t is not None and t >= hot_c)}


def run_arm(arm: str, out: Path, ops, doc: dict, block, call_fn, heat=heat_phase, *, baseline_c: int | None = None, topup: bool = False) -> dict:
    from bench.nd_s185 import parts
    kind, fmt, cond, _ = parts(arm)
    model = MODELS[fmt]
    out.mkdir(parents=True, exist_ok=True)
    rows_path = out / f"{arm}.jsonl"
    if rows_path.exists() or (out / f"{arm}.done").exists():
        raise RuntimeError(f"{arm} exists: an arm is never overwritten")
    if baseline_c is not None:
        check_safe_temp(ops.temp())
    heat_rec = heat(ops, model, block) if cond == "hot" else None
    ops.start(model, ["ND_HMX_NHVX=1"] if kind == "C" else [])
    try:
        if baseline_c is not None:
            check_safe_temp(ops.temp())
        canary = {"prompt": doc["requests"][0]["prompt"], "max_tokens": doc["requests"][0]["max_tokens"], "grammar": doc["requests"][0].get("grammar")}
        for _ in range(WARMUP):
            call_fn(ops.url, canary)
        topup_rec = heat_topup(ops, block) if (topup and cond == "hot") else None
        temp = ops.temp()
        start = {"cpu_max_c": temp, "heat_phase": heat_rec, "laptop_time": time.strftime("%F %T")}
        if topup_rec is not None:
            start["heat_topup"] = topup_rec
        if baseline_c is not None:
            start["baseline_max_c"] = baseline_c
        (out / f"{arm}.start.json").write_text(json.dumps(start))
        if baseline_c is not None:
            check_safe_temp(temp)
            if cond == "hot" and temp < HOT_C:
                raise RuntimeError(f"Hot arm starts at {temp} °C, below {HOT_C} °C")
            if cond != "hot" and temp > baseline_c:
                raise BaselineTooWarm(f"Loaded arm starts at {temp} °C, above {baseline_c} °C")
        rows = block(ops.url, arm, 0)
        rows_path.write_text("".join(json.dumps(r) + "\n" for r in rows))
        (out / f"{arm}.lane.log").write_text(ops.log())
    finally:
        ops.stop()
    (out / f"{arm}.done").write_text("done\n")
    return {"arm": arm, "rows": len(rows), "start_c": start["cpu_max_c"], "heat": heat_rec}


def probs_block(doc: dict, model_of, build: str):
    from bench import nd_probs

    def block(url: str, arm: str, k: int) -> list[dict]:
        model = MODELS[arm.split("_")[0][1]] if arm != "heat" else model_of()
        tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"nd_s185_{os.getpid()}_{arm}_{k}.jsonl"
        nd_probs.run(doc, url, "npu", model, build, arm, 5 if arm != "heat" else 1, str(tmp))
        rows = [json.loads(x) for x in open(tmp) if x.strip()]
        tmp.unlink()
        return rows
    return block


def main(argv=None) -> int:
    import argparse
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from bench.nd_s185 import parts
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arm"); ap.add_argument("out"); ap.add_argument("pkg"); ap.add_argument("--build", default="d0449474e")
    ap.add_argument("--baseline-c", type=int, choices=RETRY_BASELINES_C)
    ap.add_argument("--topup", action="store_true", help="M9-S185 r3: uncounted heat passes after the warm-ups until >= 74.5 C")
    a = ap.parse_args(argv)
    from bench import nd_probs
    doc = json.load(open(REQ))
    _, fmt, _, _ = parts(a.arm)
    ops = BoardOps(a.pkg)
    call_fn = lambda url, req: nd_probs.call(url, req)  # noqa: E731
    try:
        r = run_arm(a.arm, Path(a.out), ops, doc, probs_block(doc, lambda: MODELS[fmt], a.build), call_fn,
                    baseline_c=a.baseline_c, topup=a.topup)
    except BaselineTooWarm as e:
        print(json.dumps({"arm": a.arm, "baseline_miss": str(e)}))
        return 75
    except Exception as e:
        print(json.dumps({"arm": a.arm, "fatal": f"{type(e).__name__}: {e}"}))
        return 2
    print(json.dumps(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
