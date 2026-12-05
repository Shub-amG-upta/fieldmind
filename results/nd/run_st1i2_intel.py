"""Amendment ST-1i2 driver (reports/nd/m9_cause_prereg.md): the Intel Meteor Lake NPU at the probability level, cool and hot.

Run from the repo root on the Intel laptop, same venv and same OpenVINO model folder as ST-1i:

    python results/nd/run_st1i2_intel.py --ov-model <dir of the OpenVINO int4 Llama 3.2 3B used in ST-1i>

Arms, in order (300 calls each = ST-1's 12 prompts x 25, 16-token greedy answers, as ST-1i OV_NPU_a):
  S_a  cool   (starts after >= 10 min idle and cpu <= 50 C)
  H    hot    (stress-ng loads every CPU core from 120 s before the arm until it ends; watchdog stops the load at cpu >= 95 C)
  S_b  cool   (as S_a)
Each call logs the generated token ids AND the exact bits of OpenVINO's answer score (summed log-probability).
An arm whose analysis file exists is skipped (resume). Deletes nothing. Writes results/nd/st1i2_intel/.
Needs: stress-ng (Fedora: sudo dnf install stress-ng). The model folder must equal ST-1i's (file sha256 checked).
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "results", "nd", "st1i2_intel")
PROMPTS = os.path.join(ROOT, "reports", "data", "nd_stress_ids.json")
PROMPTS_SHA = "a3fc2c5309dcc5a5"
ST1I_MODEL_SHA = os.path.join(ROOT, "results", "nd", "st1_intel", "ov_model_sha.json")
GAP_S = 600
COOL_MAX_C = 50.0        # DESIGN: idle laptop package temperature is ~40-50 C (ST-1i cpu_max_c 41-60 C under the NPU arms)
SAFETY_C = 95.0          # DESIGN: stop the CPU load at or above this package temperature
PREHEAT_S = 120
ARMS = [("S_a", False), ("H", True), ("S_b", False)]
sys.path.insert(0, ROOT)


def say(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S") + " " + msg
    print(line, flush=True)
    with open(os.path.join(OUT, "st1i2.log"), "a") as f:
        f.write(line + "\n")


def sha16(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def cpu_c():
    from bench.nd_intel import laptop_temps
    return laptop_temps().get("cpu_max_c")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ov-model", required=True)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    py = sys.executable
    say(f"ST-1i2 driver start; {platform.platform()}; python {platform.python_version()}")
    pre = open(os.path.join(ROOT, "reports", "nd", "m9_cause_prereg.md"), encoding="utf-8").read()
    if "## Amendment ST-1i2" not in pre:
        say("ST-1i2 not in the pre-registration; stop"); return 1
    if sha16(PROMPTS) != PROMPTS_SHA:
        say("prompt file differs from the registered sha256; stop"); return 1
    want = json.load(open(ST1I_MODEL_SHA))
    got = {n: sha16(os.path.join(a.ov_model, n)) for n in want if os.path.isfile(os.path.join(a.ov_model, n))}
    if got != want:
        say(f"OpenVINO model folder differs from ST-1i's (sha256): {sorted(set(want.items()) ^ set(got.items()))[:4]}; stop"); return 1
    if not shutil.which("stress-ng"):
        say("stress-ng not installed (sudo dnf install stress-ng); stop"); return 1
    try:
        import openvino, openvino_genai
        say(f"openvino {openvino.__version__}, openvino_genai {openvino_genai.__version__}, devices {openvino.Core().available_devices}")
    except Exception as e:
        say(f"openvino not importable ({e}); stop"); return 1
    if cpu_c() is None:
        say("CPU temperature not readable (psutil); stop: the cool / hot arms need it"); return 1
    last = time.time() - GAP_S
    for arm, hot in ARMS:
        jl, an = os.path.join(OUT, arm + ".jsonl"), os.path.join(OUT, arm + ".analysis.json")
        if os.path.exists(an) and os.path.getsize(an):
            say(f"arm {arm}: done before, skipped"); continue
        while True:
            c = cpu_c()
            if time.time() - last >= GAP_S and c is not None and c <= COOL_MAX_C:
                break
            time.sleep(15)
        stress, stop = None, threading.Event()
        if hot:
            stress = subprocess.Popen(["stress-ng", "--cpu", "0", "--timeout", "0"], stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL)

            def watchdog():
                while not stop.is_set():
                    c = cpu_c()
                    if c is not None and c >= SAFETY_C and stress.poll() is None:
                        stress.terminate()
                        say(f"arm {arm}: cpu {c} C >= {SAFETY_C}: CPU load stopped by the watchdog")
                    stop.wait(5)
            threading.Thread(target=watchdog, daemon=True).start()
            time.sleep(PREHEAT_S)
        say(f"arm {arm} start ({'hot: stress-ng on every core' if hot else 'cool'}), cpu {cpu_c()} C")
        rc = subprocess.run([py, "-m", "bench.nd_intel", "run-ov", "--model-dir", a.ov_model, "--device", "NPU",
                             "--session", arm, "--reps", "25", "--out", jl], cwd=ROOT,
                            stdout=open(os.path.join(OUT, arm + ".client.txt"), "w"), stderr=subprocess.STDOUT).returncode
        if stress is not None:
            stop.set()
            if stress.poll() is None:
                stress.terminate()
            stress.wait(30)
        say(f"arm {arm} end rc={rc}, cpu {cpu_c()} C")
        last = time.time()
        from bench import nd_stress, nd_intel
        rows = [json.loads(line) for line in open(jl)]
        d = {"ids_level": list(nd_stress.analyse(list(rows)).values())[0], "score_level": nd_intel.score_level(rows)}
        temps = [json.loads(line) for line in open(jl.replace(".jsonl", ".temps.jsonl"))]
        cs = [t["cpu_max_c"] for t in temps if t.get("cpu_max_c") is not None]
        d["cpu_c_median_max"] = [sorted(cs)[len(cs) // 2], max(cs)] if cs else None
        json.dump(d, open(an, "w"), indent=1)
        d["ids_level"].pop("varying_ids", None)
        say(f"arm {arm}: ids {d['ids_level']}; score {d['score_level']}; cpu median/max {d['cpu_c_median_max']}")
    say("ST-1i2 done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
