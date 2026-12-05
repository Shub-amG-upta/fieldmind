"""One-command NPU repeatability check for an Android phone (TASKS 9.3 / item 7, S, 22 Nov). Screening only: its calls are
NOT counted in any registered test; a registered run (e.g. M9-S123) follows with its own driver.

    python -m bench.nd_phone_check probe <serial>      # read-only: chip, Android, space, thermal zones, NPU libraries
    python -m bench.nd_phone_check plan <serial>       # which LiteRT NPU path this chip has (or why none)
    python -m bench.nd_phone_check run <serial> [--calls 60]
        push + sha check -> smoke (1 call, must show NPU use) -> screening: M9-S117's VERY HARD prompts, 300-piece answers,
        one process x N calls, then two processes x N calls -> "repeats" / "varies" per phase. Writes results/nd/phone_<model>/.

Paths: LiteRT-LM Android 0.17.1 JNI and runner2.jar (device/litert_jrunner; ND_BACKEND switch), the vendor dispatch library
from Google Maven 2.3.2 (litert-npu-runtime-<vendor>, sha1-checked), and the litert-community Gemma 3 1B build for the chip
(revision a9bd8564; gated: needs the stored Hugging Face login). Qualcomm boards keep their own drivers (run_m9_s117.sh).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

LD = os.path.expanduser(os.environ.get("ND_LITERT_DIR", "~/nd-litert-npu"))
BD = "/data/local/tmp/llm/nd_phone"
REV = "a9bd85643f05cdb1e5cd5af7ba4e74b0e8210ca0"
PROPS = ["ro.soc.manufacturer", "ro.soc.model", "ro.board.platform", "ro.hardware", "ro.product.manufacturer",
         "ro.product.model", "ro.build.version.release", "ro.build.version.sdk"]
NPU_LIB = re.compile(r"neuron|apusys|apu|edgetpu|darwinn|tpu|QnnHtp|hexagon|cdsp", re.I)
MTK = {"MT6989": "Gemma3-1B-IT_q4_ekv1280_mt6989.litertlm", "MT6991": "Gemma3-1B-IT_q4_ekv1280_mt6991.litertlm",
       "MT6993": "Gemma3-1B-IT_q4_ekv1280_mt6993.litertlm"}
TENSOR = {"G5": "Gemma3-1B-IT_q8_ekv1280_Google_Tensor_G5.litertlm", "G6": "Gemma3-1B-IT_q8_ekv1280_Google_Tensor_G6.litertlm"}
MTK_COMPILER_ONLY = {"MT6897", "MT6895", "MT6983", "MT6985"}      # LiteRT's compiler lists them; no published Gemma build
QCOM = {"SM8550", "SM8650", "SM8750", "SM8850"}


def adb(serial: str, *args: str, timeout: float = 120) -> str:
    r = subprocess.run(["adb", "-s", serial, *args], capture_output=True, text=True, timeout=timeout)
    return r.stdout


def probe(serial: str) -> dict:
    props = {k: adb(serial, "shell", "getprop", k).strip() for k in PROPS}
    df = adb(serial, "shell", "df", "-k", "/data/local/tmp").strip().splitlines()
    free_mb = int(df[-1].split()[3]) // 1024 if len(df) > 1 and df[-1].split()[3].isdigit() else None
    zones = phone_zones(serial)
    libs = adb(serial, "shell", "ls /vendor/lib64 /vendor/lib64/hw /system/lib64 2>/dev/null")
    return {"props": props, "free_mb": free_mb, "zones": zones,
            "npu_libs": sorted({x for x in libs.split() if NPU_LIB.search(x)})[:60],
            "app_process": bool(adb(serial, "shell", "ls /system/bin/app_process64").strip())}


def parse_zones(text: str) -> list[tuple[str, float]]:
    out = []
    for ln in text.splitlines():
        p = ln.split()
        if len(p) == 2 and p[1].lstrip("-").isdigit():
            v = int(p[1])
            out.append((p[0], v / 1000.0 if abs(v) >= 1000 else float(v)))
    return out


def hal_temps(text: str) -> list[tuple[str, float]]:
    """Retail phones often hide /sys/class/thermal from adb (Moto edge 60 pro, Android 17: permission denied). The thermal service
    still lists the HAL's live readings ("Current temperatures from HAL:"; the "Cached temperatures:" block above it holds old
    values and is skipped)."""
    out, live = [], False
    for ln in text.splitlines():
        if ln.strip().startswith("Current temperatures from HAL"):
            live = True
            continue
        if live and not ln.startswith(("\t", " ")):
            break
        m = re.search(r"mValue=([-0-9.]+), mType=\d+, mName=([^,]+),", ln) if live else None
        if m:
            out.append((m.group(2), float(m.group(1))))
    return out


def phone_zones(serial: str) -> list[tuple[str, float]]:
    """Thermal zones if readable, else the thermal service's live HAL readings."""
    z = parse_zones(adb(serial, "shell", "for z in /sys/class/thermal/thermal_zone*; do echo $(cat $z/type) $(cat $z/temp); done"))
    return z or hal_temps(adb(serial, "shell", "dumpsys thermalservice"))


