"""Amendment ST-1i driver (reports/nd/m9_cause_prereg.md): ST-1 on an Intel Core Ultra 7 (Meteor Lake) + RTX 3050 laptop.

Run from the repo root, on that laptop, with the venv that has openvino-genai installed:

    python results/nd/run_st1_intel.py --ov-model <dir of the OpenVINO int4 Llama 3.2 3B> \
        --gguf <path to Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf> --llama-server <path to llama-server(.exe)>

Arms, in order (one llama-server start per llama.cpp arm; 10-minute gap between arms, temperatures logged):
  OV_NPU_a  OpenVINO, Intel NPU, 300 calls        (the main question)
  CUDA      llama.cpp CUDA, RTX 3050, 300 calls
  OV_GPU    OpenVINO, Arc iGPU, 96 calls
  VK        llama.cpp Vulkan, Arc iGPU, 96 calls
  CPU       llama.cpp CPU, 96 calls
  OV_NPU_b  OpenVINO, Intel NPU, 300 calls        (repeat)
  OV_NPU_L  ST-2i: Intel NPU, 900 calls, no cooling inside the arm
  OV_NPU_A2 ST-2i: Intel NPU, 1,400-token prompts only, 200-token answers, 300 calls
An arm whose analysis file exists is skipped (resume). Deletes nothing. Writes results/nd/st1_intel/.
"""
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "results", "nd", "st1_intel")
PROMPTS = os.path.join(ROOT, "reports", "data", "nd_stress_ids.json")
PROMPTS_SHA = "a3fc2c5309dcc5a5"     # as ST-1 (results/nd/run_st2.sh)
GGUF_SHA = "5aa3ece50ab33d09"           # bench.board CANDIDATES, Llama 3.2 3B pure Q4_0
COMMIT = "99b95488c"                 # pinned llama.cpp (CLAUDE.md)
GAP_S = 600
PORT = 8090
ARMS = [("OV_NPU_a", "ov", "NPU", 25), ("CUDA", "llama", "CUDA0", 25), ("OV_GPU", "ov", "GPU", 8),
        ("VK", "llama", "Vulkan0", 8), ("CPU", "llama", "none", 8), ("OV_NPU_b", "ov", "NPU", 25),
        # ST-2i (same registration, added before any call): the two ST-2 levers that carry over to an NPU without threads
        ("OV_NPU_L", "ov", "NPU", 75), ("OV_NPU_A2", "ov", "NPU", 50)]
EXTRA = {"OV_NPU_A2": ["--lengths", "1400", "--n-new", "200"]}


def say(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S") + " " + msg
    print(line, flush=True)
    with open(os.path.join(OUT, "st1i.log"), "a") as f:
        f.write(line + "\n")


def sha16(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def healthy(timeout=300):
    for _ in range(timeout // 2):
        try:
            if b"ok" in urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2).read():
                return True
        except Exception:
            pass
        time.sleep(2)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ov-model", required=True)
    ap.add_argument("--gguf", required=True)
    ap.add_argument("--gguf-sha", default=None, help="first 16 hex of the GGUF's sha256, from the board runs")
    ap.add_argument("--llama-server", required=True)
    ap.add_argument("--only", default=None, help="comma-separated arm names")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    py = sys.executable
    say(f"ST-1i driver start; {platform.platform()}; python {platform.python_version()}")
    pre = open(os.path.join(ROOT, "reports", "nd", "m9_cause_prereg.md"), encoding="utf-8").read()
    if "## Amendment ST-1i" not in pre:
        say("ST-1i not in the pre-registration; stop"); return 1
    if sha16(PROMPTS) != PROMPTS_SHA:
        say("prompt file differs from the registered sha256; stop"); return 1
    if sha16(a.gguf) != (a.gguf_sha or GGUF_SHA):
        say("GGUF sha256 differs; stop"); return 1
    ver = subprocess.run([a.llama_server, "--version"], capture_output=True, text=True)
    vtxt = ver.stdout + ver.stderr
    open(os.path.join(OUT, "llama_version.txt"), "w").write(vtxt)
    if COMMIT not in vtxt:
        say(f"llama-server is not commit {COMMIT}; stop"); return 1
    devs = subprocess.run([a.llama_server, "--list-devices"], capture_output=True, text=True)
    open(os.path.join(OUT, "llama_devices.txt"), "w").write(devs.stdout + devs.stderr)
    try:
        import openvino_genai, openvino
        say(f"openvino {openvino.__version__}, openvino_genai {openvino_genai.__version__}, "
            f"devices {openvino.Core().available_devices}")
    except Exception as e:
        say(f"openvino not importable ({e}); OV arms will fail")
    with open(os.path.join(OUT, "ov_model_sha.json"), "w") as f:
        json.dump({n: sha16(os.path.join(a.ov_model, n)) for n in sorted(os.listdir(a.ov_model))
                   if os.path.isfile(os.path.join(a.ov_model, n))}, f, indent=1)
    only = set(a.only.split(",")) if a.only else None
    last = time.time() - GAP_S
    for arm, kind, dev, reps in ARMS:
        if only and arm not in only:
            continue
        jl, an = os.path.join(OUT, arm + ".jsonl"), os.path.join(OUT, arm + ".analysis.json")
        if os.path.exists(an) and os.path.getsize(an):
            say(f"arm {arm}: done before, skipped"); continue
        while time.time() - last < GAP_S:
            time.sleep(15)
        srv = None
        if kind == "ov":
            cmd = [py, "-m", "bench.nd_intel", "run-ov", "--model-dir", a.ov_model, "--device", dev]
        else:
            args = [a.llama_server, "-m", a.gguf, "-c", "4096", "-np", "1", "--cache-ram", "0", "-fit", "off",
                    "--port", str(PORT), "-lv", "4"]
            args += ["--device", "none", "-ngl", "0"] if dev == "none" else ["--device", dev, "-ngl", "99"]
            srv = subprocess.Popen(args, stdout=open(os.path.join(OUT, arm + ".lane.log"), "w"),
                                   stderr=subprocess.STDOUT)
            if not healthy():
                srv.terminate(); say(f"arm {arm}: server not healthy; skipped, next arm"); last = time.time(); continue
            cmd = [py, "-m", "bench.nd_intel", "run-llama", "--url", f"http://127.0.0.1:{PORT}"]
        say(f"arm {arm} start ({kind} {dev}, {reps} reps)")
        rc = subprocess.run(cmd + EXTRA.get(arm, []) + ["--session", arm, "--reps", str(reps), "--out", jl], cwd=ROOT,
                            stdout=open(os.path.join(OUT, arm + ".client.txt"), "w"), stderr=subprocess.STDOUT).returncode
        if srv:
            srv.terminate(); srv.wait(30)
        last = time.time()
        r = subprocess.run([py, "-m", "bench.nd_stress", "analyse", jl], cwd=ROOT, capture_output=True, text=True)
        open(an, "w").write(r.stdout)
        try:
            d = list(json.loads(r.stdout).values())[0]; d.pop("varying_ids", None)
        except Exception:
            d = r.stderr[-300:]
        say(f"arm {arm} end rc={rc}: {d}")
    say("ST-1i done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
