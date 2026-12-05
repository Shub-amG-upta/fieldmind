"""Board-owner runner for concurrency, admission, and GSM8K token-log experiments."""

import argparse
from collections import Counter, defaultdict
import json
import os
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench import board, nd_probs, nd_tune


ROOT = Path(__file__).resolve().parents[1]
MODEL = "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf"
CAP_PACKAGE = "/data/local/tmp/llm/nd_m3/pin-hmxsel"
CAP_BUILD = "2e37d47f6"
BOARDS = {"ab8f6592": ("SM8650", 35.1), "1d9c8f40": ("SM8750", 42.0)}
RUNS = {
    "M9-S186": ("matched-context", "ab8f6592"),
    "M9-S187": ("matched-context", "1d9c8f40"),
    "M9-S188": ("gsm8k-tokens", "ab8f6592"),
    "M9-S187r": ("matched-context", "1d9c8f40"),
    "M9-S187s": ("matched-context", "1d9c8f40"),
    "M9-S196": ("matched-context", "1d9c8f40"),
    "M9-S196r": ("matched-context", "1d9c8f40"),
    "M9-S204": ("admission", "ab8f6592"),
    "M9-S204b": ("admission", "1d9c8f40"),   # registered (M9-S204b): S204 unchanged on the SM8750
}
# registered (M9-S196): S187's design with 10 repeats per prompt instead of 5 (200 calls per client); nothing else changes.
REPS_RUNS = {"M9-S196": 10, "M9-S196r": 10}   # M9-S196r: the resume keeps S196's 10 repeats
# registered (M9-S187s): resume of M9-S187r after its 22:47 USB/power drop. Runs only these arms in a new dir (C_b again
# from call 0; S187r's partial C_b is kept, not used) and takes A_a, B_a, C_a from S187r's dir for the summary.
RESUME_RUNS = {"M9-S187s": (("C_b", "B_b", "A_b"), "results/nd/m9_s187r_sm8750"),
               "M9-S196r": (("C_b", "B_b", "A_b"), "results/nd/m9_s196_sm8750")}   # M9-S196r: as S187s, after S196's 20:23 USB drop
SAFETY_C = 95
PAUSE_RUNS = {"M9-S187r": 60.0, "M9-S187s": 60.0, "M9-S196": 60.0, "M9-S196r": 60.0}   # registered (M9-S187r): at SAFETY_C, pause new calls until cpu_max_c <= this, then continue
PAUSE_MAX_S = 1800                # registered: a pause that has not cooled to the resume level in 30 min ends the arm


def make_caller(label, read_temp, call, start_temp, resume_c=None, pauses=None,
                clock=time.monotonic, sleep=time.sleep, period=30):
    """Wrap one model call with the thermal rule. resume_c None: stop at SAFETY_C (S186-S188).
    resume_c set (S187r): at SAFETY_C hold every client before its next call, poll each period until <= resume_c, record the pause."""
    lock = threading.Lock()
    sample = {"t": 0.0, "c": start_temp}

    def caller(url, req):
        with lock:
            now = clock()
            if now - sample["t"] >= period:
                sample.update(t=now, c=read_temp())
            if sample["c"] >= SAFETY_C:
                if resume_c is None:
                    raise RuntimeError(f"{label}: thermal stop at {sample['c']:.1f} C")
                t0, hit = clock(), sample["c"]
                while sample["c"] > resume_c:
                    if clock() - t0 >= PAUSE_MAX_S:
                        raise RuntimeError(f"{label}: pause did not cool to {resume_c} C in {PAUSE_MAX_S} s")
                    sleep(period)
                    sample.update(t=clock(), c=read_temp())
                if pauses is not None:
                    pauses.append({"hit_c": hit, "resume_c": sample["c"], "seconds": round(clock() - t0, 1)})
        sent_at = time.time()
        result = call(url, req)
        return result | {"sent_at": sent_at, "received_at": time.time(), "cpu_c": sample["c"]}
    return caller