def temps(zones: list[tuple[str, float]]) -> dict:
    """Vendors name zones differently (Qualcomm cpu-*, MediaTek cpu_big*/soc_max, Pixel BIG/MID/LITTLE/TPU): report the hottest
    plausible zone and the hottest CPU-like one."""
    ok = [(n, t) for n, t in zones if -20.0 < t < 150.0]
    cpu = [t for n, t in ok if re.search(r"cpu|big|mid|little|soc|cluster", n, re.I)]
    npu = [t for n, t in ok if re.search(r"npu|tpu|apu|mdla|vpu", n, re.I)]
    return {"max_c": max((t for _, t in ok), default=None), "cpu_max_c": max(cpu, default=None),
            "npu_max_c": max(npu, default=None)}


def plan(props: dict) -> dict:
    soc = (props.get("ro.soc.model") or "").upper().replace(" ", "")
    man = (props.get("ro.soc.manufacturer") or props.get("ro.product.manufacturer") or "").lower()
    for k, f in MTK.items():
        if soc.startswith(k):
            return {"vendor": "mediatek", "chip": k, "backend": "npu", "dispatch": "mediatek", "model": f,
                    "note": "Google's published 4-bit build for this chip"}
    if "google" in man or soc.startswith("TENSOR") or soc.startswith("GS"):
        g = next((k for k in TENSOR if k in soc), None)
        if g:
            return {"vendor": "google", "chip": "Tensor " + g, "backend": "google_tensor", "dispatch": "google-tensor",
                    "model": TENSOR[g], "note": "Google's published build is 8-bit (q8), the Qualcomm / MediaTek ones 4-bit"}
        return {"vendor": "google", "chip": soc, "backend": None, "model": None,
                "note": "no published LiteRT NPU model for this Tensor generation (only G5 and G6)"}
    if any(soc.startswith(k) for k in MTK_COMPILER_ONLY):
        return {"vendor": "mediatek", "chip": soc, "backend": None, "model": None,
                "note": "LiteRT's MediaTek compiler lists this chip but Google publishes no Gemma build: compile our own (task 8.7)"}
    if any(soc.startswith(k) for k in QCOM):
        return {"vendor": "qualcomm", "chip": soc, "backend": "npu", "model": None,
                "note": "Qualcomm: use results/nd/run_m9_s117.sh (QNN 2.50 libraries per Hexagon version)"}
    return {"vendor": man or "unknown", "chip": soc or "unknown", "backend": None, "model": None,
            "note": "no LiteRT NPU path known for this chip"}


def sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def local_files(p: dict) -> dict:
    """Laptop sources for the plan's files (board path -> laptop path); missing ones are reported, not fetched."""
    sub = {"mediatek": "mediatek", "google-tensor": "google_tensor"}.get(p.get("dispatch"), "")
    disp = {"mediatek": "libLiteRtDispatch_MediaTek.so", "google-tensor": "libLiteRtDispatch_GoogleTensor.so"}.get(p.get("dispatch"))
    files = {"runner2.jar": f"{LD}/jrunner/runner2.jar", "jni/liblitertlm_jni.so": f"{LD}/jrunner/lib/liblitertlm_jni.so",
             "model.litertlm": f"{LD}/{sub}/{p['model']}"}
    if disp:
        files[f"npu/{disp}"] = f"{LD}/vendor/{p['dispatch']}/{disp}"
    return files


def npu_used(log: str, backend: str) -> bool:
    want = "backend=google_tensor" if backend == "google_tensor" else "backend=npu("
    return want in log and "Failed to initialize Dispatch API" not in log


