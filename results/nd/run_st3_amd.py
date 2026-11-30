"""Amendment ST-3amd (reports/nd/m9_cause_prereg.md): ST-3's harsher variations on the AMD XDNA 2 NPU through FastFlowLM.

Reuses run_st1a_amd.py's helpers (server start / health / stop, logging) unchanged; only the arm list differs.
Run from the repo root on the AMD machine (G's Slurm job, ST-1amd2's settings):
    ST3_OUT=results/nd/st3_amd python3 -B results/nd/run_st3_amd.py --model llama3.2:3b \
        --serve "flm serve {model} --port {port} --ctx-len 4096" [--arms A6,C4,P2A,L2]
Arms, order fixed (10-minute idle gap before each; one uncounted smoke call first):
  A6   one server, the 6 DISTINCT 1,400-token TEP prompts with 200-token answers (nd_st3_amd_tep6.json), 50 reps = 300 calls
  C4   one server, FOUR concurrent clients on the 22-prompt set (nd_st1a_requests.json), lists rotated by 0/5/11/16, 5 reps = 110 each
  P2A  two servers at once, the 6 TEP prompts with 200-token answers, 25 reps = 150 calls each (second list rotated by 3)
  L2   one server, one long session on the 22-prompt set, 60 reps = 1,320 calls
Resumable (an arm with a .done file is skipped). Deletes nothing. Scorer: bench.nd_amd read (unchanged).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import statistics
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from bench import nd_amd as A  # noqa: E402

_spec = importlib.util.spec_from_file_location("st1a", os.path.join(ROOT, "results", "nd", "run_st1a_amd.py"))
S1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S1)
S1.OUT = os.environ.get("ST3_OUT") or os.path.join(ROOT, "results", "nd", "st3_amd")
GAP_S = int(os.environ.get("ST3_GAP_S", 600))

FILES = {"tep6": ("reports/data/nd_st3_amd_tep6.json", "0827d4e8bc117562"),
         "a22": ("reports/data/nd_st1a_requests.json", "8d0212fed663d097")}
# name: (prompt set, reps per client, servers, clients per server, rotation step)
ARMS = [("A6", "tep6", 50, 1, 1, 0), ("C4", "a22", 5, 1, 4, 0), ("P2A", "tep6", 25, 2, 1, 3), ("L2", "a22", 60, 1, 1, 0)]
C4_ROT = (0, 5, 11, 16)


def rotated(doc: dict, r: int) -> dict:
    q = doc["requests"]
    return {"requests": q[r:] + q[:r]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="llama3.2:3b")
    ap.add_argument("--serve", default="flm serve {model} --port {port} --ctx-len 4096")
    ap.add_argument("--arms", default=None)
    a = ap.parse_args()
    os.makedirs(S1.OUT, exist_ok=True)
    say = S1.say
    say(f"ST-3amd driver start (gap {GAP_S} s, out {S1.OUT}); model {a.model}; serve '{a.serve}'")
    if "## Amendment ST-3amd " not in open(os.path.join(ROOT, "reports", "nd", "m9_cause_prereg.md")).read():
        say("ST-3amd not in the pre-registration; stop"); return 1
    docs = {}
    for k, (p, sha) in FILES.items():
        b = open(os.path.join(ROOT, p), "rb").read()
        if hashlib.sha256(b).hexdigest()[:16] != sha:
            say(f"{p} differs from the registered file; stop"); return 1
        docs[k] = json.loads(b)
    want = set(a.arms.split(",")) if a.arms else None
    arms = [x for x in ARMS if want is None or x[0] in want]
    for c in (["flm", "version"], ["flm", "validate"]):
        say(f"$ {' '.join(c)}\n{S1.sh(c)}")
    last = time.time() - GAP_S
    for name, setk, reps, nserv, ncli, rot in arms:
        if os.path.exists(os.path.join(S1.OUT, f"{name}.done")):
            say(f"{name}: done before, skipped"); continue
        wait = GAP_S - (time.time() - last)
        if wait > 0:
            say(f"{name}: idle gap {int(wait)} s"); time.sleep(wait)
        procs, urls = [], []
        for k in range(nserv):
            p, u = S1.start_server(a.serve, a.model, S1.PORTS[k], f"{name}_{k + 1}")
            if p is None:
                say(f"{name}: server {k + 1} did not become healthy ({'second NPU process refused' if k else 'stop'})")
                [S1.stop(q) for q in procs]
                if k == 0:
                    return 1
                open(os.path.join(S1.OUT, f"{name}.done"), "w").write("refused\n"); procs = None; break
            procs.append(p); urls.append(u)
        if procs is None:
            last = time.time(); continue
        doc = docs[setk]
        sm = os.path.join(S1.OUT, f"{name}.smoke.jsonl")
        A.run({"requests": doc["requests"][:1]}, urls[0], a.model, f"{name}_smoke", 1, sm)
        r0 = A.load(sm)[-1]
        if r0.get("status") != "ok":
            say(f"{name}: smoke failed ({r0.get('error')}); stop"); [S1.stop(q) for q in procs]; return 1
        say(f"{name}: smoke ok ({r0['latency_ms']} ms); NPU probe:\n{A.npu_probe()}")
        jobs = []
        if ncli > 1:
            jobs = [(urls[0], rotated(doc, C4_ROT[i]), i + 1) for i in range(ncli)]
        else:
            jobs = [(u, rotated(doc, k * rot), k + 1) for k, u in enumerate(urls)]
        files, threads = [], []
        say(f"{name} start: {len(urls)} server(s), {len(jobs)} client(s), {reps} reps x {len(doc['requests'])} prompts")
        for u, d, i in jobs:
            f = os.path.join(S1.OUT, f"{name}_{i}.jsonl"); files.append(f)
            t = threading.Thread(target=A.run, args=(d, u, a.model, f"{name}_{i}", reps, f)); threads.append(t); t.start(); time.sleep(2)
        for t in threads:
            t.join()
        say(f"{name}: NPU probe after:\n{A.npu_probe()}")
        [S1.stop(q) for q in procs]
        last = time.time()
        rd = A.arm_reading([A.load(f) for f in files])
        lat = [r["latency_ms"] for f in files for r in A.load(f) if r.get("status") == "ok"]
        say(f"{name} end: {rd['reading']}; rows {[len(A.load(f)) for f in files]}; median call "
            f"{round(statistics.median(lat) / 1000, 3) if lat else None} s")
        open(os.path.join(S1.OUT, f"{name}.done"), "w").write("done\n")
    spec = []
    for name, setk, reps, nserv, ncli, rot in arms:
        n = max(nserv, ncli)
        spec.append(f"{name}=" + ",".join(os.path.join(S1.OUT, f"{name}_{i}.jsonl") for i in range(1, n + 1)))
    res = subprocess.run([sys.executable, "-m", "bench.nd_amd", "read", *spec], capture_output=True, text=True, cwd=ROOT)
    open(os.path.join(S1.OUT, "reading.json"), "w").write(res.stdout)
    say("ST-3amd done: " + (json.loads(res.stdout)["reading"] if res.stdout else f"scorer failed: {res.stderr[-400:]}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
