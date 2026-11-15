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
    """The Llama 3 chat template for one user turn (the bundle's earlier FieldMind prompt files use the same form)."""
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

    def __init__(self, serial: str):
        self.serial = serial

    def sha256(self, name: str) -> str:
        out = _sh(self.serial, f"sha256sum {BUNDLE}/{name}", 60).stdout.split()
        return out[0] if out else ""

    def push_prompt(self, text: str) -> bool:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write(text)
            local = f.name
        try:
            subprocess.run(["adb", "-s", self.serial, "push", local, f"{BUNDLE}/{PROMPT_FILE}"],
                           capture_output=True, timeout=60, check=True)
            return self.sha256(PROMPT_FILE) == _sha_local(local)     # CLAUDE.md: sha256 after every push
        finally:
            os.unlink(local)

    def generate(self, tag: str) -> tuple[int, str, str]:
        cmd = (f"cd {BUNDLE} && LD_LIBRARY_PATH={BUNDLE} ADSP_LIBRARY_PATH={BUNDLE} ./genie-t2t-run -c {CONFIG} "
               f"--prompt_file {PROMPT_FILE} --profile {PROFILE_FILE.format(tag=tag)}")
        p = _sh(self.serial, cmd)
        return p.returncode, p.stdout, p.stderr

    def profile(self, tag: str) -> dict:
        txt = _sh(self.serial, f"cat {BUNDLE}/{PROFILE_FILE.format(tag=tag)}", 30).stdout
        try:
            ev = {e["type"]: e for c in json.loads(txt).get("components", []) for e in c.get("events", [])}
        except (ValueError, AttributeError):
            return {}
        q = ev.get("GenieDialog_query", {})
        get = lambda k: (q.get(k) or {}).get("value")                                   # noqa: E731
        return {"prompt_tokens": get("num-prompt-tokens"), "gen_tokens": get("num-generated-tokens"),
                "ttft_us": get("time-to-first-token"), "init_us": (ev.get("GenieDialog_create", {}).get("init-time") or {}).get("value")}


def run(doc: dict, board, session: str, reps: int, out_path: str) -> dict:
    """reps passes over the requests (rep-major, as bench.nd_probs.run); one row per call; resumable by (rep, id)."""
    done = set()
    if os.path.exists(out_path):
        for ln in open(out_path):
            r = json.loads(ln)
            done.add((r["rep"], r["id"]))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    cfg_sha = board.sha256(CONFIG)
    counts = collections.Counter()
    with open(out_path, "a") as f:
        for rep in range(reps):
            for req in doc["requests"]:
                if (rep, req["id"]) in done:
                    continue
                row = {"id": req["id"], "session": session, "rep": rep, "runtime": "genie", "config_sha256": cfg_sha}
                if not board.push_prompt(prompt_text(req)):
                    row |= {"status": "error", "error": "prompt push: sha256 mismatch", "reply": None}
                else:
<<<<<<< ours
                    tag = f"{session}_{rep}_{req['id']}"
=======
                    tag = f"{session}_{rep}_{req['id']}_{time.time_ns()}"   # unique across reruns too
>>>>>>> theirs
                    t0 = time.perf_counter()
                    rc, out, err = board.generate(tag)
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
    a_ = sub.add_parser("analyse")
    a_.add_argument("rows", nargs="+")
    a = ap.parse_args(argv)
    if a.what == "run":
        doc = json.load(open(a.requests))
        if a.limit:
            doc = {**doc, "requests": doc["requests"][:a.limit]}
        print(run(doc, Board(a.serial), a.session, a.reps, a.out))
        return 0
    rows = [json.loads(ln) for p in a.rows for ln in open(p) if ln.strip()]
    print(json.dumps(analyse(rows), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