def run(serial: str, calls: int) -> int:
    pr = probe(serial)
    p = plan(pr["props"])
    name = re.sub(r"[^a-z0-9]+", "_", (pr["props"].get("ro.product.model") or serial).lower()).strip("_")
    out = os.path.join("results", "nd", f"phone_{name}")
    os.makedirs(out, exist_ok=True)
    say = lambda m: (print(time.strftime("%F %T"), m, flush=True), open(f"{out}/check.log", "a").write(time.strftime("%F %T ") + m + "\n"))  # noqa: E731
    json.dump(pr | {"plan": p}, open(f"{out}/probe.json", "w"), indent=1)
    say(f"{pr['props'].get('ro.product.model')} {p['chip']}: {p['note']}")
    if not p.get("backend") or not p.get("model"):
        say("no runnable LiteRT NPU path: stop (screening not possible)")
        return 1
    files = local_files(p)
    missing = [k for k, v in files.items() if not os.path.exists(v)]
    if missing:
        say(f"missing on the laptop: {missing}; stop")
        return 1
    adb(serial, "shell", f"mkdir -p {BD}/jni {BD}/npu {BD}/out {BD}/cache1 {BD}/cache2 {BD}/prompts")
    for k, v in files.items():
        want = sha(v)
        have = adb(serial, "shell", f"sha256sum {BD}/{k} 2>/dev/null").split()[:1]
        if have != [want]:
            adb(serial, "push", v, f"{BD}/{k}", timeout=1800)
            have = adb(serial, "shell", f"sha256sum {BD}/{k}").split()[:1]
            if have != [want]:
                say(f"{k}: sha256 differs after push; stop")
                return 1
        say(f"{k}: sha256 ok")
    from bench import nd_litert, nd_litert_s117
    doc = json.load(open("reports/data/nd_s117_hard.json"))
    for r in doc["requests"]:
        open(f"{out}/p{r['id']}.txt", "w").write(r["prompt"])
    adb(serial, "push", f"{out}/.", f"{BD}/prompts/")
    reqs = doc["requests"]
    env = f"ND_BACKEND={p['backend']} " if p["backend"] == "google_tensor" else ""
    run_cmd = (f"cd {BD} && {env}LD_LIBRARY_PATH={BD}/npu:{BD}/jni ADSP_LIBRARY_PATH={BD}/npu CLASSPATH={BD}/runner2.jar "
               f"timeout 3600 app_process -Djava.library.path={BD}/jni /system/bin NdLiteRtNpu {BD}/model.litertlm {BD}/npu")

    def calls_file(tag, n, rot=0):
        rr = reqs[rot:] + reqs[:rot]
        lines = [f"{rr[i % len(rr)]['id']}\t{i // len(rr)}\t{BD}/prompts/p{rr[i % len(rr)]['id']}.txt" for i in range(n)]
        open(f"{out}/{tag}.tsv", "w").write("\n".join(lines) + "\n")
        adb(serial, "push", f"{out}/{tag}.tsv", f"{BD}/{tag}.tsv")

    calls_file("smoke", 1)
    log = adb(serial, "shell", f"rm -f {BD}/out/smoke.jsonl; {run_cmd} {BD}/smoke.tsv {BD}/out/smoke.jsonl 300 {BD}/cache1 2>&1", timeout=900)
    open(f"{out}/smoke.log", "w").write(log)
    row = adb(serial, "shell", f"cat {BD}/out/smoke.jsonl")
    if '"status":"ok"' not in row or not npu_used(log, p["backend"]):
        say("smoke failed or no NPU use shown (smoke.log): stop")
        return 1
    say("smoke ok on the NPU")
    verdict = {}
    for phase, nproc in (("one_process", 1), ("two_processes", 2)):
        procs = []
        for i in range(1, nproc + 1):
            calls_file(f"{phase}_{i}", calls, rot=10 * (i - 1))
            procs.append(subprocess.Popen(["adb", "-s", serial, "shell",
                                           f"rm -f {BD}/out/{phase}_{i}.jsonl; {run_cmd} {BD}/{phase}_{i}.tsv {BD}/out/{phase}_{i}.jsonl 300 {BD}/cache{i}"],
                                          stdout=open(f"{out}/{phase}_{i}.runner.log", "w"), stderr=subprocess.STDOUT))
            time.sleep(5)
        for pp in procs:
            pp.wait()
        files_rows = []
        for i in range(1, nproc + 1):
            subprocess.run(["adb", "-s", serial, "pull", f"{BD}/out/{phase}_{i}.jsonl", f"{out}/{phase}_{i}.jsonl"], capture_output=True)
            files_rows.append([json.loads(x) for x in open(f"{out}/{phase}_{i}.jsonl")] if os.path.exists(f"{out}/{phase}_{i}.jsonl") else [])
        sc = [nd_litert.score(rs) for rs in files_rows if rs]
        verdict[phase] = {"reading": nd_litert_s117.tier_reading([nd_litert_s117.file_reading(s) for s in sc]),
                          "odd": [s["odd"] for s in sc], "prompts_text_varying": [s["prompts_text_varying"] for s in sc],
                          "temps": temps(phone_zones(serial))}
        say(f"{phase}: {verdict[phase]}")
    json.dump(verdict, open(f"{out}/verdict.json", "w"), indent=1)
    say("screening done (NOT a registered result): " + ", ".join(f"{k} {v['reading']}" for k, v in verdict.items()))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["probe", "plan", "run", "temps", "files"]); ap.add_argument("serial")
    ap.add_argument("--calls", type=int, default=60)
    a = ap.parse_args(argv)
    if a.what == "run":
        return run(a.serial, a.calls)
    if a.what == "temps":   # M9-S123 driver: hottest zone and hottest CPU-like zone, one line of JSON
        print(json.dumps(temps(phone_zones(a.serial))))
        return 0
    if a.what == "files":   # M9-S123 driver: the plan, then "<board path>\t<laptop path>" per file
        p = plan(probe(a.serial)["props"])
        print(json.dumps(p))
        if p.get("model"):
            for k, v in local_files(p).items():
                print(f"{k}\t{v}")
        return 0
    pr = probe(a.serial)
    print(json.dumps(pr if a.what == "probe" else {"props": pr["props"], "plan": plan(pr["props"])}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
