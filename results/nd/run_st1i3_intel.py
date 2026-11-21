"""Amendment ST-1i3 driver (reports/nd/m9_cause_prereg.md): the Intel Meteor Lake NPU at maximum stress.

    python results/nd/run_st1i3_intel.py --ov-big <OpenVINO int4 Llama 3.1 8B (or Qwen2.5-7B) dir> --big-name llama3.1-8b \
        --ov-3b <the ST-1i OpenVINO 3B dir>

Arms in order (ST-1i3 note 3; resumable: an arm with an analysis file is skipped). Calls are ST-1's 12 prompts (token ids):
  H   big, HOT, 300                            P   big, HOT, two NPU processes at once, 300 each (second list rotated by 6)
  A   big, HOT, 2,500-token prompts (else 1,400), 400-token answers, 300
HOT = stress-ng on every CPU core + the iGPU running the 3B nonstop (if OpenVINO lists a GPU), from 120 s before the arm
to its end. Note 3 heat hold: the loads are PAUSED (SIGSTOP to their process groups) at cpu >= 95 C and RESUMED (SIGCONT) at
cpu <= 90 C, never killed mid-arm; an arm whose median cpu during its calls is below 75 C is reported "not hot".
Every arm starts after >= 10 min idle.
Each call logs generated ids + exact answer-score bits (bench.nd_intel). Deletes nothing. Output results/nd/st1i3_intel/.
Expect a long run (an 8B on this NPU is several seconds per call): leave it overnight; rerun the same command to resume.
"""
import argparse
import hashlib
import json
import os
import platform
import signal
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
# DESIGN (ST-1i3 note 3): resume the paused loads at <= HOLD_LO_C (5 C below the registered 95 C cut-off; range 85-93, sets
# how hot the arm sits); an arm is 'hot' if its median cpu during the calls is >= HOT_MIN_C (cool arms read 51 C, ST-1i2).
HOLD_LO_C, HOT_MIN_C, WATCH_S = 90.0, 75.0, 2
# (arm, model, hot, reps, n_new, lengths, concurrent)
ARMS = [("H", "big", True, 25, 16, None, False), ("P", "big", True, 25, 16, None, True),
        ("A", "big", True, 50, 400, "2500", False)]          # ST-1i3 note 3: S_a, L, H3, S_b dropped; H 600 -> 300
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


def hold_action(c, paused):
    """ST-1i3 note 3 heat hold: 'pause' at c >= SAFETY_C, 'resume' at c <= HOLD_LO_C, else None (c None: no change)."""
    if c is None:
        return None
    if not paused and c >= SAFETY_C:
        return "pause"
    if paused and c <= HOLD_LO_C:
        return "resume"
    return None


def signal_loads(loads, sig):
    for p in loads:
        if p.poll() is None:
            try:
                os.killpg(p.pid, sig)          # stress-ng's workers are its children: signal the whole group
            except ProcessLookupError:
                pass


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
    pre = open(os.path.join(ROOT, "reports", "nd", "m9_cause_prereg.md"), encoding="utf-8").read()
    if "## Amendment ST-1i3" not in pre or "**ST-1i3 note 3" not in pre:
        say("ST-1i3 (with note 3) not in the pre-registration; stop"); return 1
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
        hold = {"pauses": 0, "paused_s": 0.0}
        if hot:
            loads.append(subprocess.Popen(["stress-ng", "--cpu", "0", "--timeout", "0"], stdout=subprocess.DEVNULL,
                                          stderr=subprocess.DEVNULL, start_new_session=True))
            if gpu_heater:
                loads.append(subprocess.Popen([py, "-m", "bench.nd_intel", "run-ov", "--model-dir", a.ov_3b, "--device", "GPU",
                                               "--session", "HEATER", "--reps", "100000", "--out", os.path.join(OUT, "_heater_gpu.jsonl")],
                                              cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True))

            def watchdog():
                paused, since = False, 0.0
                while not stop.is_set():
                    c = cpu_c()
                    act = hold_action(c, paused)
                    if act == "pause":
                        signal_loads(loads, signal.SIGSTOP)
                        paused, since = True, time.time()
                        hold["pauses"] += 1
                        say(f"arm {arm}: cpu {c} C >= {SAFETY_C}: loads paused")
                    elif act == "resume":
                        signal_loads(loads, signal.SIGCONT)
                        paused = False
                        hold["paused_s"] += time.time() - since
                        say(f"arm {arm}: cpu {c} C <= {HOLD_LO_C}: loads resumed")
                    stop.wait(WATCH_S)
                if paused:
                    hold["paused_s"] += time.time() - since
            wd = threading.Thread(target=watchdog, daemon=True)
            wd.start()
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
        if hot:
            wd.join(30)
        signal_loads(loads, signal.SIGCONT)      # a stopped process acts on SIGTERM only once continued
        signal_loads(loads, signal.SIGTERM)
        for p in loads:
            try:
                p.wait(30)
            except subprocess.TimeoutExpired:
                signal_loads([p], signal.SIGKILL)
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
        res["heat_hold"] = hold | {"paused_s": round(hold["paused_s"], 1)}
        res["hot"] = bool(temps) and sorted(temps)[len(temps) // 2] >= HOT_MIN_C   # note 3: below 75 C median = "not hot"
        res["rc"] = rcs
        json.dump(res, open(an, "w"), indent=1)
        say(f"arm {arm} end: {json.dumps(res)[:600]}")
    say("ST-1i3 done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
