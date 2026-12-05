"""M9-S224r: one process of an arm in blocks of 5, with pauses at 105 C and redone blocks (amendment M9-S224r, note 1).

A block starts only at <= GATE_C and never while a pause is on. A block is CUT when a pause began, or an adb USB read failure
was logged, between its start and its end; a cut block's rows go to <out>/dropped/ (never scored) and the block is run again.
A block with fewer than 5 rows but no pause and no USB failure is NOT redone: that is a runner failure and stays as data.
A finished block leaves <out>/<arm>_<i>_b<n>.ok, so a restarted driver continues at the next whole block.
    python -m bench.nd_s224r usb                      # USB read failure times (epoch s) from the adb log
    python -m bench.nd_s224r watch <arm> <out>        # watchdog: pause at STOP_C, clear at GATE_C (run one per arm)
    python -m bench.nd_s224r proc <arm> <i> <out> <board dir> <run command>
    python -m bench.nd_s224r join <arm> <i> <out>
"""
from __future__ import annotations

import datetime
import os
import re
import subprocess
import sys
import time
from pathlib import Path

GATE_C, STOP_C = 45.0, 105.0   # registered (S224r note 1; S224's limit for this board)
BLOCK = 5
MAX_TRIES = 20                 # DESIGN: a block cut this often stops the process (reported, not scored)
USB_RE = re.compile(r"^(\d\d)-(\d\d) (\d\d):(\d\d):(\d\d)\.\d+ .*usb_read failed")


def usb_failures(text: str, year: int) -> list[float]:
    """Epoch seconds (local clock, floored) of every 'usb_read failed' line."""
    out = []
    for line in text.splitlines():
        m = USB_RE.match(line)
        if m:
            mo, d, h, mi, s = map(int, m.groups())
            out.append(datetime.datetime(year, mo, d, h, mi, s).timestamp())
    return out


def cut(t0: float, t1: float, pauses: list[float], usb: list[float]) -> str | None:
    """Why a block that ran t0..t1 must be redone, or None. Log times are floored to 1 s, so the window opens 1 s early."""
    if any(t0 - 1 <= p <= t1 for p in pauses):
        return "pause"
    return "usb" if any(t0 - 1 <= u <= t1 for u in usb) else None


def run_block(n, out, name, io, log):
    """Run block n until it is not cut. io: gate() blocks until allowed; launch(n, attempt) -> (path or None); now(); pauses(); usb()."""
    done = out / f"{name}_b{n}.ok"
    if done.exists():
        return True
    for attempt in range(1, MAX_TRIES + 1):
        io.gate()
        t0 = io.now()
        got = io.launch(n, attempt)
        t1 = io.now()
        why = cut(t0, t1, io.pauses(), io.usb())
        rows = len(got.read_text().splitlines()) if got and got.exists() else 0
        if why is None:
            if got and got.exists():
                got.rename(out / f"{name}_b{n}.jsonl")
            if rows != BLOCK:
                log(f"{name} block {n}: {rows} of {BLOCK} rows, no pause and no USB failure: kept as it is, not redone")
            done.write_text(f"{t0} {t1} {attempt} {rows}\n")
            return True
        (out / "dropped").mkdir(exist_ok=True)
        if got and got.exists():
            got.rename(out / "dropped" / f"{name}_b{n}_try{attempt}.jsonl")
        log(f"{name} block {n} try {attempt}: cut by {why} ({rows} rows set aside), redone")
    log(f"{name} block {n}: cut {MAX_TRIES} times; stop")
    return False


def join(out: Path, name: str, blocks: int) -> int:
    """Accepted blocks in order -> <name>.jsonl. Refuses while any block is missing its .ok mark."""
    missing = [n for n in range(1, blocks + 1) if not (out / f"{name}_b{n}.ok").exists()]
    if missing:
        raise SystemExit(f"{name}: {len(missing)} blocks not finished, first {missing[0]}")
    text = "".join((out / f"{name}_b{n}.jsonl").read_text() for n in range(1, blocks + 1) if (out / f"{name}_b{n}.jsonl").exists())
    (out / f"{name}.jsonl").write_text(text)
    return len(text.splitlines())


# ---- the board ----
def adb(args, timeout=20, **kw):
    try:
        return subprocess.run(["adb", *args], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout, **kw)
    except subprocess.TimeoutExpired:
        return None


