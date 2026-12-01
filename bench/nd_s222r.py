"""M9-S222r: the M9-S222 hot test with a cooler warm-up (amendment M9-S222r, reports/nd/m9_cause_prereg.md).

    python -m bench.nd_s222r BH_X <requests.json> --filler <filler.json> --out <dir>/BH_X.jsonl --warm-out <dir>/BH_X.warm.jsonl --reps 50

A counted call starts only at 85.0 <= cpu_max_c <= 98.0. Above 98 the runner waits until <= 95. Below 85: one uncounted warm-up call
at a time (filler prompt, rows in the warm file only) with a CPU load of 4 shell busy loops on the board; a poller stops the load as
soon as a reading reaches 85. bench.nd_genie.run and bench.nd_s222's bookkeeping are unchanged.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import threading
import time

from bench import nd_genie, nd_geniex
from bench.nd_s222 import MAX_BLIND, MAX_WARM, OLD, NotHot, make_warm

LO_C, HI_C, RESUME_C = 85.0, 98.0, 95.0      # registered (M9-S222r)
N_LOOPS = 4                                  # registered
LOOP_S = 60                                  # each loop ends itself (safety net if the runner dies)
TAG = "nd_busy_s222r"


class Load:
    """CPU load on the board: N_LOOPS busy loops, on/off; every loop also ends by itself after LOOP_S."""

    def __init__(self, serial: str, popen=subprocess.Popen, run=subprocess.run, clock=time.time):
        self.serial, self.popen, self.run, self.clock, self.t_on, self.procs = serial, popen, run, clock, None, []

    @property
    def on_now(self) -> bool:
        return self.t_on is not None and self.clock() - self.t_on < LOOP_S

    def on(self) -> None:
        if self.on_now:
            return
        self.procs = [self.popen(["adb", "-s", self.serial, "shell", f"timeout {LOOP_S} sh -c 'while :; do :; done' {TAG}"],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for _ in range(N_LOOPS)]
        self.t_on = self.clock()

    def off(self) -> None:
        if self.t_on is None:
            return
        self.t_on = None
        self.run(["adb", "-s", self.serial, "shell", f"pkill -f '[n]{TAG[1:]}'"], stdin=subprocess.DEVNULL, capture_output=True, timeout=30)


class HotGate:
    """Callable temp() for bench.nd_genie.run: returns only at LO_C <= cpu_max_c <= HI_C, with the load off."""

    def __init__(self, read, warm, load, sleep=time.sleep, poll_s: float = 5.0):
        self.read, self.warm, self.load, self.sleep, self.poll_s, self.cooling = read, warm, load, sleep, poll_s, False

    def __call__(self) -> dict:
        n = blind = 0
        try:
            while True:
                t = self.read()
                c = t.get("cpu_max_c")
                if c is None:
                    blind += 1
                    self.load.off()
                    if blind > MAX_BLIND:
                        raise NotHot("temperature unreadable")
                    self.sleep(self.poll_s)
                    continue
                blind = 0
                if c > HI_C:
                    self.cooling = True
                if self.cooling and c > RESUME_C:
                    self.load.off()
                    self.sleep(self.poll_s)
                    continue
                self.cooling = False
                if c >= LO_C:
                    self.load.off()
                    return t
                if n >= MAX_WARM:
                    raise NotHot(f"still {c} C after {n} warm-up calls")
                n += 1
                self.load.on()
                self.warm(c)
        except BaseException:
            self.load.off()
            raise


def make_single_warm(board, filler: dict, out_path: str, load, read, poll_s: float = 1.0, sleep=time.sleep):
    """One uncounted call at a time; while it runs, a poller turns the load off at >= LO_C (or an unreadable chip)."""
    w = make_warm([board], filler, out_path)

    def warm(c):
        done = threading.Event()

        def watch():
            while not done.is_set():
                t = read().get("cpu_max_c")
                if t is None or t >= LO_C:
                    load.off()
                    return
                done.wait(poll_s)
        th = threading.Thread(target=watch)
        th.start()
        try:
            w(c)
        finally:
            done.set()
            th.join()
    return warm


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arm", choices=["BH_X", "BH_O"]); ap.add_argument("requests"); ap.add_argument("--filler", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--warm-out", required=True); ap.add_argument("--reps", type=int, default=50)
    ap.add_argument("--serial", default=os.environ.get("ANDROID_SERIAL", "1d9c8f40"))
    a = ap.parse_args(argv)
    mk = ((lambda pf: nd_geniex.GenieXBoard(a.serial, pf)) if a.arm == "BH_X"
          else (lambda pf: nd_genie.Board(a.serial, prompt_file=pf, **OLD)))
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(SystemExit(143)))      # the 105 C stop: the load must end too

    def read():
        from bench.board import chip_temperature
        t = chip_temperature()
        return {"cpu_max_c": t.get("cpu_max_c"), "npu_max_c": t.get("npu_max_c")}
    load = Load(a.serial)
    filler = json.load(open(a.filler))["requests"][0]
    warm = make_single_warm(mk("_nd_s222r_warm.txt"), filler, a.warm_out, load, read)
    try:
        print(nd_genie.run(json.load(open(a.requests)), mk("_nd_s222r_prompt.txt"), a.arm, a.reps, a.out,
                           temp=HotGate(read, warm, load), temp_each_call=True, wall=True))
    except NotHot as e:
        print(f"not hot: {e}")
        return 3
    finally:
        load.off()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
