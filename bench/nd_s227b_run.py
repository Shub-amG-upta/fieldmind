"""M9-S227b runner (SM8750, G): ndguard's canary policy in front of Qualcomm's Genie, two overlapping processes.

Registered: reports/nd/m9_cause_prereg.md, "Amendment M9-S227b" and its notes. Decision code = ndguard's, unchanged
(`core.Policy`, `core.canary_verdict`); calls and the temperature gate = M9-S213r's (`bench.nd_genie_pair._call`, `gate`).
A call's record is its reply text. Process 1 = slot A, process 2 = slot B.

    python -m bench.nd_s227b_run <out_dir> <ARM>      # one arm; results/nd/run_m9_s227b.sh calls it per arm

overlapping mode: both calls of a step start at the same moment (process 2's prompt is (i+3) mod 6, M9-S213r's pairing)
sequential mode : one call at a time, the gate before each (the remedy: on "switch" the rest of the arm is sequential)
Arms: R (process 1 only, 2 blocks), D (overlapping, no guard), G1 / G3 (overlapping + guard), F (process 1 only, guard, capped).
A block = one pass of the six prompts per process. While the mode is overlapping, each canary call has a process-2 call beside it
(a "load" row: kept in <ARM>_load.jsonl, not part of process 2's 60 calls).
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "ndguard"))
sys.path.insert(0, ROOT)
from ndguard import core  # noqa: E402
from bench.nd_genie_pair import _call, gate  # noqa: E402

BLOCKS, R_BLOCKS = 10, 2
CANARY1, CANARY3 = (0,), (0, 1, 2)      # prompts 1 and 1-3 of M9-S213r's file, by position (registered)
HOLD_C = 80.0                           # M9-S213r's gate
PROMPTS = "reports/data/nd_genie_distinct_1400_r.json"
USB = dict(serial="1d9c8f40", config="genie_config_nd_cap200_sm8750.json",
           ld_path="/data/local/tmp/qairt/lib/aarch64-android", adsp_path="/data/local/tmp/qairt/lib/hexagon-v79/unsigned")


def canaries_for(kind: str) -> tuple[int, ...]:
    return {"G1": CANARY1, "G3": CANARY3, "F": CANARY3}.get(kind, ())


def rec(row: dict) -> dict:
    """ndguard record of a call: the reply text only; an empty reply is not an answer (as M9-S213r's scorer)."""
    ok = row.get("status") == "ok" and (row.get("reply") or "").strip()
    return {"status": "ok" if ok else "error", "tokens": [{"text": row["reply"]}] if ok else []}


class Arm:
    def __init__(self, out, arm, reqs, boards, temp, usb=lambda: [], call=_call, sleep=time.sleep, clock=time.time):
        self.out, self.arm, self.kind = out, arm, arm.split("_")[0]
        self.reqs, self.boards, self.temp, self.usb = reqs, boards, temp, usb
        self.callfn, self.sleep, self.clock = call, sleep, clock
        self.n, self.hottest = 0, None

    def log(self, msg):
        line = f"{time.strftime('%F %T')} {self.arm} {msg}"
        print(line, flush=True)
        with open(os.path.join(self.out, "run.log"), "a") as f:
            f.write(line + "\n")

    def put(self, name, row):
        with open(os.path.join(self.out, f"{self.arm}_{name}.jsonl"), "a") as f:
            f.write(json.dumps(row) + "\n")

    def _gate(self):
        c, w = gate(self.temp, HOLD_C, self.sleep)
        self.hottest = c if self.hottest is None else max(self.hottest, c)
        return c, w

    def _one(self, slot, i, tag):
        try:
            return self.callfn(self.boards[slot], self.reqs[i], tag, self.clock)
        except Exception as e:                        # a timeout or a lost link is a failed call, never a dead arm
            return {"status": "error", "reply": None, "error": f"{type(e).__name__}: {e}"[:300]}

    def _tag(self, slot):
        return f"s227b_{self.arm}_{self.n}_{slot}_{time.time_ns()}"

    def overlap(self, ia, ib, base):
        """One overlapping step; returns (process-1 row, process-2 row)."""
        self.n += 1
        c, w = self._gate()
        res = {}
        ths = [threading.Thread(target=lambda s=s, i=i: res.__setitem__(s, self._one(s, i, self._tag(s)))) for s, i in (("A", ia), ("B", ib))]
        for t in ths:
            t.start()
        for t in ths:
            t.join()
        return tuple(base | {"id": self.reqs[i]["id"], "mode": "con", "slot": s, "start_cpu_c": c, "hold_wait_s": w} | res[s]
                     for s, i in (("A", ia), ("B", ib)))

    def alone(self, slot, i, base):
        self.n += 1
        c, w = self._gate()
        return base | {"id": self.reqs[i]["id"], "mode": "seq", "slot": slot, "start_cpu_c": c, "hold_wait_s": w} | self._one(slot, i, self._tag(slot))

    def canary_pairs(self, idx, check, overlapping, phase):
        out = []
        for i in idx:
            pair = []
            for k in range(2):
                base = {"check": check, "phase": phase, "send": k}
                if overlapping:
                    a, b = self.overlap(i, (i + len(self.reqs) // 2) % len(self.reqs), base)
                    self.put("load", b)
                else:
                    a = self.alone("A", i, base)
                self.put("canary", a)
                pair.append(rec(a))
            out.append(tuple(pair))
        return out

    def run(self):
        kind, n = self.kind, len(self.reqs)
        two = kind in ("D", "G1", "G3")
        overlapping = two
        idx = canaries_for(kind)
        policy = core.Policy(capped=(kind == "F"))
        events, t0 = [], self.clock()
        self.log(f"start (two={two}, canaries {[self.reqs[i]['id'] for i in idx]})")
        for b in range(R_BLOCKS if kind == "R" else BLOCKS):
            if idx:
                pairs = self.canary_pairs(idx, b + 1, overlapping, "before")
                differ = [p for p in pairs if core.canary_verdict(*p) == "differ"]
                act = policy.check(*(differ or pairs)[0])
                ev = {"check": b + 1, "block": b, "canaries": len(pairs), "canaries_differing": len(differ), "action": act,
                      "switched": False, "canary_after_equal": None, "t": time.strftime("%F %T")}
                if act == "switch":
                    overlapping = False
                    after = self.canary_pairs(idx, b + 1, False, "after")
                    bad = [p for p in after if core.canary_verdict(*p) == "differ"]
                    ev.update(switched=True, canary_after_equal=policy.after_switch(*(bad or after)[0]), canaries_differing_after=len(bad))
                events.append(ev)
                self.put("events", ev)
                self.log(f"check {b + 1}: {act} ({len(differ)} of {len(pairs)} canaries differ)")
            for i in range(n):
                j, base = (i + n // 2) % n, {"block": b}
                if overlapping:
                    a, c = self.overlap(i, j, base)
                    self.put("1", a), self.put("2", c)
                else:
                    self.put("1", self.alone("A", i, base))
                    if two:
                        self.put("2", self.alone("B", j, base))
        usb = [u for u in self.usb() if t0 - 1 <= u <= self.clock()]
        s = {"arm": self.arm, "events": len(events), "switches": policy.switches, "false_alarms": policy.false_alarms,
             "steps": self.n, "hottest_gate_c": self.hottest, "usb_failures": len(usb), "end": time.strftime("%F %T")}
        json.dump(s, open(os.path.join(self.out, f"{self.arm}.{'cut' if usb else 'summary'}.json"), "w"), indent=1)
        self.log(f"end: {s}")
        return s


def main(argv=None) -> int:
    from bench.board import chip_temperature
    from bench.nd_genie import BUNDLE, Board
    from bench.nd_s224r import usb_now
    out, arm = (argv or sys.argv[1:])[:2]
    os.makedirs(out, exist_ok=True)

    def temp():
        try:
            return {"cpu_max_c": chip_temperature().get("cpu_max_c")}
        except Exception:
            return {"cpu_max_c": None}

    usb_now()                                           # no adb log = no USB rule: fail before any call
    boards = {k: Board(USB["serial"], BUNDLE, USB["config"], USB["ld_path"], USB["adsp_path"], f"_nd_genie_prompt_s227b{k}.txt") for k in "AB"}
    s = Arm(out, arm, json.load(open(os.path.join(ROOT, PROMPTS)))["requests"], boards, temp, usb_now).run()
    return 3 if s["usb_failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