def plan(study):
    if study in ("matched-context", "admission"):
        requests = json.loads((ROOT / "reports/data/nd_m9_first20.json").read_text())["requests"]
        if study == "admission":
            return requests, 5, [
                (label, ["-np", "2"], True, True) for label in ("O_a", "Q_a", "Q_b", "O_b")
            ]
        configs = {
            "A": (["-c", "2048"], False),
            "B": (["-np", "2"], False),
            "C": (["-np", "2"], True),
        }
        return requests, 5, [
            (label, *configs[label[0]], True)
            for label in ("A_a", "B_a", "C_a", "C_b", "B_b", "A_b")
        ]
    source = json.loads((ROOT / "reports/data/nd_gsm8k100_requests.json").read_text())
    original = next(req for req in source["requests"] if req["id"] == 74)
    phrase = "It takes him 2 hours to drive there at a speed of 70 mph."
    if original["prompt"].count(phrase) != 1 or str(original["answer"]) != "560":
        raise ValueError("question 74 no longer matches the registered source")
    explicit = dict(original, id="74-each-way",
                    prompt=original["prompt"].replace(phrase, "The drive takes 2 hours each way at 70 mph."))
    return [original, explicit], 20, [
        (name, [], False, capped)
        for name, capped in (("D_a", False), ("C_a", True), ("C_b", True), ("D_b", False))
    ]


def verify_committed_registration(run_id):
    text = subprocess.check_output(
        ["git", "show", "HEAD:reports/nd/m9_cause_prereg.md"], cwd=ROOT, text=True)
    if not re.search(rf"^## Amendment {re.escape(run_id)}\b", text, re.M):
        raise RuntimeError(f"{run_id} has no committed amendment; obtain the board owner's shared claim first")


def preflight(serial, package):
    expected, _ = BOARDS[serial]
    soc = board._adb("shell", "getprop", "ro.soc.model", serial=serial)
    if soc.returncode or not soc.stdout.strip().startswith(expected):
        raise RuntimeError(f"{expected} is not attached on its registered serial")
    check = board._adb("shell", f"test -x {package}/bin/llama-server", serial=serial)
    if check.returncode:
        raise RuntimeError(f"verified package must already be present at {package}")
    busy = board._adb(
        "shell", "pidof llama-server genie-t2t-run llama-eval-callback test-backend-ops bev-decide",
        serial=serial,
    )
    if busy.stdout.strip() or busy.returncode != 1 or busy.stderr.strip():
        raise RuntimeError("cannot verify that the board is idle; no process was stopped")
    board.check_model(MODEL, serial)


def temperature(serial):
    value = board.chip_temperature(serial).get("cpu_max_c")
    if not isinstance(value, (int, float)):
        raise RuntimeError("missing CPU temperature")
    return value


def wait_cool(serial):
    start = time.monotonic()
    while time.monotonic() - start < 40 * 60:
        temp = temperature(serial)
        if temp >= SAFETY_C:
            raise RuntimeError(f"board reached {temp:.1f} C")
        if temp <= BOARDS[serial][1] and time.monotonic() - start >= 600:
            return temp
        time.sleep(30)
    raise RuntimeError("cooldown did not reach the registered start threshold")


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def read_stream(rows):
    grouped = {}
    for row in rows[2:]:
        if row.get("status") == "ok" and row.get("tokens"):
            grouped.setdefault(row["id"], set()).add(nd_tune.record_hash(row["tokens"]))
    return {
        "rows": len(rows),
        "answered": sum(row.get("status") == "ok" and bool(row.get("tokens")) for row in rows),
        "prompts_varying": sum(len(records) > 1 for records in grouped.values()),
    }


def overlap(a, b):
    return sum(
        any(x["sent_at"] < y["received_at"] and y["sent_at"] < x["received_at"] for y in b)
        for x in a
    ) / len(a) if a else 0


