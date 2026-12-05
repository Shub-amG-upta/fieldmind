"""Amendment ST-1r driver (reports/nd/m9_cause_prereg.md): ST-1 / ST-2 L on a retail Galaxy S26 Ultra (SM8850, Hexagon v81)
reached through Samsung Remote Test Lab's Remote Debug Bridge. Llama 3.2 1B Q4_0 (pure, Q8_0 embedding / output), the
pin-hmxcap package (commit 29fde96d6; with ND_HMX_NHVX unset it is the pinned default), ST-1's 12 prompts by token id.

    python results/nd/run_st1r_s26.py --serial localhost:31744 --deadline "2026-11-21 15:00"

Arms in order: D (default threads, 300 calls), C (ND_HMX_NHVX=1, the HMX-only cap, 300 calls), L (default, 600 calls back to back,
ST-2 L shortened to the session). 10 min between arms (no temperature threshold: the session is time-limited; temperatures are
logged). No arm starts if its estimated end is after --deadline. One llama-server start per arm on the phone, laptop port 8095
(the SM8650's 8080 / 8081 are untouched). Deletes nothing on the laptop; on the phone only its own /data/local/tmp/nd files.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from bench import nd_stress  # noqa: E402
from bench.board import chip_temperature, _NPU_KEYS  # noqa: E402

OUT = os.path.join(ROOT, "results", "nd", "st1r_s26")
R = "/data/local/tmp/nd"
MODELS = {"1B": ("Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf", "e98128a58563d115"),
          "3B": ("Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "5aa3ece50ab33d09")}   # ST-1r note 2: --model 3B
PROMPTS = os.path.join(ROOT, "reports", "data", "nd_stress_ids.json")
PROMPTS_SHA = "a3fc2c5309dcc5a5"
PORT = 8095
GAP_S = 600
ARMS = [("D", "", 25, 20), ("C", "ND_HMX_NHVX=1", 25, 20), ("L", "", 50, 40)]   # estimates sized for the 3B (note 2)   # (arm, env, reps, estimated minutes)


def say(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S") + " " + msg
    print(line, flush=True)
    with open(os.path.join(OUT, "st1r.log"), "a") as f:
        f.write(line + "\n")


def adb(serial, *args, timeout=120):
    return subprocess.run(["adb", "-s", serial, *args], capture_output=True, text=True, timeout=timeout)


def temp_for(serial):
    """cpu / npu max over this phone's zones, EXCLUDING '*trip*' zones (they report the shutdown threshold, 105 C)."""
    def t():
        z = chip_temperature(serial, raw=True).get("zones") or []
        cpu = [v for n, v in z if "cpu" in n.lower() and "trip" not in n.lower() and -20 < v < 150]
        npu = [v for n, v in z if any(k in n.lower() for k in _NPU_KEYS) and "trip" not in n.lower() and -20 < v < 150]
        return {"cpu_max_c": max(cpu) if cpu else None, "npu_max_c": max(npu) if npu else None}
    return t


def healthy(timeout=240):
    for _ in range(timeout // 3):
        try:
            if b"ok" in urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=3).read():
                return True
        except Exception:
            pass
        time.sleep(3)
    return False


