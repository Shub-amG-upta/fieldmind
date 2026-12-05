"""M9-S222: GenieX and old Genie with a HOT gate (amendment M9-S222, reports/nd/m9_cause_prereg.md).

    python -m bench.nd_s222 BH_X <requests.json> --filler <filler.json> --out <dir>/BH_X.jsonl --warm-out <dir>/BH_X.warm.jsonl --reps 50
    python -m bench.nd_s222 BH_O ...            (old Genie; same gate)

A counted call starts only at cpu_max_c in [85, 103] C. Below 85 the runner makes uncounted warm-up calls (two at once, same runtime and
model, the filler prompt, rows in the warm file only) and reads again; above 103 it waits. More than MAX_WARM warm-up rounds for one
counted call -> NotHot, the arm stops. Counted rows come from bench.nd_genie.run unchanged (start_cpu_c on every row).
"""
from __future__ import annotations

import argparse
import json
import os
import threading
import time

from bench import nd_genie, nd_geniex

LO_C, HI_C = 85.0, 103.0      # registered: start >= 85 C, not started above 103 C
MAX_WARM = 40                 # DESIGN (range 20-60): warm-up rounds for one counted call before the arm is "not hot"
MAX_BLIND = 60                # unreadable temperature polls in a row before giving up
OLD = dict(bundle="/data/local/tmp/genie_bundle", config="genie_config_nd_cap200_sm8750.json",
           ld_path="/data/local/tmp/qairt/lib/aarch64-android", adsp_path="/data/local/tmp/qairt/lib/hexagon-v79/unsigned")


class NotHot(BaseException):     # BaseException: bench.nd_genie.run logs (and drops) Exception at its temperature reading
    pass


class HotGate:
    """Callable temp() for bench.nd_genie.run: returns only when LO_C <= cpu_max_c <= HI_C."""

    def __init__(self, read, warm, sleep=time.sleep, poll_s: float = 5.0):
        self.read, self.warm, self.sleep, self.poll_s = read, warm, sleep, poll_s

    def __call__(self) -> dict:
        n = blind = 0
        while True:
            t = self.read()
            c = t.get("cpu_max_c")
            if c is None:
                blind += 1
                if blind > MAX_BLIND:
                    raise NotHot("temperature unreadable")
                self.sleep(self.poll_s)
                continue
            blind = 0
            if c > HI_C:
                self.sleep(self.poll_s)
            elif c >= LO_C:
                return t
            else:
                if n >= MAX_WARM:
                    raise NotHot(f"still {c} C after {n} warm-up rounds")
                n += 1
                self.warm(c)


def make_warm(boards, filler: dict, out_path: str, clock=time.time):
    """Two uncounted calls at once on the filler prompt; one row per call in the warm file (never scored)."""
    text = nd_genie.prompt_text(filler)
    for b in boards:
        if not b.push_prompt(text):
            raise RuntimeError("filler push: sha256 mismatch")

    def warm(c):
        res = {}

        def one(k, b):
            t0 = time.perf_counter()
            rc, out, err = b.generate(f"warm{k}_{time.time_ns()}")
            res[k] = {"rc": rc, "ok": rc == 0 and nd_genie.parse_reply(out) is not None, "latency_ms": (time.perf_counter() - t0) * 1000}
        ts = [threading.Thread(target=one, args=(k, b)) for k, b in enumerate(boards)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        with open(out_path, "a") as f:
            for k in sorted(res):
                f.write(json.dumps({"t": clock(), "start_cpu_c": c, "slot": k} | res[k]) + "\n")
    return warm


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arm", choices=["BH_X", "BH_O"]); ap.add_argument("requests"); ap.add_argument("--filler", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--warm-out", required=True); ap.add_argument("--reps", type=int, default=50)
    ap.add_argument("--serial", default=os.environ.get("ANDROID_SERIAL", "1d9c8f40"))
    a = ap.parse_args(argv)
    if a.arm == "BH_X":
        mk = lambda pf: nd_geniex.GenieXBoard(a.serial, pf)                        # noqa: E731
    else:
        mk = lambda pf: nd_genie.Board(a.serial, prompt_file=pf, **OLD)            # noqa: E731
    board = mk("_nd_s222_prompt.txt")
    filler = json.load(open(a.filler))["requests"][0]
    warm = make_warm([mk("_nd_s222_warm_a.txt"), mk("_nd_s222_warm_b.txt")], filler, a.warm_out)

    def read():
        from bench.board import chip_temperature
        t = chip_temperature()
        return {"cpu_max_c": t.get("cpu_max_c"), "npu_max_c": t.get("npu_max_c")}
    try:
        print(nd_genie.run(json.load(open(a.requests)), board, a.arm, a.reps, a.out, temp=HotGate(read, warm), temp_each_call=True, wall=True))
    except NotHot as e:
        print(f"not hot: {e}")
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
