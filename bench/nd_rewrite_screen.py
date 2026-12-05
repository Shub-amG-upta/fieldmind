"""S189 8 Elite stock-pin versus upstream Hexagon rewrite screen."""

import argparse
import hashlib
import json
import re
import subprocess
import time

from bench import board, nd_stress
from bench.nd_queue_followups import (
    MODEL, ROOT, SAFETY_C, preflight, read_rows, temperature,
    verify_committed_registration, wait_cool,
)

SERIAL = "1d9c8f40"      # default board (SM8750); M9-S189b passes --serial ab8f6592 --threads 4
THREADS = 6
ARMS = ("P_a", "R_a", "R_b", "P_b")
REPS = 10
# M9-S191 / M9-S191b: the pinned build plus only PR #32582's HMX-queue ordering (paper_nd/patches/s191_queue_order/), arms P/Q
S191_IDS = ("M9-S191", "M9-S191b")
S191_ARMS = ("P_a", "Q_a", "Q_b", "P_b")
S191_PACKAGE = "pin-qorder"
# M9-S192 / M9-S192e: S191's patch plus PR #32582's HVX unlock before the HMX thread sleeps (paper_nd/patches/s192_hvx_unlock/);
# same arms and rule as S191. run id -> (package, run-note prefix, what the reading names)
PATCH_RUNS = {
    "M9-S191": (S191_PACKAGE, "M9-S191 build commit", "queue ordering"),
    "M9-S191b": (S191_PACKAGE, "M9-S191 build commit", "queue ordering"),
    "M9-S192": ("pin-qunlock", "M9-S192 build commit", "queue ordering plus the HVX unlock"),
    "M9-S192e": ("pin-qunlock", "M9-S192 build commit", "queue ordering plus the HVX unlock"),
}
# M9-S195 (27 Nov): bisection of PR #32582 along its own commits on master b12723 (abca69200). Same arms as S191 (P = pin,
# Q = the prefix package); run id -> (package, run-note prefix). Later points (S195d...) are added by registered note only.
BISECT_RUNS = {
    "M9-S195a": ("pr-abca69200", "M9-S195a build commit"),   # master b12723, none of the PR
    "M9-S195b": ("pr-e17f76366", "M9-S195b build commit"),   # + PR commit 1 (DMA pipeline, htp_tensor_read, cache/mdev cleanup)
    "M9-S195c": ("pr-d8b42399c", "M9-S195c build commit"),   # + PR commits 1-4 (graph lowering, host solver, INT-HMX W8A8 matmul)
    "M9-S195d": ("pr-99f2676e6", "M9-S195d build commit"),   # + PR commits 1-14 (first buildable after commit 1's blocker)
    "M9-S195e": ("pr-bf459be30", "M9-S195e build commit"),   # + PR commits 1-15 (last backend change; 16-18 tests/scripts/docs)
}
LIKE_PR_MAX = 3      # registered (M9-S195): the PR head gave 1-3 of 12 prompts varying (S189b / S189c), the pin 12 of 12
LIKE_PIN_MIN = 9


def reading_s195(scores):
    """Registered (M9-S195): with both pin arms varying (>= 2), the package reads "like the PR" if both Q arms have
    <= LIKE_PR_MAX of 12 prompts varying, "like the pin" if both have >= LIKE_PIN_MIN, else "between"."""
    valid = all(x["valid"] for x in scores.values())
    pins = all(scores[a]["varying"] >= 2 for a in ("P_a", "P_b"))
    q = [scores[a]["varying"] for a in ("Q_a", "Q_b")]
    if not valid or not pins:
        return "inconclusive"
    if max(q) <= LIKE_PR_MAX:
        return "like the PR"
    if min(q) >= LIKE_PIN_MIN:
        return "like the pin"
    return "between"


def reading_s191(scores, what="queue ordering"):
    """Registered (M9-S191): "removes" if both Q arms <= 1 prompt varying while both pin arms >= 2;
    "does not remove" if either Q arm >= 2 and the controls vary; otherwise "inconclusive"."""
    valid = all(x["valid"] for x in scores.values())
    pins = all(scores[a]["varying"] >= 2 for a in ("P_a", "P_b"))
    q = [scores[a]["varying"] for a in ("Q_a", "Q_b")]
    if not valid or not pins:
        return "inconclusive"
    if max(q) <= 1:
        return f"{what} removes the variation"
    if max(q) >= 2:
        return f"{what} does not remove it"
    return "inconclusive"


def check_log(log, expected, threads=6):
    build = re.search(r"build\s+\d+\s+\(([0-9a-f]+)\)", log)
    buffer = re.search(r"HTP0 model buffer size\s*=\s*([\d.]+)", log)
    return (
        bool(build and len(build[1]) >= 7 and expected.startswith(build[1]))
        and bool(buffer and float(buffer[1]) > 0)
        and "offloaded 29/29" in log
        and (f"hwinfo: threads {threads}," in log or re.search(rf"hwinfo: threads \d+, hvx {threads}\b", log) is not None)  # amendment A (26 Nov): the rewrite reports the DSP thread total and the HVX workers separately; amendment B (M9-S189b): the thread count is per board
        and "n_slots = 1, n_ctx_slot = 4096," in log
        and "nd hmxcap: HMX matmuls use 1" not in log
    )


