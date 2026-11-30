"""Amendment ST-1amd (reports/nd/m9_cause_prereg.md): AMD Ryzen AI (XDNA 2) NPU through FastFlowLM, on the AMD laptop.

Run from the repo root on the laptop (Windows or Linux, Python 3.10+, stdlib only):
    python results/nd/run_st1a_amd.py --model llama3.2:3b
Options: --external URL  (you started `flm serve` yourself; the P arm then uses two concurrent clients on that server)
         --serve "flm serve {model} --port {port}"  (how to start a server; {model} {port} filled in)
Arms, order fixed: N_a (one server, 10 x 22 = 220 calls), N_b (fresh server, 220), L (one long session, 30 x 22 = 660),
P (two servers at once, 220 each; second list rotated by 11), H (all CPU cores busy, 220). 10-minute idle gap before every
arm. Resumable (an arm with a .done file is skipped). Deletes nothing. Output: results/nd/st1a_amd/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import platform
import shlex
import statistics
import subprocess
import sys
import threading
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from bench import nd_amd as A  # noqa: E402

OUT = os.environ.get("ST1A_OUT") or os.path.join(ROOT, "results", "nd", "st1a_amd")   # env only for the dry run
PROMPTS = os.path.join(ROOT, "reports", "data", "nd_st1a_requests.json")
PROMPTS_SHA = "8d0212fed663d097"
PORTS = (52625, 52626)       # FastFlowLM's default port, and the next one for the second server
GAP_S = int(os.environ.get("ST1A_GAP_S", 600))   # 10-minute idle gap before every arm (as ST-1i); env only for the dry run
HOT_PAUSE, HOT_RESUME = 95.0, 90.0   # CPU load paused / resumed (Linux only; ST-1i3 note 3)


def say(msg: str) -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    open(os.path.join(OUT, "st1a.log"), "a").write(line + "\n")


def sh(cmd: list[str], timeout=120) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip()
    except (OSError, subprocess.SubprocessError) as e:
        return f"unavailable: {e!r}"


def healthy(url: str, wait_s=600) -> bool:
    t0 = time.time()
    while time.time() - t0 < wait_s:
        try:
            with urllib.request.urlopen(url.rstrip("/") + "/v1/models", timeout=5) as r:
                if r.status == 200:
                    return True
        except OSError:
            pass
        time.sleep(3)
    return False


def start_server(serve: str, model: str, port: int, tag: str):
    cmd = shlex.split(serve.format(model=model, port=port))
    log = open(os.path.join(OUT, f"{tag}.server.log"), "a")
    p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
    url = f"http://127.0.0.1:{port}"
    if not healthy(url):
        p.terminate()
        return None, url
    return p, url


def stop(p) -> None:
    if p is not None:
        p.terminate()
        try:
            p.wait(30)
        except subprocess.TimeoutExpired:
            p.kill()


def heat_watch(stop_all, paused, tag) -> None:
    while not stop_all.is_set():
        c = A.cpu_temp_c()
        open(os.path.join(OUT, f"{tag}.temps.txt"), "a").write(f"{time.strftime('%H:%M:%S')} {c}\n")
        if c is not None:
            if c >= HOT_PAUSE and not paused.is_set():
                paused.set(); say(f"{tag}: cpu {c} C >= {HOT_PAUSE}: load paused")
            elif c <= HOT_RESUME and paused.is_set():
                paused.clear(); say(f"{tag}: cpu {c} C <= {HOT_RESUME}: load resumed")
        time.sleep(2)


def burner(stop_all, paused) -> None:
    """One busy CPU process; idles while the watchdog has paused the load."""
    while not stop_all.is_set():
        if paused.is_set():
            time.sleep(1)
            continue
        x = 0
        for _ in range(2_000_000):
            x = (x * 1103515245 + 12345) & 0x7FFFFFFF


def run_arm(name: str, doc: dict, model: str, reps: int, urls: list[str]) -> list[str]:
    files = []
    docs = [doc]
    if len(urls) == 2:
        r = doc["requests"]
        docs.append({"requests": r[11:] + r[:11]})
    threads = []
    for i, (u, d) in enumerate(zip(urls, docs), 1):
        f = os.path.join(OUT, f"{name}_{i}.jsonl")
        files.append(f)
        t = threading.Thread(target=A.run, args=(d, u, model, f"{name}_{i}", reps, f))
        threads.append(t); t.start(); time.sleep(2)
    for t in threads:
        t.join()
    return files


ARMS = [("N_a", 10, 1, False), ("N_b", 10, 1, False), ("L", 30, 1, False), ("P", 10, 2, False), ("H", 10, 1, True)]


def select_arms(names: str | None) -> list[tuple]:
    """Registered arms in the registered order, restricted to the comma-separated names (None = all). ST-1amd note 1."""
    if names is None:
        return list(ARMS)
    want = names.split(",")
    bad = [n for n in want if n not in [a[0] for a in ARMS]]
    if bad:
        raise SystemExit(f"unknown arm(s): {bad}")
    return [a for a in ARMS if a[0] in want]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="llama3.2:3b")
    ap.add_argument("--serve", default="flm serve {model} --port {port}")
    ap.add_argument("--external", default=None, help="URL of a server you started yourself")
    ap.add_argument("--arms", default=None, help="comma-separated subset, e.g. N_a,N_b,L,P (default: all five)")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    say(f"ST-1amd driver start (gap {GAP_S} s, out {OUT}); {platform.platform()}; python {platform.python_version()}; model {a.model}")
    if "## Amendment ST-1amd " not in open(os.path.join(ROOT, "reports", "nd", "m9_cause_prereg.md")).read():
        say("ST-1amd not in the pre-registration; stop"); return 1
    if hashlib.sha256(open(PROMPTS, "rb").read()).hexdigest()[:16] != PROMPTS_SHA:
        say("prompt file differs from the registered one; stop"); return 1
    doc = json.load(open(PROMPTS))
    for c in (["flm", "version"], ["flm", "validate"], ["flm", "list"]):
        say(f"$ {' '.join(c)}\n{sh(c)}")
    say(f"NPU probe:\n{A.npu_probe()}")
    arms = select_arms(a.arms)
    say(f"arms: {[x[0] for x in arms]}")
    last = time.time() - GAP_S
    for name, reps, nserv, hot in arms:
        if os.path.exists(os.path.join(OUT, f"{name}.done")):
            say(f"{name}: done before, skipped"); continue
        wait = GAP_S - (time.time() - last)
        if wait > 0:
            say(f"{name}: idle gap {int(wait)} s"); time.sleep(wait)
        procs, urls = [], []
        if a.external:
            urls = [a.external] * nserv
            if nserv == 2:
                say("P: --external given, so two concurrent clients on one server (deviation, logged)")
        else:
            for k in range(nserv):
                p, u = start_server(a.serve, a.model, PORTS[k], f"{name}_{k + 1}")
                if p is None:
                    if k == 1:
                        say("P: second server did not start; two concurrent clients on server 1 instead (deviation, logged)")
                        urls.append(urls[0]); break
                    say(f"{name}: server did not become healthy; stop"); [stop(q) for q in procs]; return 1
                procs.append(p); urls.append(u)
        smoke = A.run({"requests": doc["requests"][:1]}, urls[0], a.model, f"{name}_smoke", 1,
                      os.path.join(OUT, f"{name}.smoke.jsonl"))
        sm = A.load(os.path.join(OUT, f"{name}.smoke.jsonl"))[-1]
        if sm.get("status") != "ok":
            say(f"{name}: smoke call failed ({sm.get('error')}); stop"); [stop(q) for q in procs]; return 1
        say(f"{name}: smoke ok ({sm['latency_ms']} ms, log-probabilities {'yes' if sm.get('tokens') else 'NO'}); "
            f"NPU probe now:\n{A.npu_probe()}")
        stop_all, paused, workers = mp.Event(), mp.Event(), []
        if hot:
            for _ in range(os.cpu_count() or 4):
                w = mp.Process(target=burner, args=(stop_all, paused), daemon=True); w.start(); workers.append(w)
            threading.Thread(target=heat_watch, args=(stop_all, paused, name), daemon=True).start()
            pre = int(os.environ.get("ST1A_PREHEAT_S", 120))
            say(f"{name}: CPU load on {len(workers)} processes; preheat {pre} s"); time.sleep(pre)
        say(f"{name} start: {len(urls)} client(s), {reps} reps x {len(doc['requests'])} prompts; cpu {A.cpu_temp_c()} C")
        files = run_arm(name, doc, a.model, reps, urls)
        stop_all.set(); [w.join(10) for w in workers]
        say(f"{name}: NPU probe after:\n{A.npu_probe()}")
        [stop(q) for q in procs]
        last = time.time()
        rd = A.arm_reading([A.load(f) for f in files])
        lat = [r["latency_ms"] for f in files for r in A.load(f) if r.get("status") == "ok"]
        say(f"{name} end: {rd['reading']}; rows {[len(A.load(f)) for f in files]}; median call "
            f"{round(statistics.median(lat) / 1000, 3) if lat else None} s; cpu {A.cpu_temp_c()} C")
        open(os.path.join(OUT, f"{name}.done"), "w").write("done\n")
    args = [f"{n}=" + ",".join(os.path.join(OUT, f"{n}_{i}.jsonl") for i in range(1, s + 1)) for n, _, s, _ in arms]
    res = subprocess.run([sys.executable, "-m", "bench.nd_amd", "read", *args], capture_output=True, text=True, cwd=ROOT)
    open(os.path.join(OUT, "reading.json"), "w").write(res.stdout)
    say("ST-1amd done: " + json.loads(res.stdout)["reading"] if res.stdout else f"ST-1amd scorer failed: {res.stderr[-500:]}")
    return 0


if __name__ == "__main__":
    mp.freeze_support()
    sys.exit(main())