def paired_callers(call, serialize):
    """Release two offered requests together. Alternate who enters first in queued pairs."""
    finished_first = threading.Event()
    pair = {"index": -1, "arrival_at": 0.0}

    def release_pair():
        finished_first.clear()
        pair.update(index=pair["index"] + 1, arrival_at=time.time())

    arrival = threading.Barrier(2, action=release_pair, timeout=300)

    def for_client(client):
        def dispatch(url, req):
            arrival.wait()
            first = client == ("A" if pair["index"] % 2 == 0 else "B")
            offered_at = pair["arrival_at"]
            if serialize and not first and not finished_first.wait(timeout=300):
                raise RuntimeError("serialized pair did not complete its first call")
            try:
                return call(url, req) | {"offered_at": offered_at, "pair_index": pair["index"]}
            finally:
                if serialize and first:
                    finished_first.set()
        return dispatch

    return for_client


def admission_metrics(rows):
    grouped = defaultdict(Counter)
    for row in rows[2:]:
        if row.get("status") == "ok" and row.get("tokens") and isinstance(row.get("reply"), str):
            grouped[row["id"]][row["reply"]] += 1
    return {
        "text_scored_calls": sum(sum(counts.values()) for counts in grouped.values()),
        "text_odd_calls": sum(sum(counts.values()) - max(counts.values()) for counts in grouped.values()),
        "text_prompts_varying": sum(len(counts) > 1 for counts in grouped.values()),
    }


