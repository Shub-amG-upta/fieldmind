"""M9-S233 (laptop CPU, no NPU): is the two-slot case batch-shape dependence rather than the NPU race?

M9-S204's admission design on a CPU-only llama-server on this laptop: two slots, 2,048 tokens per slot, two clients
(client B rotated by ten), paired arrivals, five passes over M9-S204's 20 prompts per client, arms O_a Q_a Q_b O_b
(O: both requests of a wave dispatched at once; Q: admitted one at a time, alternating who goes first). Pairing, overlap and
scoring are M9-S204's own (`bench.nd_queue_followups.paired_callers`, `overlap`, `admission_metrics`, `admission_arm_metrics`).
Fresh server per arm, temperature 0, cache_prompt false, date pinned, `--cache-ram 0`.
Reading (text odd calls, first two calls per client set aside, as M9-S204):
  "two slots vary on the CPU"   both O arms have >= 1 odd call and both Q arms 0
  "two slots hold on the CPU"   both O arms 0 and both Q arms 0
  "mixed"                       otherwise
  "no reading: invalid"         an arm without 100 answered rows per client, O overlap < 0.8, Q overlap > 0, or arrivals not paired

    python -m bench.nd_s233 run <out_dir> [ARM ...]     python -m bench.nd_s233 read <out_dir>
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench import nd_probs
from bench.nd_queue_followups import (admission_arm_metrics, admission_metrics, overlap, paired_callers, read_rows,
                                      read_stream)

ARMS = ("O_a", "Q_a", "Q_b", "O_b")
SERVER = "/opt/homebrew/bin/llama-server"
MODEL = Path.home() / "fieldmind-build/gguf/s233/Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf"
MODEL_SHA = "e98128a58563d115801200e1a4d2099fb72beb5c7151357d4b9b96cddb92bbe5"   # bench.board.CANDIDATES
REQS = "results/nd/m9_s204_sm8650/requests.json"
PORT, THREADS, REPS, ROWS = 8093, 4, 5, 100
ARGS = ["--device", "none", "-ngl", "0", "-t", str(THREADS), "-c", "4096", "-np", "2", "--cache-ram", "0", "-fit", "off",
        "--host", "127.0.0.1", "--port", str(PORT)]


def start(log_path: Path):
    f = open(log_path, "w")
    p = subprocess.Popen([SERVER, "-m", str(MODEL), *ARGS], stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{PORT}"
    for _ in range(300):
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=2) as r:
                if json.loads(r.read()).get("status") == "ok":
                    return p, url
        except Exception:
            pass
        if p.poll() is not None:
            break
        time.sleep(1)
    p.terminate()
    raise RuntimeError("server did not become healthy")


def check_log(text: str) -> dict:
    slots = re.search(r"n_slots = (\d+)", text)
    ctx = re.findall(r"n_ctx_slot = (\d+)", text) or re.findall(r"new slot.*?n_ctx = (\d+)", text)
    return {"slots": int(slots[1]) if slots else None, "ctx_slot": sorted({int(c) for c in ctx}),
            "gpu_layers": "offloaded 0/" in text or "no GPU" in text or "-ngl 0" in text,
            "build": (re.search(r"build: (\d+ \([0-9a-f]+\))", text) or [None, None])[1]}


def run_arm(out: Path, label: str, reqs: list) -> dict:
    arm = out / label
    arm.mkdir(parents=True, exist_ok=False)
    p, url = start(arm / "server.log")
    try:
        chk = check_log((arm / "server.log").read_text())
        (arm / "start.json").write_text(json.dumps(chk | {"args": ARGS, "t": time.strftime("%F %T")}, indent=1))
        if chk["slots"] != 2:
            raise RuntimeError(f"{label}: slots {chk}")
        def stamped(u, req):          # as M9-S204's caller: sent_at just before the HTTP call, i.e. after any admission wait
            sent = time.time()
            r = nd_probs.call(u, req, timeout_s=600.0)
            return r | {"sent_at": sent, "received_at": time.time()}
        dispatch = paired_callers(stamped, serialize=label.startswith("Q"))
        clients = [("A", reqs), ("B", reqs[10:] + reqs[:10])]
        timed = dispatch
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(nd_probs.run, {"requests": rs}, url, "cpu", MODEL.name, "homebrew", label + c, REPS,
                                str(arm / f"{c}.jsonl"), caller=timed(c)) for c, rs in clients]
            for j in jobs:
                j.result()
    finally:
        p.terminate()
        p.wait(timeout=60)
    return score_arm(arm)


def score_arm(arm: Path) -> dict:
    rows = {c: read_rows(arm / f"{c}.jsonl") for c in "AB"}
    res = {c: read_stream(rows[c]) | admission_metrics(rows[c]) for c in "AB"}
    res["overlap"] = min(overlap(rows["A"], rows["B"]), overlap(rows["B"], rows["A"]))
    res["admission"] = admission_arm_metrics(rows)
    (arm / "score.json").write_text(json.dumps(res, indent=1))
    return res


def read(out: Path) -> dict:
    arms, invalid = {}, []
    for a in ARMS:
        if not (out / a / "B.jsonl").exists():
            invalid.append(f"{a} not run")
            continue
        s = arms[a] = score_arm(out / a)
        for c in "AB":
            if s[c]["rows"] != ROWS or s[c]["answered"] != ROWS:
                invalid.append(f"{a} {c}: {s[c]['answered']} of {s[c]['rows']} answered")
        if a[0] == "O" and s["overlap"] < 0.8 or a[0] == "Q" and s["overlap"] > 0:
            invalid.append(f"{a}: overlap {s['overlap']:.2f}")
        if not s["admission"]["paired_arrivals"]:
            invalid.append(f"{a}: arrivals not paired")
    if invalid:
        return {"arms": arms, "invalid": invalid, "reading": "no reading: invalid"}
    odd = {a: arms[a]["A"]["text_odd_calls"] + arms[a]["B"]["text_odd_calls"] for a in ARMS}
    o = [odd["O_a"], odd["O_b"]]
    q = [odd["Q_a"], odd["Q_b"]]
    rd = ("two slots vary on the CPU" if min(o) >= 1 and max(q) == 0 else
          "two slots hold on the CPU" if max(o) == 0 and max(q) == 0 else "mixed")
    return {"arms": arms, "invalid": [], "text_odd_calls": odd, "reading": rd}


def main(argv=None) -> int:
    a = argv or sys.argv[1:]
    out = Path(a[1])
    if a[0] == "run":
        import hashlib
        h = hashlib.sha256(MODEL.read_bytes()).hexdigest()
        if h != MODEL_SHA:
            raise SystemExit(f"model sha {h} differs")
        os.environ.setdefault(nd_probs.DATE_ENV, "26 Jul 2024")
        reqs = json.load(open(REQS))
        for label in (a[2:] or ARMS):
            if (out / label / "score.json").exists():
                continue
            print(time.strftime("%F %T"), label, json.dumps(run_arm(out, label, reqs)), flush=True)
    r = read(out)
    json.dump(r, open(out / "reading.json", "w"), indent=1)
    print(json.dumps({k: r[k] for k in r if k != "arms"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