def run_arm(label, package, commit, prompts, out):
    preflight(SERIAL, package)
    wait_cool(SERIAL)
    preflight(SERIAL, package)
    info, rc = board.guarded_start("npu", MODEL, pkg=package, serial=SERIAL)
    if rc and "command" not in info:
        raise RuntimeError(f"{label}: {info['guard']}")
    path = out / f"{label}.jsonl"
    last_sample = float("-inf")

    def call(url, ids):
        nonlocal last_sample
        if time.monotonic() - last_sample >= 30:
            last_sample = time.monotonic()
            if temperature(SERIAL) >= SAFETY_C:
                raise RuntimeError(f"{label}: thermal stop")
        return nd_stress.R.call(url, ids)

    try:
        (out / f"{label}.start.json").write_text(json.dumps(info, indent=2))
        if rc or info["ready_after_s"] is None or not check_log(board.lane_log("npu", SERIAL), commit, THREADS):
            raise RuntimeError(f"{label}: invalid startup, build, thread configuration or offload")
        nd_stress.run(prompts, info["url"], label, REPS, str(path), "npu", caller=call,
                      temp=lambda: board.chip_temperature(SERIAL), stop_after_fails=3)
    finally:
        try:
            (out / f"{label}.lane.log").write_text(board.lane_log("npu", SERIAL))
        finally:
            _, stop_rc = board.checked_stop(SERIAL)
            if stop_rc:
                raise RuntimeError(f"{label}: server stop did not clear; handoff blocked")
    rows = read_rows(path)
    score = nd_stress.analyse_session(rows)
    score["valid"] = len(rows) == REPS * len(prompts["requests"]) and score["failed"] <= 5
    score["text_varying"] = sum(
        len({r.get("reply") for r in rows[nd_stress.SKIP:] if r["id"] == req["id"] and r["status"] == "ok"}) > 1
        for req in prompts["requests"]
    )
    (out / f"{label}.score.json").write_text(json.dumps(score, indent=2))
    print(label, json.dumps(score), flush=True)
    return score


def main():
    global SERIAL, THREADS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rewrite-sha", required=True, help="Full commit recorded in the shared run note")
    parser.add_argument("--out", required=True, help="New output directory")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--serial", default=SERIAL, help="board serial (M9-S189b: ab8f6592, the SM8650)")
    parser.add_argument("--threads", type=int, default=THREADS, help="registered HVX thread count of that board (SM8750 6, SM8650 4)")
    parser.add_argument("--run-id", default="M9-S189", help="registered amendment id (M9-S189 or M9-S189b)")
    args = parser.parse_args()
    SERIAL, THREADS = args.serial, args.threads
    if not re.fullmatch(r"[0-9a-f]{40}", args.rewrite_sha):
        parser.error("provide a full lowercase commit SHA")
    bisect = args.run_id in BISECT_RUNS
    s191 = args.run_id in PATCH_RUNS or bisect
    table = BISECT_RUNS if bisect else PATCH_RUNS
    arms = S191_ARMS if s191 else ARMS
    package = f"{board.ND_BUILDS}/{table[args.run_id][0]}" if s191 else f"{board.ND_BUILDS}/rewrite-{args.rewrite_sha[:9]}"
    if not args.execute:
        print(f"{SERIAL}: {' -> '.join(arms)}, 120 calls per arm; test package {package}")
        return
    verify_committed_registration(args.run_id)
    note = table[args.run_id][1] if s191 else "M9-S189 rewrite commit"
    if not re.search(rf"^{note}: {args.rewrite_sha}$",
                     subprocess.check_output(
                         ["git", "show", "HEAD:reports/nd/m9_cause_prereg.md"], cwd=ROOT, text=True), re.M):
        parser.error(f"record the exact commit in a committed run note first ('{note}: <sha>')")
    prompt_file = ROOT / "reports/data/nd_stress_ids.json"
    raw = prompt_file.read_bytes()
    if not hashlib.sha256(raw).hexdigest().startswith("a3fc2c5309dcc5a5"):
        raise RuntimeError("ST-1 prompt hash mismatch")
    prompts = json.loads(raw)
    preflight(SERIAL, package)
    preflight(SERIAL, board.DEVICE_PKG)
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=False)
    scores = {
        label: run_arm(label, package if label[0] in "RQ" else board.DEVICE_PKG,
                       args.rewrite_sha if label[0] in "RQ" else "99b95488c", prompts, out)
        for label in arms
    }
    if s191:
        reading = reading_s195(scores) if bisect else reading_s191(scores, PATCH_RUNS[args.run_id][2])
        (out / "summary.json").write_text(json.dumps({"run_id": args.run_id, "reading": reading, "arms": scores}, indent=2))
        print(reading)
        return
    valid = all(x["valid"] for x in scores.values())
    pin_varies = all(scores[label]["varying"] >= 2 for label in ("P_a", "P_b"))
    rewrite_varies = any(scores[label]["varying"] > 0 for label in ("R_a", "R_b"))
    reading = ("inconclusive" if not valid or not pin_varies else
               "variation persists in the rewrite" if rewrite_varies else "no rewrite variation observed")
    (out / "summary.json").write_text(json.dumps({"reading": reading, "arms": scores}, indent=2))
    print(reading)


if __name__ == "__main__":
    main()
