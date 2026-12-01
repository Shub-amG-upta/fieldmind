"""M9-S227 runner (SM8650, S): ndguard's canary policy in front of Google LiteRT on the Qualcomm NPU, two processes at once.

Registered design: reports/nd/m9_cause_prereg.md, "Amendment M9-S227". The decision code is ndguard's, unchanged
(`ndguard.core.Policy`, `ndguard.core.canary_verdict`). Only two things are LiteRT-specific, both registered:
  * a call's record is its reply TEXT (LiteRT's C/Java API gives no token log-probabilities; the paper's LiteRT metric is text);
  * the remedy on "switch" is to stop the second NPU process (one process held 0 / 598 in M9-S119 A1), not a server restart.

    python -m bench.nd_s227_run <out_dir> <ARM>      # one arm; the driver results/nd/run_m9_s227.sh calls it per arm

Arms: R (reference: one process, 2 blocks), D (two processes, no guard), G1 / G3 (two processes, guard with 1 / 3 canaries),
F (one process, guard with 3 canaries, policy started as capped: any differing pair is a false alarm).
Each process runs BLOCKS blocks of 20 calls (one LiteRT runner per block, a fresh session per call, as M9-S119).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "ndguard"))
sys.path.insert(0, ROOT)
from ndguard import core  # noqa: E402

SERIAL = "ab8f6592"
BD = "/data/local/tmp/llm/nd_litert_npu"
RUN = (f"cd {BD} && LD_LIBRARY_PATH={BD}/qnn250:{BD}/jni ADSP_LIBRARY_PATH={BD}/qnn250 CLASSPATH={BD}/runner.jar "
       f"timeout 3600 app_process -Djava.library.path={BD}/jni /system/bin NdLiteRtNpu {BD}/model.litertlm {BD}/qnn250")
BLOCKS = 10                      # registered: 10 blocks of 20 calls per process per arm (R: 2 blocks, one process)
CANARY1 = ["8"]                  # registered rule: most changed calls in M9-S119 A2_1 + A2_2 (11 of 60; tie with 11, lower id first)
CANARY3 = ["8", "11", "19"]      # the top three by the same rule (11, 11, 10 of 60)
WATCHDOG_C = 95.0
# M9-S227r only (off unless set): before every block (and canary check) a process waits while cpu_max_c >= PAUSE_HI until <= PAUSE_LO.
PAUSE_HI = float(os.environ.get("ND_S227_PAUSE_HI", "0") or 0)
PAUSE_LO = float(os.environ.get("ND_S227_PAUSE_LO", "0") or 0)
PIECES = 300


def adb(cmd: str, timeout: float | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["adb", "-s", SERIAL, "shell", cmd], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          timeout=timeout)


def temp() -> float | None:
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["ANDROID_SERIAL"] = SERIAL
    p = subprocess.run([os.path.join(ROOT, ".venv/bin/python"), "-m", "bench.board", "temp"], cwd=ROOT, env=env,
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    try:
        return json.loads(p.stdout).get("cpu_max_c")
    except Exception:
        return None


def npu_ok(log: str) -> bool:
    need = ["backend=npu", "NPU accelerator registered.", "libQnnHtp.so", "Loaded qnn shared library", "DispatchDelegate::Initialize"]
    bad = ["failed to initialize dispatch api", "qnn system library version"]
    return all(s in log for s in need) and not any(s in log.lower() for s in bad)


class Arm:
    def __init__(self, out: str, arm: str):
        self.out, self.arm = out, arm
        self.kind = arm.split("_")[0]
        self.stop2 = threading.Event()
        self.watchdog = threading.Event()
        self.done = threading.Event()
        self.lock = threading.Lock()

    def log(self, msg: str) -> None:
        line = f"{time.strftime('%F %T')} {self.arm} {msg}"
        print(line, flush=True)
        with self.lock, open(os.path.join(self.out, "run.log"), "a") as f:
            f.write(line + "\n")

    def run_file(self, board_tsv: str, tag: str, cache: str) -> list[dict]:
        """One runner on the board over a call list; returns its rows (pulled), logs the runner output."""
        of = f"{BD}/out/s227_{tag}.jsonl"
        adb(f"rm -f {of}")                       # only this run's own output file (a resumed arm starts clean)
        p = adb(f"{RUN} {board_tsv} {of} {PIECES} {BD}/{cache}")
        logp = os.path.join(self.out, f"{tag}.runner.log")
        open(logp, "w").write(p.stdout + p.stderr)
        lp = os.path.join(self.out, f"{tag}.jsonl")
        subprocess.run(["adb", "-s", SERIAL, "pull", of, lp], stdin=subprocess.DEVNULL, capture_output=True)
        rows = [json.loads(ln) for ln in open(lp)] if os.path.exists(lp) else []
        ok = npu_ok(p.stdout + p.stderr)
        if not ok:
            self.log(f"{tag}: WARNING runner log does not show NPU use")
        with open(os.path.join(self.out, f"{self.arm}.npu.tsv"), "a") as f:
            f.write(f"{tag}\t{int(ok)}\t{len(rows)}\n")
        return rows

    def append(self, proc: int, rows: list[dict], block: int) -> None:
        with self.lock, open(os.path.join(self.out, f"{self.arm}_{proc}.jsonl"), "a") as f:
            for r in rows:
                r["block"] = block
                f.write(json.dumps(r) + "\n")

    def templog(self) -> None:
        while not self.done.is_set():
            c = temp()
            with open(os.path.join(self.out, f"{self.arm}.temps.txt"), "a") as f:
                f.write(f"{time.strftime('%F %T')} {c}\n")
            if c is not None and c >= WATCHDOG_C:
                self.log(f"WATCHDOG: cpu_max_c {c} >= {WATCHDOG_C}, stopping the runners")
                self.watchdog.set()
                adb("pkill -f NdLiteRtNpu")
            self.done.wait(30)

    def pause(self, who: str) -> None:
        """M9-S227r thermal pause at a block boundary (no-op when PAUSE_HI is 0)."""
        if not PAUSE_HI:
            return
        c = temp()
        if c is None or c < PAUSE_HI:
            return
        self.log(f"{who} PAUSE: cpu_max_c {c} >= {PAUSE_HI}, waiting for <= {PAUSE_LO}")
        t0 = time.time()
        stop = (lambda: self.watchdog.is_set() or self.stop2.is_set()) if who == "process 2" else self.watchdog.is_set
        while not stop():
            c = temp()
            if c is not None and c <= PAUSE_LO:
                break
            time.sleep(15)
        with open(os.path.join(self.out, f"{self.arm}.pauses.tsv"), "a") as f:
            f.write(f"{who}\t{time.strftime('%F %T')}\t{round(time.time() - t0)}\t{c}\n")
        self.log(f"{who} RESUME after {round(time.time() - t0)} s at cpu_max_c {c}")

    def proc2(self) -> None:
        for b in range(BLOCKS):
            self.pause("process 2")
            if self.stop2.is_set() or self.watchdog.is_set():
                self.log(f"process 2 stops before block {b}")
                return
            rows = self.run_file(f"{BD}/s227/blocks/c2_{b:02d}", f"{self.arm}_2_b{b}", "cache2")
            self.append(2, rows, b)

    def canary_pairs(self, ids: list[str], k: int, suffix: str = "") -> list[tuple[dict, dict]]:
        """Each canary prompt twice in one runner (process 1's lane); pairs as ndguard records (reply text only)."""
        tsv = f"{BD}/s227/canary_{len(ids)}.tsv"
        rows = self.run_file(tsv, f"{self.arm}_canary{k}{suffix}", "cache1")
        with open(os.path.join(self.out, f"{self.arm}_canary.jsonl"), "a") as f:
            for r in rows:
                r["check"], r["phase"] = k, (suffix or "before")
                f.write(json.dumps(r) + "\n")
        def rec(r):
            return {"status": r.get("status"), "tokens": [{"text": r.get("reply")}] if r.get("status") == "ok" else []}
        by = {}
        for r in rows:
            by.setdefault(str(r.get("id")), []).append(rec(r))
        out = []
        for i in ids:
            got = by.get(i, [])
            got += [{"status": "missing", "tokens": []}] * (2 - len(got))
            out.append((got[0], got[1]))
        return out

    def run(self) -> None:
        kind = self.kind
        two = kind in ("D", "G1", "G3")
        nblocks = 2 if kind == "R" else BLOCKS
        canaries = CANARY1 if kind == "G1" else (CANARY3 if kind in ("G3", "F") else [])
        policy = core.Policy(capped=(kind == "F"))
        events = []
        tl = threading.Thread(target=self.templog, daemon=True)
        tl.start()
        self.log(f"start ({'two processes' if two else 'one process'}, canaries {canaries}) cpu_max_c={temp()}")
        t2 = None
        if two:
            t2 = threading.Thread(target=self.proc2, daemon=True)
            t2.start()
            time.sleep(5)
        for b in range(nblocks):
            self.pause("process 1")
            if self.watchdog.is_set():
                break
            if canaries:
                pairs = self.canary_pairs(canaries, b + 1)
                a, c = next(((x, y) for x, y in pairs if core.canary_verdict(x, y) == "differ"), pairs[0])
                act = policy.check(a, c)
                ev = {"check": b + 1, "block": b, "canaries": len(pairs), "action": act, "cpu_max_c": temp(),
                      "canaries_differing": sum(core.canary_verdict(x, y) == "differ" for x, y in pairs),
                      "switched": False, "canary_after_equal": None, "t": time.strftime("%F %T")}
                if act == "switch":
                    self.stop2.set()
                    adb(f"pkill -f s227_{self.arm}_2_")
                    if t2 is not None:
                        t2.join()
                    after = self.canary_pairs(canaries, b + 1, "_after")
                    a2, c2 = next(((x, y) for x, y in after if core.canary_verdict(x, y) == "differ"), after[0])
                    ev["switched"] = True
                    ev["canary_after_equal"] = policy.after_switch(a2, c2)
                    ev["canaries_differing_after"] = sum(core.canary_verdict(x, y) == "differ" for x, y in after)
                events.append(ev)
                with open(os.path.join(self.out, f"{self.arm}.events.jsonl"), "a") as f:
                    f.write(json.dumps(ev) + "\n")
                self.log(f"check {b + 1}: {act}{' -> process 2 stopped' if ev['switched'] else ''} "
                         f"({ev['canaries_differing']} of {len(pairs)} canaries differ)")
            rows = self.run_file(f"{BD}/s227/blocks/c1_{b:02d}", f"{self.arm}_1_b{b}", "cache1")
            self.append(1, rows, b)
        if t2 is not None:
            t2.join()
        self.done.set()
        summary = {"arm": self.arm, "events": events, "watchdog": self.watchdog.is_set(), "switches": policy.switches,
                   "false_alarms": policy.false_alarms, "end": time.strftime("%F %T")}
        json.dump(summary, open(os.path.join(self.out, f"{self.arm}.summary.json"), "w"), indent=1)
        self.log(f"end: watchdog={summary['watchdog']} switches={policy.switches} false_alarms={policy.false_alarms} "
                 f"cpu_max_c={temp()}")


def main(argv=None) -> int:
    a = argv or sys.argv[1:]
    out, arm = a[0], a[1]
    os.makedirs(out, exist_ok=True)
    Arm(out, arm).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
