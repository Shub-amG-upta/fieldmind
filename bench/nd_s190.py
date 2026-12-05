"""M9-S190 (a): two processes on one non-Qualcomm accelerator, G's Mac (amendment M9-S190 and its note 1, reports/nd/m9_cause_prereg.md).

Targets: gpu (Metal, -ngl 99) and cpu (-ngl 0, --device none), each its own sub-run in <out>/<target>/.
Arms per target (palindrome): P1_a one process | P2_a two processes at once | P2_b | P1_b one process.
Each process: one llama-server of the pinned host build (99b95488c) with the board's Llama 3.2 3B Q4_0 (sha 5aa3ece5...), its own port,
-c 4096 -np 1 -fit off --cache-ram 0 -lv 4; the 20 agent prompts (reports/data/nd_m9_first20.json) x 5 = 100 calls per process, temperature 0,
top-20 log-probs (bench.nd_probs). In P2 arms both clients start together, same prompt order.

Reading (registered): record = the full token record (bench.nd_s172.record); the two P1 arms must agree per prompt (else invalid); a P2 call is
"changed" if its record differs from that agreed record; per P2 arm, prompts varying = prompts with at least one changed call (first SKIP calls of
each file aside). "varies under two processes" = both P2 arms >= 3; "repeats under two processes" = both P2 arms <= 1; else "partly".
Overlap: in each P2 arm, the share of counted calls whose [sent, received] interval overlaps a call of the other process must be >= 0.80,
else "no reading: no overlap".

    python -m bench.nd_s190 plan                       (prints the arms; no process started)
    python -m bench.nd_s190 run <out> --execute        (G's Mac; refuses without the committed amendment)
    python -m bench.nd_s190 read <out>/<target>
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from bench.nd_s172 import SKIP, record

ROOT = Path(__file__).resolve().parents[1]
ARMS = ("P1_a", "P2_a", "P2_b", "P1_b")
TARGETS = {"gpu": ["-ngl", "99"], "cpu": ["-ngl", "0", "--device", "none"]}
REQ = "reports/data/nd_m9_first20.json"
REPS = 5
VARIES_MIN, REPEAT_MAX, OVERLAP_MIN = 3, 1, 0.80          # registered
MODEL_SHA = "5aa3ece50ab33d09a7181888a75f8755f924c662dc99626e7f45440adfeadcdb"
BIN = Path.home() / "fieldmind-build/llama.cpp/build-host/bin/llama-server"
MODEL = Path.home() / "fieldmind-build/gguf/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf"
PORTS = (8095, 8096)
IDLE_S = 600                                               # rest between arms (machine's own gate, as M9-G2)


# ---------------------------------------------------------------- scoring (pure)
def _counted(rows: list[dict]) -> list[dict]:
    return rows[SKIP:]


def agreed(p1: list[list[dict]]) -> dict | None:
    ref: dict = {}
    for rows in p1:
        for r in _counted(rows):
            k = record(r)
            if k is not None:
                ref.setdefault(r["id"], set()).add(k)
    if any(len(v) > 1 for v in ref.values()):
        return None
    return {i: next(iter(v)) for i, v in ref.items()}


def prompts_changed(rows: list[dict], ref: dict) -> int:
    return len({r["id"] for r in _counted(rows) if record(r) is not None and r["id"] in ref and record(r) != ref[r["id"]]})


def overlap_share(a: list[dict], b: list[dict]) -> float:
    """Share of counted calls in a and b whose [sent_at, received_at] overlaps any call of the other process."""
    def iv(rows):
        return [(r["sent_at"], r["received_at"]) for r in _counted(rows) if "sent_at" in r and "received_at" in r]
    A, B = iv(a), iv(b)
    if not A or not B:
        return 0.0
    hit = lambda x, ys: any(x[0] < y[1] and y[0] < x[1] for y in ys)  # noqa: E731
    return (sum(hit(x, B) for x in A) + sum(hit(y, A) for y in B)) / (len(A) + len(B))


def score(files: dict[str, list[dict]]) -> dict:
    out: dict = {"arms": {}}
    need = {"P1_a": ["P1_a"], "P1_b": ["P1_b"], "P2_a": ["P2_a_1", "P2_a_2"], "P2_b": ["P2_b_1", "P2_b_2"]}
    want = REPS * 20
    complete = all(len(files.get(f, [])) >= want for fs in need.values() for f in fs)
    answered = all(sum(r.get("status") == "ok" for r in files.get(f, [])) >= 0.95 * want for fs in need.values() for f in fs)
    ref = agreed([files.get("P1_a", []), files.get("P1_b", [])]) if complete else None
    out["validity"] = {"complete": complete, "answered": answered, "P1_arms_agree": ref is not None}
    if not all(out["validity"].values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, v in out["validity"].items() if not v) + ")"
        return out
    p2 = {}
    for arm in ("P2_a", "P2_b"):
        a, b = files[f"{arm}_1"], files[f"{arm}_2"]
        p2[arm] = {"prompts_varying": len({r["id"] for rows in (a, b) for r in _counted(rows)
                                            if record(r) is not None and record(r) != ref.get(r["id"])}),
                   "per_process": [prompts_changed(a, ref), prompts_changed(b, ref)],
                   "overlap": round(overlap_share(a, b), 3)}
    out["arms"] = p2
    if min(v["overlap"] for v in p2.values()) < OVERLAP_MIN:
        out["reading"] = "no reading: no overlap"
        return out
    pv = [v["prompts_varying"] for v in p2.values()]
    out["reading"] = ("varies under two processes" if min(pv) >= VARIES_MIN else
                      "repeats under two processes" if max(pv) <= REPEAT_MAX else "partly")
    return out


def read_dir(d: Path) -> dict:
    files = {}
    for p in d.glob("*.jsonl"):
        files[p.stem] = [json.loads(x) for x in open(p) if x.strip()]
    return score(files)


# ---------------------------------------------------------------- Mac safety (as M9-G2: AC power, memory, swap growth, disk, thermal warning)
def _sh(cmd: str) -> str:
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout


def mac_state() -> dict:
    mem = re.search(r"free percentage:\s*(\d+)", _sh("memory_pressure"))
    swap = re.search(r"used = ([\d.]+)M", _sh("sysctl -n vm.swapusage"))
    therm = _sh("pmset -g therm")
    return {"ac": "'AC Power'" in _sh("pmset -g batt"),
            "mem_free_pct": int(mem[1]) if mem else None,
            "swap_mb": float(swap[1]) if swap else None,
            "disk_free_gb": shutil.disk_usage(Path.home()).free / 1e9,
            "thermal_warning": bool(re.search(r"(thermal|performance) warning level", therm, re.I))
                               and not re.search(r"No (thermal|performance) warning level", therm)}


def unsafe(s: dict, swap0: float | None) -> str | None:
    if not s["ac"]:
        return "on battery"
    if s["mem_free_pct"] is not None and s["mem_free_pct"] < 10:
        return f"memory free {s['mem_free_pct']} %"
    if swap0 is not None and s["swap_mb"] is not None and s["swap_mb"] - swap0 > 8192:
        return f"swap grew {s['swap_mb'] - swap0:.0f} MB"
    if s["disk_free_gb"] < 10:
        return f"disk free {s['disk_free_gb']:.0f} GB"
    if s["thermal_warning"]:
        return "macOS thermal / performance warning"
    return None


# ---------------------------------------------------------------- run (G's Mac)
def start_server(target: str, port: int, log: Path) -> subprocess.Popen:
    cmd = [str(BIN), "-m", str(MODEL), "--host", "127.0.0.1", "--port", str(port), "-c", "4096", "-np", "1",
           "-fit", "off", "--cache-ram", "0", "-lv", "4", *TARGETS[target]]
    p = subprocess.Popen(cmd, stdout=open(log, "w"), stderr=subprocess.STDOUT)
    import urllib.request
    for _ in range(180):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2)
            return p
        except Exception:
            time.sleep(1)
    p.kill()
    raise RuntimeError(f"server on {port} did not come up")


def placement_ok(target: str, log: str) -> bool:
    off = re.search(r"offloaded (\d+)/(\d+) layers", log)
    if target == "gpu":
        return bool(off and off[1] == off[2] and "MTL0" in log)
    return bool(off and off[1] == "0")


def run_arm(out: Path, target: str, arm: str, doc: dict, swap0: float | None, say) -> None:
    from bench import nd_probs
    n = 2 if arm.startswith("P2") else 1
    names = [f"{arm}_{i + 1}" for i in range(n)] if n == 2 else [arm]
    if all((out / f"{x}.jsonl").exists() and sum(1 for _ in open(out / f"{x}.jsonl")) >= REPS * 20 for x in names):
        say(f"{target} {arm}: done before, skipped"); return
    for x in names:
        f = out / f"{x}.jsonl"
        if f.exists():
            f.rename(f.with_suffix(f".partial.{time.strftime('%H%M')}.jsonl")); say(f"{target} {arm}: partial {f.name} renamed")
    procs = []
    try:
        for i, x in enumerate(names):
            procs.append(start_server(target, PORTS[i], out / f"{x}.lane.log"))
        for x in names:
            log = (out / f"{x}.lane.log").read_text(errors="replace")
            if "99b95488c" not in log or not placement_ok(target, log):
                raise RuntimeError(f"{target} {arm}: wrong build or placement in {x}.lane.log")
        stop = threading.Event()
        last = {"t": 0.0}

        def caller(url, req):
            if time.monotonic() - last["t"] >= 30:
                last["t"] = time.monotonic()
                why = unsafe(mac_state(), swap0)
                if why:
                    (out.parent / "SAFETY_STOP").write_text(f"{time.strftime('%F %T')} {why}\n"); stop.set()
                if stop.is_set():
                    raise RuntimeError(f"safety stop: {why}")
            t0 = time.time()
            r = nd_probs.call(url, req)
            return r | {"sent_at": t0, "received_at": time.time()}

        errs = []
        def client(i, x):
            try:
                nd_probs.run(doc, f"http://127.0.0.1:{PORTS[i]}", target, MODEL.name, "99b95488c", x, REPS, str(out / f"{x}.jsonl"), caller=caller)
            except Exception as e:  # noqa: BLE001
                errs.append(f"{x}: {e}")
        th = [threading.Thread(target=client, args=(i, x)) for i, x in enumerate(names)]
        for t in th: t.start()
        for t in th: t.join()
        if errs:
            raise RuntimeError("; ".join(errs))
        say(f"{target} {arm}: done ({', '.join(names)})")
    finally:
        for p in procs:
            p.terminate()
            try:
                p.wait(timeout=30)
            except subprocess.TimeoutExpired:
                p.kill()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    r = sub.add_parser("run"); r.add_argument("out"); r.add_argument("--execute", action="store_true")
    r.add_argument("--targets", default="gpu,cpu")
    d = sub.add_parser("read"); d.add_argument("dir")
    a = ap.parse_args(argv)
    if a.cmd == "plan":
        for t in TARGETS:
            for arm in ARMS:
                print(t, arm, "2 processes" if arm.startswith("P2") else "1 process", f"{REPS * 20} calls per process", " ".join(TARGETS[t]))
        return 0
    if a.cmd == "read":
        print(json.dumps(read_dir(Path(a.dir)), indent=1)); return 0
    if not a.execute:
        print("dry run: add --execute on G's Mac"); return 0
    pre = subprocess.check_output(["git", "show", "HEAD:reports/nd/m9_cause_prereg.md"], cwd=ROOT, text=True)
    if not re.search(r"^### M9-S190 note 1", pre, re.M):
        raise SystemExit("M9-S190 note 1 (driver and model) is not committed")
    import hashlib
    if not BIN.exists() or "99b95488c" not in subprocess.run([str(BIN), "--version"], capture_output=True, text=True).stderr + \
            subprocess.run([str(BIN), "--version"], capture_output=True, text=True).stdout:
        raise SystemExit(f"{BIN} is not build 99b95488c")
    if hashlib.sha256(MODEL.read_bytes()).hexdigest() != MODEL_SHA:
        raise SystemExit("model sha256 differs")
    s = mac_state()
    if not s["ac"] or (s["mem_free_pct"] or 0) < 25 or s["disk_free_gb"] < 20:
        raise SystemExit(f"Mac not ready (AC, memory >= 25 %, disk >= 20 GB): {s}")
    swap0 = s["swap_mb"]
    doc = json.load(open(ROOT / REQ))
    root = Path(a.out); root.mkdir(parents=True, exist_ok=True)
    log = root / "run.log"
    def say(m):
        line = f"{time.strftime('%F %T')} {m}"; print(line, flush=True); open(log, "a").write(line + "\n")
    say(f"M9-S190 (a) start: {s}")
    first = True
    for t in a.targets.split(","):
        out = root / t; out.mkdir(exist_ok=True)
        for arm in ARMS:
            if (root / "SAFETY_STOP").exists():
                say("SAFETY_STOP present; stop"); return 2
            if not first:
                say(f"idle {IDLE_S} s"); time.sleep(IDLE_S)
            first = False
            run_arm(out, t, arm, doc, swap0, say)
        res = read_dir(out)
        (out / "reading.json").write_text(json.dumps(res, indent=1))
        say(f"{t}: {res.get('reading')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
