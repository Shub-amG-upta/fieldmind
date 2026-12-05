"""M9-S183 / M9-S184 arm runner: one arm of the ndguard end-to-end run on a board (amendment M9-S183, reports/nd/m9_cause_prereg.md).

    env -u PYTHONPATH .venv/bin/python -m bench.nd_s183_run <arm> <out dir> <board package dir> [--model M] [--blocks 5]
Arm kinds: C (fix all session, no guard), D (default, no guard), G1 / G3 (default start, guard with one / three canaries),
G1c (fix on from the start, guard with one canary). The driver (results/nd/run_m9_s183.sh) does cooling, the package check and the temperature log.

Per arm it writes <arm>.jsonl (rows with "block"), <arm>.events.jsonl (the guard's events plus the chip temperature), <arm>.seg<k>.lane.log (the
server's own log, saved before every restart and at the end), <arm>.done. The guard is the released ndguard code (tools/ndguard); the switch is
`bench.board` (stop, start with ND_LANE_ENV), as the M9-S162 driver restarted. Two warm-up calls of the canary prompt follow every start (sent, not used).
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "ndguard"))
from ndguard import core, switch  # noqa: E402
from ndguard.client import chat_call  # noqa: E402
from ndguard.guard import Guard, NoFixInBuild, SwitchFailed  # noqa: E402

MODEL = "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf"
REQ = "reports/data/nd_m9_first20.json"
BLOCKS = 5
WARMUP = 2
CANARIES = {"G1": 1, "G1c": 1, "G3": 3}
FIX_ON_AT_START = ("C", "G1c")


class BoardOps:
    """The board calls the runner needs; tests replace it."""

    def __init__(self, model: str, pkg: str):
        from bench import board
        self.board, self.model, self.pkg = board, model, pkg
        self.url = f"http://localhost:{board.LANE_PORT['npu'] + board.host_port_offset()}"

    def start(self, env: list[str]) -> None:
        info, rc = self.board.guarded_start("npu", self.model, pkg=self.pkg, nd_env=tuple(env))
        if rc:
            raise RuntimeError(f"board start refused or failed: {info.get('guard')}")

    def stop(self) -> None:
        rec, rc = self.board.checked_stop()
        if rc:
            raise RuntimeError(f"llama-server still running after stop: {rec}")

    def log(self) -> str:
        return self.board.lane_log("npu")

    def temp(self):
        try:
            return self.board.chip_temperature().get("cpu_max_c")
        except Exception:
            return None


class BoardSwitch(switch.Switch):
    """ndguard Switch on bench.board: save the running server's log, stop it, start it again with the fix's environment."""

    def __init__(self, ops, arm: str, out: Path):
        self.ops, self.arm, self.out, self.seg = ops, arm, out, 0

    def save_log(self) -> None:
        (self.out / f"{self.arm}.seg{self.seg}.lane.log").write_text(self.ops.log())

    def stop(self) -> None:
        self.save_log()
        self.ops.stop()

    def restart(self, env: dict) -> None:
        self.stop()
        self.seg += 1
        self.ops.start([f"{k}={v}" for k, v in env.items()])


def kind_of(arm: str) -> str:
    return arm.split("_")[0]


def run_arm(arm: str, out: Path, ops, doc: dict, prompt_block, call_fn=chat_call, blocks: int = BLOCKS, date_string: str | None = None) -> dict:
    kind = kind_of(arm)
    if kind not in ("C", "D") and kind not in CANARIES:
        raise ValueError(f"unknown arm {arm!r}")
    out.mkdir(parents=True, exist_ok=True)
    rows_path, ev_path = out / f"{arm}.jsonl", out / f"{arm}.events.jsonl"
    for p in (rows_path, ev_path):
        if p.exists():
            raise RuntimeError(f"{p} exists: an arm is never overwritten")
    canary_reqs = [{"prompt": r["prompt"], "max_tokens": r["max_tokens"], "grammar": r.get("grammar")} for r in doc["requests"][:CANARIES.get(kind, 1)]]
    sw = BoardSwitch(ops, arm, out)
    ops.start(["ND_HMX_NHVX=1"] if kind in FIX_ON_AT_START else [])
    for _ in range(WARMUP):
        call_fn(ops.url, canary_reqs[0], **({"date_string": date_string} if date_string else {}))
    guard = Guard(ops.url, canary_reqs, sw, startup_log=ops.log, call_fn=call_fn, date_string=date_string) if kind in CANARIES else None
    err = None
    for k in range(blocks):
        ev = {"block": k, "switched": False}
        if guard is not None:
            try:
                ev = guard.before_block()
            except (NoFixInBuild, SwitchFailed) as e:       # recorded, never hidden: the arm is invalid for the scorer (V4)
                ev = {"block": k, "switched": False, "guard_error": f"{type(e).__name__}: {e}"}
                err = ev["guard_error"]
        rows = prompt_block(ops.url, arm, k)
        with open(rows_path, "a") as f:
            for r in rows:
                f.write(json.dumps(r | {"block": k}) + "\n")
        with open(ev_path, "a") as f:
            f.write(json.dumps(ev | {"cpu_max_c": ops.temp(), "laptop_time": time.strftime("%F %T")}) + "\n")
        if err:
            break
    sw.save_log()
    ops.stop()
    (out / f"{arm}.done").write_text("done\n" if not err else f"guard error: {err}\n")
    return {"arm": arm, "segments": sw.seg + 1, "error": err}


def probs_block(doc: dict, model: str, build: str):
    from bench import nd_probs

    def block(url: str, arm: str, k: int) -> list[dict]:
        tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"nd_s183_{os.getpid()}_{arm}_{k}.jsonl"
        nd_probs.run(doc, url, "npu", model, build, arm, 1, str(tmp))
        rows = [json.loads(x) for x in open(tmp) if x.strip()]
        tmp.unlink()
        return rows
    return block


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arm"); ap.add_argument("out"); ap.add_argument("pkg"); ap.add_argument("--model", default=MODEL)
    ap.add_argument("--blocks", type=int, default=BLOCKS); ap.add_argument("--build", default="6da564e17")
    a = ap.parse_args(argv)
    doc = json.load(open(REQ))
    ops = BoardOps(a.model, a.pkg)
    try:
        r = run_arm(a.arm, Path(a.out), ops, doc, probs_block(doc, a.model, a.build), blocks=a.blocks, date_string=os.environ.get("ND_DATE_STRING") or None)
    except Exception as e:                      # a board or setup failure: the driver stops (exit 2); a guard error is exit 1 and the run goes on
        print(json.dumps({"arm": a.arm, "fatal": f"{type(e).__name__}: {e}"}))
        return 2
    print(json.dumps(r))
    return 1 if r["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