def admission_arm_metrics(rows):
    combined = rows["A"] + rows["B"]
    wall = max(row["received_at"] for row in combined) - min(row["offered_at"] for row in combined)
    completed = sum(row["status"] == "ok" and bool(row.get("tokens")) for row in combined)
    count = len(rows["A"])

    def p95(values):
        values = sorted(values)
        return values[(95 * len(values) + 99) // 100 - 1]

    return {
        "paired_arrivals": all(a["pair_index"] == b["pair_index"] == i and a["offered_at"] == b["offered_at"]
                               for i, (a, b) in enumerate(zip(rows["A"], rows["B"]))) and count == len(rows["B"]),
        "wall_seconds": wall,
        "answered_per_second": completed / wall,
        "p95_offered_to_send_ms": p95([1000 * (r["sent_at"] - r["offered_at"]) for r in combined]),
        "p95_offered_to_reply_ms": p95([1000 * (r["received_at"] - r["offered_at"]) for r in combined]),
    }


def token_summary(rows):
    clean = {True: [], False: []}
    for row in rows:
        reply = row.get("reply")
        match = re.search(r"(?m)^####\s*([0-9]+)\s*$", reply or "")
        if row.get("status") == "ok" and row.get("tokens") and match:
            clean[int(match[1]) == 560].append(row)
    entry = {"calls": len(rows), "correct": len(clean[True]), "wrong": len(clean[False])}
    if clean[True] and clean[False]:
        a, b = clean[True][0]["tokens"], clean[False][0]["tokens"]
        split = nd_probs.first_split(a, b)
        if split is not None and split < min(len(a), len(b)):
            def top_gap(token):
                values = sorted((x for x in token["top"].values() if x is not None), reverse=True)
                return values[0] - values[1] if len(values) >= 2 else None

            entry["first_pair"] = {
                "split_token_index": split,
                "correct_token_id": a[split]["id"],
                "wrong_token_id": b[split]["id"],
                "correct_top2_gap": top_gap(a[split]),
                "wrong_top2_gap": top_gap(b[split]),
            }
    return entry


def run_arm(root, serial, args, parallel, capped, study, label, requests, reps, resume_c=None):
    package = CAP_PACKAGE if capped else board.DEVICE_PKG
    preflight(serial, package)
    start_temp = wait_cool(serial)
    preflight(serial, package)
    arm = root / label
    arm.mkdir()
    info, rc = board.guarded_start(
        "npu", MODEL, pkg=package, nd_env=["ND_HMX_NHVX=1"] if capped else [],
        nd_args=args, serial=serial,
    )
    (arm / "start.json").write_text(json.dumps(info | {"start_cpu_c": start_temp}, indent=2))
    if rc and "command" not in info:
        raise RuntimeError(f"{label}: {info['guard']}")

    try:
        if rc or info["ready_after_s"] is None:
            raise RuntimeError(f"{label}: startup was not valid")
        log = board.lane_log("npu", serial)
        slots = 2 if "-np" in args else 1
        context = 2048 if study in ("matched-context", "admission") else 4096
        if f"n_slots = {slots}, n_ctx_slot = {context}," not in log:
            raise RuntimeError(f"{label}: unexpected slot count or context")
        if ("offloaded 29/29" not in log
                or not re.search(r"HTP0 model buffer size\s*=\s*[1-9]", log)
                or ("nd hmxcap: HMX matmuls use 1" in log) != capped):
            raise RuntimeError(f"{label}: invalid offload or cap")
        build = re.search(r"build\s+\d+\s+\(([0-9a-f]+)\)", log)
        if build is None:
            raise RuntimeError(f"{label}: missing build fingerprint")
        expected_build = CAP_BUILD if capped else "99b95488c"
        expected_threads = 4 if serial == "ab8f6592" else 6
        if build[1] != expected_build or f"hwinfo: threads {expected_threads}," not in log:
            raise RuntimeError(f"{label}: unexpected build or global thread count")
        pauses = []
        caller = make_caller(label, lambda: temperature(serial), nd_probs.call, start_temp,
                             resume_c=resume_c, pauses=pauses)

        clients = [("A", requests)]
        if parallel:
            clients.append(("B", requests[10:] + requests[:10]))
        dispatch = paired_callers(caller, serialize=label.startswith("Q")) if study == "admission" else None
        with ThreadPoolExecutor(max_workers=len(clients)) as pool:
            jobs = [
                pool.submit(nd_probs.run, {"requests": reqs}, info["url"], "npu", MODEL, build[1],
                            label + client, reps, str(arm / f"{client}.jsonl"),
                            caller=dispatch(client) if dispatch else caller)
                for client, reqs in clients
            ]
            for job in jobs:
                job.result()
    finally:
        try:
            (arm / "lane.log").write_text(board.lane_log("npu", serial))
        finally:
            _, stop_rc = board.checked_stop(serial)
            if stop_rc:
                raise RuntimeError(f"{label}: server stop did not clear; handoff blocked")
    (arm / "pauses.json").write_text(json.dumps(pauses, indent=2))
    rows = {client: read_rows(arm / f"{client}.jsonl") for client, _ in clients}
    results = {client: read_stream(stream) for client, stream in rows.items()}
    if parallel:
        results["overlap"] = min(overlap(rows["A"], rows["B"]), overlap(rows["B"], rows["A"]))
    if study == "admission":
        for client in rows:
            results[client].update(admission_metrics(rows[client]))
        results["admission"] = admission_arm_metrics(rows)
    if study == "gsm8k-tokens":
        results["questions"] = {
            str(req["id"]): token_summary([row for row in rows["A"] if row["id"] == req["id"]])
            for req in requests
        }
    (arm / "score.json").write_text(json.dumps(results, indent=2))
    print(label, json.dumps(results), flush=True)
    return results


def matched_result(arms, rows=100):
    expected = {"A_a", "B_a", "C_a", "C_b", "B_b", "A_b"}
    valid = set(arms) == expected and all(
        set(result) == ({"A", "B", "overlap"} if label.startswith("C") else {"A"}) and
        all(info["rows"] == rows and info["answered"] >= 0.9 * rows
            for client, info in result.items() if client in ("A", "B"))
        and result.get("overlap", 1) >= 0.8
        for label, result in arms.items()
    )
    varies = {
        label: any(info["prompts_varying"] > 1 for key, info in result.items() if key in ("A", "B"))
        for label, result in arms.items()
    }
    return {"valid": valid, "varies": varies}


def admission_result(arms, rows=100):
    valid = set(arms) == {"O_a", "Q_a", "Q_b", "O_b"} and all(
        result["admission"]["paired_arrivals"]
        and (result["overlap"] >= 0.8 if label.startswith("O") else result["overlap"] == 0)
        and all(result[c]["rows"] == result[c]["answered"] == rows
                and result[c]["text_scored_calls"] == rows - 2
                for c in ("A", "B"))
        for label, result in arms.items()
    )
    odd = {label: sum(arm[c]["text_odd_calls"] for c in ("A", "B")) for label, arm in arms.items()}
    reading = "inconclusive"
    if valid and odd["O_a"] and odd["O_b"]:
        reading = "serialized replies repeat" if odd["Q_a"] == odd["Q_b"] == 0 else "serialized replies still vary"
    return {"valid": valid, "reading": reading, "text_odd_calls": odd, "arms": arms}


def resume_plan(run_id, arms):
    """Arms to run now, and the prior dir whose score.json files supply the rest (None when not a resume)."""
    if run_id not in RESUME_RUNS:
        return arms, None
    only, prior = RESUME_RUNS[run_id]
    return [a for a in arms if a[0] in only], Path(prior)


def prior_scores(prior, labels):
    return {label: json.loads((prior / label / "score.json").read_text()) for label in labels}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=("matched-context", "gsm8k-tokens", "admission"))
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--serial", choices=BOARDS, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--gen3-result", type=Path, help="S186 summary required for the Elite twin")
    parser.add_argument("--execute", action="store_true", help="Requires a committed amendment and owner handoff")
    args = parser.parse_args()
    if RUNS.get(args.run_id) != (args.study, args.serial):
        parser.error("run ID does not match the requested study and board")
    requests, reps, arms = plan(args.study)
    reps = REPS_RUNS.get(args.run_id, reps)
    arms, prior = resume_plan(args.run_id, arms)
    if not args.execute:
        for label, flags, parallel, capped in arms:
            print(label, flags, "2 clients" if parallel else "1 client",
                  "HMX cap" if capped else "stock", f"{len(requests)*reps} calls/client")
        return
    verify_committed_registration(args.run_id)
    if args.run_id.startswith("M9-S187"):
        if not args.gen3_result:
            parser.error("S187 requires the valid S186 summary (--gen3-result)")
        gen3 = json.loads(args.gen3_result.read_text())
        if gen3.get("run_id") != "M9-S186" or gen3.get("valid") is not True:
            raise RuntimeError("complete a valid S186 first")
    for key in ("ND_CACHE_PROMPT", "ND_SAMPLING", "ND_ERASE_SLOT"):
        os.environ.pop(key, None)
    os.environ["ND_DATE_STRING"] = "26 Jul 2024"
    preflight(args.serial, CAP_PACKAGE)
    if args.study == "gsm8k-tokens":
        preflight(args.serial, board.DEVICE_PKG)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "requests.json").write_text(json.dumps(requests, indent=2))
    results = {
        label: run_arm(args.out, args.serial, flags, parallel, capped, args.study, label, requests, reps,
                       resume_c=PAUSE_RUNS.get(args.run_id))
        for label, flags, parallel, capped in arms
    }
    if prior is not None:
        done = [label for label, *_ in plan(args.study)[2] if label not in results]
        results = {**prior_scores(prior, done), **results}
    summary = matched_result(results, len(requests) * reps) if args.study == "matched-context" else {"arms": results}
    if args.study == "admission":
        summary = admission_result(results, len(requests) * reps)
    (args.out / "summary.json").write_text(json.dumps({"run_id": args.run_id, **summary}, indent=2))


if __name__ == "__main__":
    main()
