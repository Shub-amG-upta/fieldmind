"""Task #8 (paper_nd/TASKS.md): does Qualcomm's own runtime (Genie / QNN HTP) vary on the same prompts?

    python -m bench.nd_genie run reports/data/nd_m9_first20.json --session G1 --reps 5 --out results/nd/m9_genie_sm8650/G1.jsonl
    python -m bench.nd_genie analyse results/nd/m9_genie_sm8650/G1.jsonl [more.jsonl ...]

Runs the Llama 3.2 3B Instruct Genie bundle already on the SM8650 (/data/local/tmp/genie_bundle, Qualcomm AI Hub export,
3 context binaries for v75) with `genie-t2t-run`, one process per call, greedy sampling (the bundle's own
genie_config_fieldmind.json: top-k 1). Each prompt is wrapped in the Llama 3 chat template as a single user turn, the
same turn bench.nd_probs sends to llama-server's chat endpoint. Genie has no grammar and no log-probabilities, so the
measure is the reply text: a prompt is "reply-identical" when all its calls in a session return the same text.

Pre-registration: reports/nd/m9_cause_prereg.md, amendment M9-S8. Plant data is synthetic.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import itertools
import json
import os
import subprocess
import sys
import tempfile
import time

BUNDLE = "/data/local/tmp/genie_bundle"
CONFIG = "genie_config_nd_cap60.json"           # the bundle's genie_config_fieldmind.json (top-k 1, greedy) plus dialog max-num-tokens 60; sha256 recorded per row
PROMPT_FILE = "_nd_genie_prompt.txt"
PROFILE_FILE = "_nd_genie_profile_{tag}.json"   # one file per call: genie-t2t-run will not overwrite one
TIMEOUT_S = 180.0                              # DESIGN (range 60-300): one call, model load included


def prompt_text(req: dict) -> str:
    """The Llama 3 chat template for one user turn (the bundle's earlier FieldMind prompt files use the same form).
    A "raw" request (M9-S52 length sweep) already holds the exact text and is sent unchanged."""
    if req.get("raw"):
        return req["prompt"]
    return ("<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\n" + req["prompt"]
            + "<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n")


def parse_reply(stdout: str) -> str | None:
    """genie-t2t-run prints the answer between "[BEGIN]:" and "[END]"; None when either marker is missing."""
    b = stdout.find("[BEGIN]:")
    e = stdout.find("[END]", b + 1) if b >= 0 else -1
    if b < 0 or e < 0:
        return None
    return stdout[b + len("[BEGIN]:"):e].strip()


def _sh(serial: str, cmd: str, timeout: float = TIMEOUT_S) -> subprocess.CompletedProcess:
    return subprocess.run(["adb", "-s", serial, "shell", cmd], capture_output=True, text=True, timeout=timeout)


def _sha_local(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


class Board:
    """The few board operations the runner needs (replaced by a fake in the tests)."""

    def __init__(self, serial: str, bundle: str = BUNDLE, config: str = CONFIG, ld_path: str | None = None,
                 adsp_path: str | None = None, prompt_file: str = PROMPT_FILE):
        # M9-48 (SM8750): that bundle keeps no libraries; they live in the QAIRT folder. Default: the bundle (unchanged).
        # M9-G1: prompt_file lets two processes run at once without overwriting each other's prompt (default unchanged).
        self.serial, self.bundle, self.config = serial, bundle, config
        self.ld_path, self.adsp_path = ld_path or bundle, adsp_path or bundle
        self.prompt_file = prompt_file

    def sha256(self, name: str) -> str:
        out = _sh(self.serial, f"sha256sum {self.bundle}/{name}", 60).stdout.split()
        return out[0] if out else ""

    def push_prompt(self, text: str) -> bool:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write(text)
            local = f.name
        try:
            subprocess.run(["adb", "-s", self.serial, "push", local, f"{self.bundle}/{self.prompt_file}"],
                           capture_output=True, timeout=60, check=True)
            return self.sha256(self.prompt_file) == _sha_local(local)     # CLAUDE.md: sha256 after every push
        finally:
            os.unlink(local)

    def generate(self, tag: str) -> tuple[int, str, str]:
        cmd = (f"cd {self.bundle} && LD_LIBRARY_PATH={self.ld_path} ADSP_LIBRARY_PATH={self.adsp_path} ./genie-t2t-run -c {self.config} "
               f"--prompt_file {self.prompt_file} --profile {PROFILE_FILE.format(tag=tag)}")
        p = _sh(self.serial, cmd)
        return p.returncode, p.stdout, p.stderr

    def profile(self, tag: str) -> dict:
        txt = _sh(self.serial, f"cat {self.bundle}/{PROFILE_FILE.format(tag=tag)}", 30).stdout
        try:
            ev = {e["type"]: e for c in json.loads(txt).get("components", []) for e in c.get("events", [])}
        except (ValueError, AttributeError):
            return {}
        q = ev.get("GenieDialog_query", {})
        get = lambda k: (q.get(k) or {}).get("value")                                   # noqa: E731
        return {"prompt_tokens": get("num-prompt-tokens"), "gen_tokens": get("num-generated-tokens"),
                "ttft_us": get("time-to-first-token"), "init_us": (ev.get("GenieDialog_create", {}).get("init-time") or {}).get("value")}


def run(doc: dict, board, session: str, reps: int, out_path: str, temp_every: int = 12, temp=None,
        hold_c: float | None = None, temp_each_call: bool = False, sleep=time.sleep, poll_s: float = 5.0,
        wall: bool = False, clock=time.time) -> dict:
    """reps passes over the requests (rep-major, as bench.nd_probs.run); one row per call; resumable by (rep, id).
    Chip temperature every `temp_every` calls to <out>.temps.jsonl (Shubham 19 Nov: temperature for every run).
    M9-S121: `hold_c` makes every call start only once cpu_max_c <= hold_c (polled every `poll_s`); `temp_each_call`
    (implied by hold_c) puts the start temperature (`start_cpu_c`) and the wait (`hold_wait_s`) on every row.
    M9-G1: `wall` puts the laptop wall-clock start / end of the generate call (`t_start_s`, `t_end_s`) on every row, so two
    processes' calls can be shown to overlap. Defaults keep the earlier behaviour exactly."""
    if temp is None:
        def temp():
            from bench.board import chip_temperature
            t = chip_temperature()
            return {"cpu_max_c": t.get("cpu_max_c"), "npu_max_c": t.get("npu_max_c")}
    n_call = 0
    done = set()
    if os.path.exists(out_path):
        for ln in open(out_path):
            r = json.loads(ln)
            done.add((r["rep"], r["id"]))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    cfg_sha = board.sha256(getattr(board, "config", CONFIG))
    counts = collections.Counter()
    with open(out_path, "a") as f:
        for rep in range(reps):
            for req in doc["requests"]:
                if (rep, req["id"]) in done:
                    continue
                if n_call % temp_every == 0:
                    with open(out_path.replace(".jsonl", ".temps.jsonl"), "a") as ft:
                        try:
                            ft.write(json.dumps({"session": session, "call": n_call, "rep": rep} | temp()) + "\n")
                        except Exception as e:   # a missed reading is logged, never fatal
                            ft.write(json.dumps({"session": session, "call": n_call, "error": str(e)[:200]}) + "\n")
                n_call += 1
                row = {"id": req["id"], "session": session, "rep": rep, "runtime": "genie", "config_sha256": cfg_sha}
                if hold_c is not None or temp_each_call:
                    waited = 0.0
                    c = temp().get("cpu_max_c")
                    while hold_c is not None and (c is None or c > hold_c):
                        sleep(poll_s)
                        waited += poll_s
                        c = temp().get("cpu_max_c")
                    row |= {"start_cpu_c": c, "hold_wait_s": waited}
                if "length" in req:
                    row["length"] = req["length"]
                if not board.push_prompt(prompt_text(req)):
                    row |= {"status": "error", "error": "prompt push: sha256 mismatch", "reply": None}
                else:
                    tag = f"{session}_{rep}_{req['id']}_{time.time_ns()}"   # unique across reruns too
                    t0 = time.perf_counter()
                    w0 = clock() if wall else None
                    rc, out, err = board.generate(tag)
                    if wall:
                        row |= {"t_start_s": w0, "t_end_s": clock()}
                    reply = parse_reply(out)
                    row |= {"status": "ok" if rc == 0 and reply is not None else "error", "rc": rc, "reply": reply,
                            "latency_ms": (time.perf_counter() - t0) * 1000, "stderr_tail": err[-300:]}
                    row |= board.profile(tag)
                counts[row["status"]] += 1
                f.write(json.dumps(row) + "\n")
                f.flush()
    return dict(counts)


def analyse(rows: list[dict]) -> dict:
    """Per session: prompts whose calls all returned the same text; differing reply pairs; failed calls."""
    out: dict = {}
    by: dict = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows:
        if r.get("status") == "ok":
            by[r["session"]][r["id"]].append(r["reply"])
    for s in sorted({r["session"] for r in rows}):
        per = by[s]
        pairs = [(a, b) for reps in per.values() for a, b in itertools.combinations(reps, 2)]
        ident = [len(set(reps)) == 1 for reps in per.values() if len(reps) >= 2]
        out[s] = {"prompts": len(per), "calls_ok": sum(len(v) for v in per.values()),
                  "calls_failed": sum(1 for r in rows if r["session"] == s and r.get("status") != "ok"),
                  "reply_identical_share": (sum(ident) / len(ident)) if ident else None,
                  "prompts_varying": sum(1 for x in ident if not x),
                  "reply_pairs_differing": sum(a != b for a, b in pairs), "reply_pairs": len(pairs),
                  "distinct_replies_per_prompt": {str(k): len(set(v)) for k, v in sorted(per.items(), key=lambda kv: str(kv[0]))}}
    return out


# M9-S52 (#26, length part): M9-S38's lengths that fit the bundle's 2,048-token context with the 60-token answer cap
# (2,500 is left out). Pass A order is M9-S38's without 2,500; pass B reverses it.
GENIE_LENGTHS = [700, 50, 1400, 160, 330, 75, 1000, 230, 1900, 110, 480]
GENIE_CONTEXT = 2048
ANSWER_CAP = 60
LONG = 700
MIN_VARY = 4                                     # one sixth of the 24 long cells (4 lengths x 6 sources) in a pass


def lengths_for(context: int = GENIE_CONTEXT) -> list[int]:
    """M9-S38's lengths that fit the context with the answer cap, in pass-A order (2,048 gives M9-S52's 11)."""
    from bench.nd_length_sweep import LENGTHS
    return [T for T in LENGTHS if T + ANSWER_CAP <= context]


def prepare_lengths(ids_doc: dict, post, context: int = GENIE_CONTEXT) -> dict:
    """Text for each (length, source): the token ids M9-S38's `prepare` made (chat template included), cut to T and
    detokenized by the pinned build's server; refused unless tokenizing the text gives back exactly the same ids."""
    reqs = []
    for s in ids_doc["sources"]:
        for T in sorted(lengths_for(context)):
            if T + ANSWER_CAP > context:
                raise ValueError(f"length {T} does not fit the context")
            ids = s["ids"][:T]
            if len(ids) < T:
                raise ValueError(f"source {s['source']} is shorter than {T} tokens")
            text = post("/detokenize", {"tokens": ids})["content"]
            back = post("/tokenize", {"content": text, "add_special": False, "parse_special": True})["tokens"]
            if back != ids:
                raise ValueError(f"round trip differs: source {s['source']}, length {T}")
            reqs.append({"id": f"T{T}_s{s['source']}", "length": T, "source": s["source"], "raw": True, "prompt": text})
    return {"requests": reqs}


def order_lengths(doc: dict, name: str) -> dict:
    present = {r["length"] for r in doc["requests"]}
    base = [T for T in __import__("bench.nd_length_sweep", fromlist=["LENGTHS"]).LENGTHS if T in present]
    order = base if name == "A" else base[::-1]
    rank = {T: i for i, T in enumerate(order)}
    return {**doc, "requests": sorted(doc["requests"], key=lambda r: (rank[r["length"]], r["source"]))}


def analyse_lengths(rows: list[dict], min_len: int = LONG) -> dict:
    """Per session: (length, source) cells whose ok calls returned more than one reply text, at all lengths and at
    >= min_len; failed calls; the largest gap between Genie's own prompt-token count and the cell's length."""
    out = {}
    for sess in sorted({r["session"] for r in rows}):
        mine = [r for r in rows if r["session"] == sess]
        by = collections.defaultdict(set)
        for r in mine:
            if r.get("status") == "ok":
                by[(r["length"], r["id"])].add(r["reply"])
        gaps = [abs(r["prompt_tokens"] - r["length"]) for r in mine if r.get("prompt_tokens") is not None]
        out[sess] = {"cells": len(by), "varying": sum(len(v) > 1 for v in by.values()),
                     "long_cells": sum(1 for k in by if k[0] >= min_len),
                     "long_varying": sum(len(v) > 1 for k, v in by.items() if k[0] >= min_len),
                     "failed_calls": sum(r.get("status") != "ok" for r in mine),
                     "max_prompt_token_gap": max(gaps) if gaps else None}
    return out


def genie_long_reading(passes: list[dict]) -> str:
    """M9-S52 reading over the two passes' analyse_lengths entries."""
    if len(passes) < 2:
        return "incomplete"
    if all(p["varying"] == 0 for p in passes):
        return "Genie is repeatable up to 1,900 tokens"
    if all(p["long_varying"] >= MIN_VARY for p in passes):
        return "Genie varies on long prompts"
    return "partial"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    r = sub.add_parser("run")
    r.add_argument("requests")
    r.add_argument("--session", required=True)
    r.add_argument("--reps", type=int, default=5)
    r.add_argument("--out", required=True)
    r.add_argument("--serial", default=os.environ.get("ANDROID_SERIAL", "ab8f6592"))
    r.add_argument("--limit", type=int, default=None)
    r.add_argument("--order", choices=["A", "B"], default=None, help="M9-S52: run a length-request file in pass order")
    r.add_argument("--bundle", default=BUNDLE, help="Genie bundle folder on the board (default: the SM8650's)")
    r.add_argument("--config", default=CONFIG, help="Genie config file in the bundle (default: the SM8650's cap-60 config)")
    r.add_argument("--ld-path", default=None, help="LD_LIBRARY_PATH on the board (default: the bundle folder)")
    r.add_argument("--adsp-path", default=None, help="ADSP_LIBRARY_PATH on the board (default: the bundle folder)")
    r.add_argument("--hold-c", type=float, default=None, help="M9-S121: start each call only at cpu_max_c <= this")
    r.add_argument("--temp-each-call", action="store_true", help="M9-S121: start temperature on every row")
    r.add_argument("--prompt-file", default=PROMPT_FILE, help="M9-G1: prompt file name in the bundle (one per concurrent process)")
    r.add_argument("--wall", action="store_true", help="M9-G1: wall-clock start / end of each call on its row")
    pl = sub.add_parser("prepare-lengths", help="M9-S52: text for each (length, source) from M9-S38's ids")
    pl.add_argument("ids")
    pl.add_argument("--url", required=True, help="a pinned-build llama-server with the same model (host is fine)")
    pl.add_argument("--out", required=True)
    pl.add_argument("--context", type=int, default=GENIE_CONTEXT, help="the bundle's context size (SM8750 1B: 4096)")
    al = sub.add_parser("analyse-lengths")
    al.add_argument("rows", nargs="+")
    a_ = sub.add_parser("analyse")
    a_.add_argument("rows", nargs="+")
    a = ap.parse_args(argv)
    if a.what == "run":
        doc = json.load(open(a.requests))
        if a.order:
            doc = order_lengths(doc, a.order)
        if a.limit:
            doc = {**doc, "requests": doc["requests"][:a.limit]}
        print(run(doc, Board(a.serial, a.bundle, a.config, a.ld_path, a.adsp_path, a.prompt_file), a.session, a.reps, a.out,
                  hold_c=a.hold_c, temp_each_call=a.temp_each_call, wall=a.wall))
        return 0
    if a.what == "prepare-lengths":
        from bench import nd_shape_run as R
        doc = prepare_lengths(json.load(open(a.ids)), lambda path, body: R._post(a.url, path, body), a.context)
        json.dump(doc, open(a.out, "w"), indent=0)
        print(len(doc["requests"]), "requests; every round trip exact")
        return 0
    rows = [json.loads(ln) for p in a.rows for ln in open(p) if ln.strip()]
    if a.what == "analyse-lengths":
        per = analyse_lengths(rows)
        print(json.dumps({"passes": per, "reading": genie_long_reading(list(per.values()))}, indent=1))
        return 0
    print(json.dumps(analyse(rows), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