def main():
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--serial", required=True)
    ap.add_argument("--deadline", required=True, help="session end, laptop clock, 'YYYY-mm-dd HH:MM'")
    ap.add_argument("--soc", default="SM8850", choices=["SM8850", "SM8750"])   # note 2: SM8750 (Galaxy Z Fold7)
    ap.add_argument("--model", default="1B", choices=sorted(MODELS))
    ap.add_argument("--out", default=OUT, help="Use a fresh results directory for a new phone or retry")
    a = ap.parse_args()
    OUT = os.path.abspath(a.out)
    s = a.serial
    os.makedirs(OUT, exist_ok=True)
    deadline = dt.datetime.strptime(a.deadline, "%Y-%m-%d %H:%M")
    say(f"ST-1r driver start; serial {s}; deadline {deadline}; soc {a.soc}; model {a.model}")
    if "## Amendment ST-1r" not in open(os.path.join(ROOT, "reports", "nd", "m9_cause_prereg.md"), encoding="utf-8").read():
        say("ST-1r not in the pre-registration; stop"); return 1
    import hashlib
    if hashlib.sha256(open(PROMPTS, "rb").read()).hexdigest()[:16] != PROMPTS_SHA:
        say("prompt file sha differs; stop"); return 1
    soc = adb(s, "shell", "getprop ro.soc.model").stdout.strip()
    MODEL, MODEL_SHA = MODELS[a.model]
    if soc != a.soc:
        say(f"device is {soc!r}, not {a.soc}; stop"); return 1
    say(f"device model {adb(s, 'shell', 'getprop ro.product.model').stdout.strip()}; chip {soc}; model {a.model}")
    msha = adb(s, "shell", f"sha256sum {R}/{MODEL}").stdout[:16]
    if msha != MODEL_SHA:
        say(f"model sha on the phone {msha!r} != {MODEL_SHA}; stop"); return 1
    ver = adb(s, "shell", f"cd {R} && LD_LIBRARY_PATH={R}/lib ./bin/llama-server --version 2>&1").stdout
    open(os.path.join(OUT, "version.txt"), "w").write(ver)
    m = re.search(r"commit \w+", ver)
    say(f"phone {soc}; model sha ok; {m.group(0) if m else 'version ?'}")
    doc = json.load(open(PROMPTS))
    temp = temp_for(s)
    last = time.time() - GAP_S
    for arm, env, reps, est in ARMS:
        jl, an = os.path.join(OUT, arm + ".jsonl"), os.path.join(OUT, arm + ".analysis.json")
        if os.path.exists(an) and os.path.getsize(an):
            say(f"arm {arm}: done before, skipped"); continue
        while time.time() - last < GAP_S:
            time.sleep(10)
        if dt.datetime.now() + dt.timedelta(minutes=est + 3) > deadline:
            say(f"arm {arm}: would end after the deadline; not run"); break
        adb(s, "shell", "pkill -f llama-server")
        cmd = (f"cd {R} && LD_LIBRARY_PATH={R}/lib ADSP_LIBRARY_PATH={R}/lib {env} nohup ./bin/llama-server -m {R}/{MODEL} "
               f"-c 4096 -np 1 --cache-ram 0 -fit off -lv 4 --device HTP0 -ngl 99 --host 127.0.0.1 --port 8080 "
               f"> {R}/lane_{arm}.log 2>&1 &")
        adb(s, "shell", cmd)
        adb(s, "forward", f"tcp:{PORT}", "tcp:8080")
        if not healthy():
            adb(s, "pull", f"{R}/lane_{arm}.log", os.path.join(OUT, arm + ".lane.log"))
            say(f"arm {arm}: server not healthy (lane log pulled); stop"); return 1
        say(f"arm {arm} start (env '{env}', {reps} reps); temps {temp()}")
        counts = nd_stress.run(doc, f"http://127.0.0.1:{PORT}", arm, reps, jl, "npu", 12, temp=temp)
        adb(s, "pull", f"{R}/lane_{arm}.log", os.path.join(OUT, arm + ".lane.log"))
        adb(s, "shell", "pkill -f llama-server")
        last = time.time()
        lane = open(os.path.join(OUT, arm + ".lane.log"), errors="ignore").read()
        hw = re.search(r"hwinfo: threads \d+", lane)
        off = re.search(r"offloaded (\d+)/(\d+) layers", lane)
        htp = re.search(r"HTP0[^\n]*buffer size\s*=\s*([0-9.]+) MiB", lane)
        cap = "nd hmxcap: HMX matmuls use 1 " in lane
        rows = [json.loads(line) for line in open(jl)]
        d = list(nd_stress.analyse(list(rows)).values())[0]
        json.dump(d | {"hwinfo": hw.group(0) if hw else None, "offloaded": off.groups() if off else None,
                       "htp0_mib": htp.group(1) if htp else None, "hmxcap_line": cap, "counts": counts},
                  open(an, "w"), indent=1)
        d.pop("varying_ids", None)
        say(f"arm {arm} end: {d}; {hw.group(0) if hw else 'hwinfo ?'}; offloaded {off.groups() if off else '?'}; "
            f"HTP0 {htp.group(1) if htp else '?'} MiB; hmxcap line {cap}; temps {temp()}")
    say("ST-1r done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
