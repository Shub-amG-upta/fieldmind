"""Amendment ST-1i3 driver (reports/nd/m9_cause_prereg.md): the Intel Meteor Lake NPU at maximum stress.

    python results/nd/run_st1i3_intel.py --ov-big <OpenVINO int4 Llama 3.1 8B (or Qwen2.5-7B) dir> --big-name llama3.1-8b \
        --ov-3b <the ST-1i OpenVINO 3B dir>

Arms in order (resumable: an arm with an analysis file is skipped). Calls are ST-1's 12 prompts (token ids):
  S_a  big, cool, 300                          H   big, HOT, 600
  P    big, HOT, two NPU processes at once, 300 each (second list rotated by 6)
  L    big, HOT, 1,500 back to back            A   big, HOT, 2,500-token prompts (else 1,400), 400-token answers, 300
  H3   ST-1i 3B, HOT, 600                      S_b big, cool, 300
HOT = stress-ng on every CPU core + the iGPU running the 3B nonstop (if OpenVINO lists a GPU), from 120 s before the arm
to its end; a watchdog stops both at cpu >= 95 C. Cool arms start after >= 10 min idle and cpu <= 50 C.
Each call logs generated ids + exact answer-score bits (bench.nd_intel). Deletes nothing. Output results/nd/st1i3_intel/.
Expect a long run (an 8B on this NPU is several seconds per call): leave it overnight; rerun the same command to resume.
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
OUT = os.path.join(ROOT, "results", "nd", "st1i3_intel")
PROMPTS = os.path.join(ROOT, "reports", "data", "nd_stress_ids.json")
PROMPTS_SHA = "a3fc2c5309dcc5a5"
ST1I_MODEL_SHA = os.path.join(ROOT, "results", "nd", "st1_intel", "ov_model_sha.json")
GAP_S, COOL_MAX_C, SAFETY_C, PREHEAT_S = 600, 50.0, 95.0, 120
# (arm, model, hot, reps, n_new, lengths, concurrent)
ARMS = [("S_a", "big", False, 25, 16, None, False), ("H", "big", True, 50, 16, None, False),
        ("P", "big", True, 25, 16, None, True), ("L", "big", True, 125, 16, None, False),
        ("A", "big", True, 50, 400, "2500", False), ("H3", "3b", True, 50, 16, None, False),
        ("S_b", "big", False, 25, 16, None, False)]
sys.path.insert(0, ROOT)


def say(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S") + " " + msg
    print(line, flush=True)
    with open(os.path.join(OUT, "st1i3.log"), "a") as f:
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


def run_ov(py, model, session, reps, out, n_new, lengths, prompts=PROMPTS):
    cmd = [py, "-m", "bench.nd_intel", "run-ov", "--model-dir", model, "--device", "NPU", "--session", session,
           "--reps", str(reps), "--out", out, "--n-new", str(n_new), "--prompts", prompts]
    if lengths:
        cmd += ["--lengths", lengths]
    return subprocess.Popen(cmd, cwd=ROOT, stdout=open(out.replace(".jsonl", ".client.txt"), "w"), stderr=subprocess.STDOUT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ov-big", required=True)
    ap.add_argument("--big-name", required=True, choices=["llama3.1-8b", "qwen2.5-7b", "llama3.2-3b"])  # llama3.2-3b: ST-1i3 note 2
    ap.add_argument("--ov-3b", required=True)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    py = sys.executable
    say(f"ST-1i3 driver start; {platform.platform()}; big model {a.big_name}")
    if "## Amendment ST-1i3" not in open(os.path.join(ROOT, "reports", "nd", "m9_cause_prereg.md"), encoding="utf-8").read():
        say("ST-1i3 not in the pre-registration; stop"); return 1
    if sha16(PROMPTS) != PROMPTS_SHA:
        say("prompt file sha differs; stop"); return 1
    want = json.load(open(ST1I_MODEL_SHA))
    if {n: sha16(os.path.join(a.ov_3b, n)) for n in want if os.path.isfile(os.path.join(a.ov_3b, n))} != want:
        say("--ov-3b differs from the ST-1i model folder (sha256); stop"); return 1
    big_sha = {n: sha16(os.path.join(a.ov_big, n)) for n in sorted(os.listdir(a.ov_big)) if os.path.isfile(os.path.join(a.ov_big, n))}
    json.dump({"name": a.big_name, "files": big_sha}, open(os.path.join(OUT, "big_model_sha.json"), "w"), indent=1)
    if a.big_name == "llama3.2-3b" and {n: big_sha.get(n) for n in want} != want:   # ST-1i3 note 2: the ST-1i 3B itself
        say("--big-name llama3.2-3b but --ov-big differs from the ST-1i model folder (sha256); stop"); return 1
    if not shutil.which("stress-ng"):
        say("stress-ng not installed (sudo dnf install stress-ng); stop"); return 1
    try:
        import openvino
        devs = openvino.Core().available_devices
        say(f"openvino {openvino.__version__}; devices {devs}")
    except Exception as e:
        say(f"openvino not importable ({e}); stop"); return 1
    gpu_heater = "GPU" in " ".join(devs)
    if not gpu_heater:
        say("no OpenVINO GPU device: HOT = CPU load only (logged as a deviation)")
    if cpu_c() is None:
        say("CPU temperature not readable; stop"); return 1
    doc = json.load(open(PROMPTS))
    rot = os.path.join(OUT, "prompts_rot6.json")
    json.dump({**doc, "requests": doc["requests"][6:] + doc["requests"][:6]}, open(rot, "w"))
    last = time.time() - GAP_S
    for arm, model, hot, reps, n_new, lengths, conc in ARMS:
        an = os.path.join(OUT, arm + ".analysis.json")
        if os.path.exists(an) and os.path.getsize(an):
            say(f"arm {arm}: done before, skipped"); continue
        while True:
            c = cpu_c()
            if time.time() - last >= GAP_S and c is not None and (hot or c <= COOL_MAX_C):
                break
            time.sleep(15)
        mdir = a.ov_big if model == "big" else a.ov_3b
        loads, stop = [], threading.Event()
        if hot:
            loads.append(subprocess.Popen(["stress-ng", "--cpu", "0", "--timeout", "0"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            if gpu_heater:
                loads.append(subprocess.Popen([py, "-m", "bench.nd_intel", "run-ov", "--model-dir", a.ov_3b, "--device", "GPU",
                                               "--session", "HEATER", "--reps", "100000", "--out", os.path.join(OUT, "_heater_gpu.jsonl")],
                                              cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))

            def watchdog():
                while not stop.is_set():
                    c = cpu_c()
                    if c is not None and c >= SAFETY_C:
                        for p in loads:
                            if p.poll() is None:
                                p.terminate()
                        say(f"arm {arm}: cpu {c} C >= {SAFETY_C}: loads stopped by the watchdog")
                    stop.wait(5)
            threading.Thread(target=watchdog, daemon=True).start()
            time.sleep(PREHEAT_S)
        say(f"arm {arm} start (model {model}, {'HOT' if hot else 'cool'}, reps {reps}, n_new {n_new}, lengths {lengths or 'all'}"
            f"{', two processes' if conc else ''}); cpu {cpu_c()} C")
        outs = [os.path.join(OUT, arm + ".jsonl")]
        procs = [run_ov(py, mdir, arm, reps, outs[0], n_new, lengths)]
        if conc:
            outs.append(os.path.join(OUT, arm + "2.jsonl"))
            procs.append(run_ov(py, mdir, arm + "2", reps, outs[1], n_new, lengths, prompts=rot))
        rcs = [p.wait() for p in procs]
        if arm == "A" and lengths == "2500" and (rcs[0] != 0 or not os.path.exists(outs[0])):
            say("arm A: 2,500-token prompts + 400 tokens did not run; using the 1,400-token prompts (logged)")
            procs = [run_ov(py, mdir, arm, reps, outs[0], n_new, "1400")]
            rcs = [p.wait() for p in procs]
        stop.set()
        for p in loads:
            if p.poll() is None:
                p.terminate()
                p.wait(30)
        last = time.time()
        from bench import nd_stress, nd_intel
        res = {}
        for o in outs:
            if not os.path.exists(o):
                res[os.path.basename(o)] = "no output"; continue
            rows = [json.loads(line) for line in open(o)]
            d = list(nd_stress.analyse(list(rows)).values())[0] if rows else {}
            d.pop("varying_ids", None)
            res[os.path.basename(o)] = {"ids_level": d, "score_level": nd_intel.score_level(rows)}
        temps = []
        for o in outs:
            tf = o.replace(".jsonl", ".temps.jsonl")
            if os.path.exists(tf):
                temps += [t["cpu_max_c"] for t in map(json.loads, open(tf)) if t.get("cpu_max_c") is not None]
        res["cpu_c_median_max"] = [sorted(temps)[len(temps) // 2], max(temps)] if temps else None
        res["rc"] = rcs
        json.dump(res, open(an, "w"), indent=1)
        say(f"arm {arm} end: {json.dumps(res)[:600]}")
    say("ST-1i3 done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