def temp() -> float | None:
    try:
        import json
        r = subprocess.run([sys.executable, "-m", "bench.board", "temp"], capture_output=True, text=True, timeout=60,
                           env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"})
        return json.loads(r.stdout).get("cpu_max_c")
    except Exception:
        return None


def adb_log() -> Path:
    return Path(os.environ.get("ADB_LOG") or Path(os.environ.get("TMPDIR", "/tmp")) / f"adb.{os.getuid()}.log")


def usb_now() -> list[float]:
    return usb_failures(adb_log().read_text(errors="replace"), datetime.date.today().year)


def pause_times(out: Path, arm: str) -> list[float]:
    p = out / f"{arm}.pauses.txt"
    return [float(x.split()[0]) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


class Board:
    def __init__(self, arm, i, out, bdir, cmd, log):
        self.arm, self.i, self.out, self.bdir, self.cmd, self.log = arm, i, out, bdir, cmd, log

    now = staticmethod(time.time)

    def pauses(self):
        return pause_times(self.out, self.arm)

    usb = staticmethod(usb_now)

    def gate(self):
        while True:
            paused = (self.out / f"{self.arm}.paused").exists()
            c = None if paused else temp()
            if c is not None and c <= GATE_C and not (self.out / f"{self.arm}.paused").exists():
                return
            time.sleep(15)

    def launch(self, n, attempt):
        name = f"{self.arm}_{self.i}_b{n}"
        remote = f"{self.bdir}/out/s224r_{name}_t{attempt}_{int(time.time())}.jsonl"
        block = sorted((self.out / f"stage_{self.arm}" / "blocks").glob(f"c{self.i}_*"))[n - 1].name
        cmd = f"{self.cmd} {self.bdir}/s224r_{self.arm}/blocks/{block} {remote} 300 {self.bdir}/cache{self.i}"
        with open(self.out / f"{name}_t{attempt}.runner.log", "w") as f:
            try:
                subprocess.run(["adb", "shell", cmd], stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, timeout=3700)
            except subprocess.TimeoutExpired:
                self.log(f"{name}: no answer for 3700 s")
        # wait for the board, then make sure THIS runner is gone (it may outlive a lost adb link), then pull its rows
        local = self.out / f"{name}_t{attempt}.part"
        for _ in range(720):
            r = adb(["get-state"])
            if r and r.stdout.strip() == "device":
                adb(["shell", f"pkill -f '{remote}'"])
                p = adb(["pull", remote, str(local)], timeout=120)
                if p and p.returncode == 0:
                    return local
                if p and "does not exist" in (p.stderr + p.stdout):
                    return None
            time.sleep(10)
        return None


def watch(arm: str, out: Path, log) -> None:
    """Sample every 30 s; at >= STOP_C set the pause (and kill the runners); clear it at <= GATE_C."""
    flag, pauses, temps = out / f"{arm}.paused", out / f"{arm}.pauses.txt", out / f"{arm}.temps.txt"
    while True:
        c = temp()
        with open(temps, "a") as f:
            f.write(f"{datetime.datetime.now():%F %T} {c}\n")
        if c is not None and c >= STOP_C:
            if not flag.exists():
                flag.write_text("1")
                with open(pauses, "a") as f:
                    f.write(f"{time.time()} {c}\n")
            adb(["shell", "pkill -f NdLiteRtNpu"])
            log(f"PAUSE: cpu_max_c {c} >= {STOP_C}: runners killed, waiting for <= {GATE_C}")
        elif c is not None and c <= GATE_C and flag.exists():
            flag.unlink()
            log(f"pause over at {c}")
        time.sleep(30)


def main(argv) -> int:
    def log(m):
        line = f"{datetime.datetime.now():%F %T} {m}"
        print(line, flush=True)
    mode = argv[0]
    if mode == "usb":
        u = usb_now()
        print(len(u), u[-1] if u else None)
        return 0
    if mode == "watch":
        watch(argv[1], Path(argv[2]), log)
        return 0
    if mode == "proc":
        arm, i, out, bdir, cmd = argv[1], argv[2], Path(argv[3]), argv[4], argv[5]
        usb_now()   # no adb log = no USB rule: fail here, before any call
        io = Board(arm, i, out, bdir, cmd, log)
        n_blocks = len(list((out / f"stage_{arm}" / "blocks").glob(f"c{i}_*")))
        for n in range(1, n_blocks + 1):
            if not run_block(n, out, f"{arm}_{i}", io, log):
                return 1
        return 0
    if mode == "join":
        out = Path(argv[3])
        print(join(out, f"{argv[1]}_{argv[2]}", len(list((out / f"stage_{argv[1]}" / "blocks").glob(f"c{argv[2]}_*")))))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
