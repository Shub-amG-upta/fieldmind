"""M9-S227c runner (SM8750): M9-S227b's Genie harness again (fixed reference rule), plus M9-S232's W arms (P8's trigger alone).

Registered: reports/nd/m9_cause_prereg.md, "Amendment M9-S227c". Calls, gate, pairing, canary code and the remedy (sequential calls)
are M9-S227b's (`bench.nd_s227b_run.Arm`, unchanged). New here:
  W  two overlapping processes, NO canary; before every block P8's trigger is read (`ndguard.runtimes.WatchedSharing` over
     `npu_clients`, polled every 2 s by a background thread); when it fires the remedy `SerializeCalls` is applied, i.e. the rest of
     the arm runs one call at a time (the runner's sequential mode, as the G arms after a switch).
  F  as M9-S227b, plus the same watcher, logged only (never acts): every check where it fires is a trigger false alarm.
  probe  before any arm: the watcher must count 0 NPU processes with the board idle and >= 1 during one Genie call (not counted).

    python -m bench.nd_s227c_run <out_dir> <ARM>     # ARM in R_a D_a G1_a W_a F W_b G1_b D_b R_b
    python -m bench.nd_s227c_run <out_dir> probe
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
from ndguard import core, runtimes  # noqa: E402
from bench import nd_s227b_run as b  # noqa: E402

POLL_S = 2.0     # DESIGN (P8's WatchedSharing default): how often the watcher looks; affects how short an overlap it can miss


class Arm(b.Arm):
    def __init__(self, *a, watcher=None, **k):
        super().__init__(*a, **k)
        self.watcher = watcher

    def run(self):
        kind, n = self.kind, len(self.reqs)
        two = kind in ("D", "G1", "W")
        overlapping = two
        idx = b.canaries_for(kind)
        policy = core.Policy(capped=(kind == "F"))
        serialize = runtimes.SerializeCalls()
        watch = kind in ("W", "F")
        if watch:
            self.watcher.start()
        events, t0, trig_switch, trig_false = [], self.clock(), 0, 0
        self.log(f"start (two={two}, canaries {[self.reqs[i]['id'] for i in idx]}, watcher={watch})")
        try:
            for blk in range(b.R_BLOCKS if kind == "R" else b.BLOCKS):
                ev = None
                if watch:
                    why = self.watcher.fired()
                    ev = {"check": blk + 1, "block": blk, "trigger": why, "switched": False, "t": time.strftime("%F %T")}
                    if kind == "W" and why and overlapping:
                        overlapping = False
                        ev.update(switched=True, remedy=serialize.name, **serialize.apply())
                        trig_switch += 1
                    elif kind == "F" and why:
                        trig_false += 1
                if idx:
                    pairs = self.canary_pairs(idx, blk + 1, overlapping, "before")
                    differ = [p for p in pairs if core.canary_verdict(*p) == "differ"]
                    act = policy.check(*(differ or pairs)[0])
                    cev = {"check": blk + 1, "block": blk, "canaries": len(pairs), "canaries_differing": len(differ), "action": act,
                           "switched": False, "canary_after_equal": None, "t": time.strftime("%F %T")}
                    if act == "switch":
                        overlapping = False
                        after = self.canary_pairs(idx, blk + 1, False, "after")
                        bad = [p for p in after if core.canary_verdict(*p) == "differ"]
                        cev.update(switched=True, canary_after_equal=policy.after_switch(*(bad or after)[0]), canaries_differing_after=len(bad))
                    ev = (ev or {}) | cev | ({"trigger": ev["trigger"]} if ev else {})
                if ev is not None:
                    events.append(ev)
                    self.put("events", ev)
                    self.log(f"check {blk + 1}: " + (f"trigger {ev.get('trigger')!r} " if watch else "") +
                             (f"canary {ev.get('action')} " if idx else "") + ("SWITCH" if ev["switched"] else ""))
                for i in range(n):
                    j, base = (i + n // 2) % n, {"block": blk}
                    if overlapping:
                        a, c = self.overlap(i, j, base)
                        self.put("1", a), self.put("2", c)
                    else:
                        self.put("1", self.alone("A", i, base))
                        if two:
                            self.put("2", self.alone("B", j, base))
        finally:
            if watch:
                self.watcher.stop()
        usb = [u for u in self.usb() if t0 - 1 <= u <= self.clock()]
        s = {"arm": self.arm, "events": len(events), "switches": policy.switches + trig_switch, "false_alarms": policy.false_alarms,
             "trigger_switches": trig_switch, "trigger_false_alarms": trig_false,
             "steps": self.n, "hottest_gate_c": self.hottest, "usb_failures": len(usb), "end": time.strftime("%F %T")}
        json.dump(s, open(os.path.join(self.out, f"{self.arm}.{'cut' if usb else 'summary'}.json"), "w"), indent=1)
        self.log(f"end: {s}")
        return s


def probe(out, board, req, clients_fn, sleep=time.sleep, poll_s=1.0) -> dict:
    """Watcher check before any arm: idle count, then the peak count during one Genie call (the call is not counted)."""
    idle = len(clients_fn())
    res, peak = {}, 0
    t = threading.Thread(target=lambda: res.__setitem__("r", board(req)))
    t.start()
    while t.is_alive():
        peak = max(peak, len(clients_fn()))
        sleep(poll_s)
    t.join()
    after = len(clients_fn())
    p = {"idle": idle, "during_peak": peak, "after": after, "call_status": (res.get("r") or {}).get("status"),
         "ok": idle == 0 and after == 0 and peak >= 1, "t": time.strftime("%F %T")}
    json.dump(p, open(os.path.join(out, "probe.json"), "w"), indent=1)
    return p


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

    usb_now()
    U = b.USB
    boards = {k: Board(U["serial"], BUNDLE, U["config"], U["ld_path"], U["adsp_path"], f"_nd_genie_prompt_s227c{k}.txt") for k in "AB"}
    reqs = json.load(open(os.path.join(ROOT, b.PROMPTS)))["requests"]
    clients = lambda: runtimes.npu_clients(U["serial"])   # noqa: E731
    if arm == "probe":
        p = probe(out, lambda r: b._call(boards["A"], r, f"s227c_probe_{time.time_ns()}", time.time), reqs[0], clients)
        print(json.dumps(p))
        return 0 if p["ok"] else 4
    w = runtimes.WatchedSharing(clients, max_clients=1, poll_s=POLL_S)
    s = Arm(out, arm, reqs, boards, temp, usb_now, watcher=w).run()
    return 3 if s["usb_failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
