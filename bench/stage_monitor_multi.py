#!/usr/bin/env python3
"""
=============================================================================
 STAGE MONITOR  --  live view of a benchmark run (multi-agent or single agent)
=============================================================================

Shown full-screen by scripts/benchmark.sh (bench/benchmark.py) in the same
terminal as the run. On its own, it views a tick file another run is writing:

  python bench/stage_monitor_multi.py                    # newest run in results/benchmarks
  python bench/stage_monitor_multi.py --dir results/benchmarks/<test> --episode ep_A01_fcv_seize
  python bench/stage_monitor_multi.py --once             # print one frame and exit

It changes nothing in the run: it reads the tick file the run appends to on
every tick (run_demo.py --live-ticks) and asks each lane's llama-server whether
it is working right now (GET /slots, about once a second; --no-poll: never).

It shows, live:

  * the compute units and what each is doing now: the tick code on the LAPTOP,
    the NPU lane and (multi-agent) the CPU lane on the board;
  * every tick: state, triage, the time of the tick's code path, one cell per
    model job with its run time and its INPUT tokens (the prompt tokens the
    server prefilled, repair call included) and whether its answer was used;
  * for every tick that publishes a ranking: whether the published rank-1
    cause is right (exact case, same look-alike group, or wrong), whether
    belief alone (the code-only ranking) was right, and the shown confidence
    of the published rank-1;
  * running totals: published group top-1 and belief-alone group top-1 so far,
    computed by bench/evaluator.t2_root_cause itself (so they are the numbers
    the summary will report), input and answer tokens, unusable answers.

WHAT IS LIVE AND WHAT IS NOT. A lane's busy / idle comes from the board and is
live. WHICH job it is working on comes from the tick file. In real time the
file says a job was sent at its tick and, at the tick its answer is folded, how
long it ran; "running" names the oldest job sent to that lane with no answer
yet. In lockstep (back to back) a tick's line reaches the file only when all
its model answers are in: cells then show each call's real time (envelope
latency_ms; the scheduler's job times are a simulated clock in that mode).
Single agent: the diagnostician and verifier run one after the other on the
NPU lane; the "code" column is the tick's time minus its model calls.
bev (multi-agent + the bev-decider System One model, lockstep): a third unit,
BEV (bev-decide on port 8082; it reports health only, not busy), a
`decide·bev` cell per tick (call time, input tokens, accepted by the gate or
not), the merge rule's regime (`rule`) and whether the decider's own pick was
right (`dec`), so a row reads in pipeline order: code, diagnosis, decider,
merge rule, verifier, published rank-1.
Board resources (reports/monitor_board_resources.md): a BOARD row with the
chip's hottest CPU and NPU thermal zone and the board's memory in use
(MemTotal - MemAvailable) now, at the first tick and at their peak; each lane's
RSS under its row; and per tick the columns cpu°C npu°C memMB rssMB, from the
board sampler's samples matched to the tick by bench/board_resources.match
(the same rule as the saved <stem>.tick_resources.jsonl). A temperature in
(brackets) had no sample inside its tick: it is the last earlier sample. The
samples come from <stem>.samples.live.jsonl, which benchmark.py writes during
the episode (every 2 s; --no-live-resources: not written). Mock backend: no
board, no numbers.
Laptop times of the tick code are not board times.
=============================================================================
"""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import socket
import statistics
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from bench import board_resources  # noqa: E402

BENCH_DIR = ROOT / "results/benchmarks"        # bench/benchmark.py: one folder per test
COLS = {"multi": ("diag_water", "diag_heat", "verifier", "text_reader"),
        "single": ("diagnostician", "verifier"),
        # bev: the tick's stages in pipeline order -- diagnosis, the System One
        # decider, (merge rule: the `rule` column), verifier, note reader
        "bev": ("diag_water", "diag_heat", "decider", "verifier", "text_reader"),
        # bevideas: the bev-ideas branch's switches (explain, first, verifier, notes, ...):
        # every bev-decide call of the tick in one column
        "bevideas": ("diag_water", "diag_heat", "bev", "verifier", "text_reader")}
LABEL = {"diag_water": "water diagnosis", "diag_heat": "heat diagnosis",
         "verifier": "verifier", "text_reader": "note reader",
         "diagnostician": "diagnosis", "decider": "decider (System One)",
         "bev": "bev ideas (System One)"}
HEAD = {"diag_water": "water·NPU", "diag_heat": "heat·NPU", "verifier": "verify·CPU",
        "text_reader": "notes·CPU", "diagnostician": "diagnose·NPU", "decider": "decide·bev", "bev": "bev·ideas"}
HEAD_SINGLE = {"verifier": "verify·NPU"}
CELL_W = 14
HARD_LIMIT_MS = 200          # CITED: CLAUDE.md, the hard path's limit per tick
TICK_S_AGENT = 30.0          # CITED: configs/base.yaml agent.tick_period_s (evaluator uses 30)
ANSI = {"reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m", "yellow": "\033[33m",
        "green": "\033[32m", "magenta": "\033[35m", "cyan": "\033[36m",
        "teal": "\033[38;5;37m"}   # no red, ever: problems are marked, not alarmed
UNUSED_MARK = "•"            # a call on this tick whose answer was not used (✗ or ~ in its cell)


def _c(text: str, *styles: str) -> str:
    return "".join(ANSI[s] for s in styles) + text + ANSI["reset"] if styles else text


def _paint(text: str, base: tuple, spans: list, colour: bool) -> str:
    """`text` in the `base` style, with [start, end) spans in their own style
    (clipped to the text, which may have been cut to the screen width)."""
    if not colour:
        return text
    seg = lambda t, st: _c(t, *st) if st and t else t
    out, pos = [], 0
    for a, b, st in sorted(spans):
        a, b = max(a, pos), min(b, len(text))
        if a >= b:
            continue
        out += [seg(text[pos:a], base), seg(text[a:b], st)]
        pos = b
    return "".join(out) + seg(text[pos:], base)


def _clock(s: float) -> str:
    s = int(max(0, s))
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def _tok(env: dict) -> tuple[int | None, int | None]:
    """(input, answer) tokens of one envelope: the server's own counts, every
    call of the job (repair included). None when the server did not report."""
    t = env.get("tokens") or {}
    return t.get("prefill"), t.get("decode")


# ===========================================================================
#  Ground truth -> per-tick accuracy
# ===========================================================================
def load_truth(episode_dir: Path) -> dict | None:
    """What a tick's ranking is scored against, read the way the evaluator
    reads it (bench/evaluator.t2_root_cause, data/kb/case_groups.json)."""
    gt_path = Path(episode_dir) / "ground_truth.json"
    if not gt_path.exists():
        return None
    from bench.evaluator import _groups
    gt = json.loads(gt_path.read_text())
    target = gt.get("root_cause_id")
    out = {"gt": gt, "target": target, "family": gt.get("family"),
           "onset": gt.get("fault_onset_t") or 0, "scored": target not in (None, "NONE")}
    if out["scored"]:
        gmap, held, held_ids = _groups()
        out["heldout"] = target in held_ids
        out["gmap"] = gmap
        out["tgroup"] = held.get(target) if out["heldout"] else gmap.get(target, target)
    return out


def _mark(case_ref, truth) -> str:
    """✓ the true case · ≈ its look-alike group · ✗ wrong."""
    if case_ref is None:
        return "✗"
    if case_ref == truth["target"]:
        return "✓"
    tg = truth.get("tgroup")
    return "≈" if tg is not None and truth["gmap"].get(case_ref) == tg else "✗"


def tick_accuracy(d: dict, truth: dict | None) -> dict:
    """Published and belief-alone rank-1 marks and the shown confidence of the
    published rank-1, on the ticks the evaluator scores (fault onset onward,
    a ranking published)."""
    hyp = d.get("hypotheses") or []
    conf = (hyp[0].get("confidence_shown", hyp[0].get("confidence")) if hyp else None)
    out = {"pub": "", "bel": "", "conf": conf, "scored": False}
    if not hyp or truth is None:
        return out
    if not truth["scored"]:
        return out
    if d["tick"] * TICK_S_AGENT < truth["onset"]:
        out["pub"] = out["bel"] = "pre"
        return out
    brk = d.get("belief_ranking") or []
    out.update(scored=True, pub=_mark(hyp[0].get("case_ref"), truth),
               bel=_mark(brk[0].get("case_ref") if brk else None, truth))
    return out


def decider_pick(d: dict) -> str | None:
    """The decider's choice on this tick (the gate's record), or None."""
    for c in (d.get("multi") or {}).get("compact", []):
        if c.get("agent") == "decider" and c.get("ranking"):
            return c.get("choice") or c["ranking"][0]
    return None


def rule_info(d: dict) -> str:
    """The merge rule's regime on this tick (hybrid): clear, tie or weak, with
    '+' when the diagnosticians' picks led the ranking. '' without a record."""
    for c in (d.get("multi") or {}).get("compact", []):
        if c.get("agent") == "rule" and c.get("regime"):
            return c["regime"] + ("+" if c.get("model_led") else "")
    return ""


def running_scores(records: list[dict], truth: dict | None) -> dict | None:
    """The evaluator's own T2 / T5 on the ticks so far."""
    if truth is None or not records:
        return None
    from bench.evaluator import t2_root_cause, t5_false_positives
    run = {"ground_truth": truth["gt"], "assessments": records}
    try:
        return {"t2": t2_root_cause(run), "t5": t5_false_positives(run)}
    except Exception:                       # a monitor never stops a run
        return None


# ===========================================================================
#  The tick file -> rows and jobs
# ===========================================================================
def arch_of(records: list[dict]) -> str:
    """single, multi, or bev (a multi-agent run in which the decider answered)."""
    if not records or "multi" not in records[0]:
        return "single"
    if any(e.get("agent") == "decider" for d in records for e in d.get("envelopes") or []):
        return "bev"
    if any(e.get("agent") == "bev" for d in records
           for e in (d.get("envelopes") or []) + ((d.get("multi") or {}).get("bev_shadow") or [])):
        return "bevideas"
    return "multi"


def is_lockstep(records: list[dict]) -> bool:
    """Real-time ticks always record what they submitted; lockstep ticks never do."""
    return bool(records) and "submitted" not in (records[0].get("multi") or {})


def build(records: list[dict], truth: dict | None = None) -> dict:
    """Rows (one per tick) and jobs (one per model call) from the tick records.
    A job's verdict is read from the gate's own record of its answer:
      ok      the answer was well-formed and used
      empty   well-formed, but it ranked no case the prompt showed
      bad     not the asked format, or the call failed (the tick's code-only
              ranking stands)
      stale   arrived too late, dropped
    and for the note reader: ok (note-fact accepted) or bad (rejected)."""
    arch = arch_of(records)
    rows, jobs, verdict, tokens = [], {}, {}, {}
    for d in records:
        m = d.get("multi") or {}
        hyp = d.get("hypotheses") or []
        envs = d.get("envelopes") or []
        p0 = m.get("p0_ms")
        if arch == "single" and d.get("tick_latency_ms") is not None:
            # the tick's own time minus its model calls (the agent's code path)
            p0 = max(0.0, d["tick_latency_ms"] - sum(float(e.get("latency_ms") or 0)
                                                    for e in envs))
        row = {"tick": d["tick"], "plant": str(d.get("timestamp", ""))[11:19],
               "state": d.get("state", ""), "triage": d.get("triage", ""),
               "p0_ms": p0, "cause": hyp[0]["cause"] if hyp else "",
               "reused": set(), "rule": rule_info(d), "dec": "",
               **{"acc": tick_accuracy(d, truth)}}
        pick = decider_pick(d)
        if pick is not None and row["acc"]["scored"]:
            row["dec"] = _mark(pick, truth)
        rows.append(row)
        if arch == "single":
            jobs.update(_single_jobs(d))
            continue
        _collect_tokens(d, m, tokens)
        if "submitted" not in m:           # lockstep: every job of the tick is done
            jobs.update(_lockstep_jobs(d, m))
            for c in m.get("compact", []):
                if c.get("agent") == "merge":
                    row["reused"] = set(c.get("reused") or [])
            continue
        for j in m.get("submitted", []):
            jobs[j["job"]] = {"id": j["job"], "agent": j["agent"], "side": j.get("side"),
                              "tick": d["tick"], "sent_s": j.get("wall_s"), "lane": None,
                              "start_s": None, "finish_s": None, "verdict": None,
                              "in_tok": None, "out_tok": None}
        for r in m.get("results", []):
            j = jobs.setdefault(r["job_id"], {
                "id": r["job_id"], "agent": r["agent"], "side": None,
                "tick": r["evidence_tick"], "sent_s": None, "verdict": None,
                "in_tok": None, "out_tok": None})
            j.update(lane=r.get("lane"), start_s=r.get("start_s"), finish_s=r.get("finish_s"),
                     queue_ms=r.get("queue_wait_ms"))
            if r.get("stale"):
                j["verdict"] = "stale"
        for t in m.get("text", []):
            j = jobs.get((t.get("result") or {}).get("job_id"))
            if j is not None:
                j["verdict"] = "ok" if (t.get("notefact") or {}).get("status") == "ok" else "bad"
        for c in m.get("compact", []):
            if c.get("agent") == "merge":
                row["reused"] = set(c.get("reused") or [])
            elif c.get("agent") == "diagnostician":
                v = "bad" if "answer" not in c else "empty" if c.get("empty_ranking") else "ok"
                verdict[("diag_" + str(c.get("side")), c["evidence_tick"])] = v
            elif c.get("agent") == "verifier":
                verdict[("verifier", c["evidence_tick"])] = "ok" if "answer" in c else "bad"
            elif c.get("agent") == "decider":
                verdict[("decider", c["evidence_tick"])] = "ok" if c.get("ranking") else "bad"
    for j in jobs.values():
        if j["verdict"] is None:
            j["verdict"] = verdict.get((j["agent"], j["tick"]))
        if j.get("in_tok") is None:
            key = j["id"] if j["agent"] == "text_reader" else (j["agent"], j["tick"])
            j["in_tok"], j["out_tok"] = tokens.get(key, (None, None))
    return {"arch": arch, "rows": rows, "jobs": list(jobs.values())}


def _collect_tokens(d: dict, m: dict, tokens: dict) -> None:
    """Real time: an answer's tokens are in the envelope folded at a LATER tick
    than its job was sent. Keyed so build() can attach them to the job:
    text reader by job id, verifier by evidence tick, a side's diagnosis by
    (side, evidence tick) -- envelopes and the gate's diagnosis records are
    written in the same order (gate.fold_sides), which gives the side."""
    envs = d.get("envelopes") or []
    recs = [c for c in m.get("compact", []) if c.get("agent") == "diagnostician"]
    for env, c in zip([e for e in envs if e.get("agent") == "diagnostician"], recs):
        tokens[("diag_" + str(c.get("side")), c.get("evidence_tick"))] = _tok(env)
    for env in envs:
        if env.get("agent") in ("verifier", "decider"):
            tokens[(env["agent"], env.get("tick"))] = _tok(env)
    for t in m.get("text", []):
        jid = (t.get("result") or {}).get("job_id")
        if jid:
            tokens[jid] = _tok(t.get("envelope") or {})


def _job(tick, agent, side, env, verdict, n) -> tuple[str, dict]:
    run = float(env.get("latency_ms") or 0.0) / 1000
    i, o = _tok(env)
    jid = f"t{tick}-{agent}-{n}"
    return jid, {"id": jid, "agent": agent, "side": side, "tick": tick, "sent_s": None,
                 "lane": env.get("backend"), "start_s": 0.0, "finish_s": run,
                 "queue_ms": None, "verdict": verdict, "in_tok": i, "out_tok": o}


def _lockstep_jobs(d: dict, m: dict) -> dict:
    """A lockstep tick's model calls, with their REAL times: the envelopes of
    the tick (latency_ms), paired in order with the gate's record of each
    answer. The job times in `multi.results` are simulated and not used."""
    out, tick = {}, d["tick"]

    def add(agent, side, env, verdict):
        k, v = _job(tick, agent, side, env, verdict, len(out))
        out[k] = v

    envs = d.get("envelopes") or []
    for kind in ("diagnostician", "verifier"):
        recs = [c for c in m.get("compact", []) if c.get("agent") == kind]
        for env, c in zip([e for e in envs if e.get("agent") == kind], recs):
            used = "answer" in c and env.get("status") == "ok"
            if kind == "verifier":
                add("verifier", None, env, "ok" if used else "bad")
            else:
                add("diag_" + str(c.get("side")), c.get("side"), env,
                    "bad" if not used else "empty" if c.get("empty_ranking") else "ok")
    queues = {"on": [e for e in envs if e.get("agent") == "bev"],
              "shadow": [e for e in (m.get("bev_shadow") or []) if e.get("agent") == "bev"]}
    for c in m.get("compact", []):
        if c.get("agent") != "bev" or "status" not in c:   # clear_skip records make no call
            continue
        q = queues["shadow" if c.get("mode") == "shadow" else "on"]
        if q:
            add("bev", c.get("idea"), q.pop(0), "ok" if c.get("answers") is not None else "bad")
    recs = [c for c in m.get("compact", []) if c.get("agent") == "decider"]
    for env, c in zip([e for e in envs if e.get("agent") == "decider"], recs):
        # used = the gate accepted it (every offered case has a probability)
        add("decider", None, env, "ok" if c.get("ranking") and env.get("status") == "ok" else "bad")
    for t in m.get("text", []):
        add("text_reader", None, t.get("envelope") or {},
            "ok" if (t.get("notefact") or {}).get("status") == "ok" else "bad")
    return out


def _single_jobs(d: dict) -> dict:
    """Single agent: one diagnostician and (sometimes) one verifier call per
    tick, both on the NPU lane, each used when its status is ok."""
    out = {}
    for env in d.get("envelopes") or []:
        agent = env.get("agent")
        if agent in ("diagnostician", "verifier"):
            k, v = _job(d["tick"], agent, None, env,
                        "ok" if env.get("status") == "ok" else "bad", len(out))
            out[k] = v
    return out


def lane_of(job: dict, placement: dict) -> str | None:
    return job.get("lane") or placement.get(job["agent"])


def lane_now(lane: str, jobs: list[dict], placement: dict, busy: bool | None,
             now_s: float, running_tick: int | None = None) -> tuple[str, bool]:
    """What a lane is doing: (text, working). `busy` is the board's own answer
    (True / False), or None when it was not asked or did not answer."""
    out = sorted((j for j in jobs if j.get("finish_s") is None
                  and lane_of(j, placement) == lane and j.get("sent_s") is not None),
                 key=lambda j: j["sent_s"])
    if not out:
        if busy and running_tick is not None:    # lockstep: the tick is not in the file yet
            return f"tick {running_tick:<4} working (the job is named when the tick completes)", True
        return ("working (job not in the tick file yet)", True) if busy else ("idle", False)
    j = out[0]
    what = f"tick {j['tick']:<4} {LABEL.get(j['agent'], j['agent'])}"
    more = f"  (+{len(out) - 1} waiting)" if len(out) > 1 else ""
    if busy is False:
        return f"idle · {what}: answered, folded at the next tick", False
    ago = f"sent {max(0.0, now_s - j['sent_s']):.1f} s ago"
    if busy is None:
        return f"{what}  {ago}, answer not folded yet (lane not asked){more}", True
    return f"{what}  running, {ago}{more}", True


MARK = {"ok": "✓", "empty": "∅", "bad": "✗", "stale": "~", None: ""}


def cell(row: dict, agent: str, jobs: list[dict], now_s: float,
         lane_busy: bool | None = None) -> str:
    """`lane_busy`: the board's answer for this agent's lane (None: not asked).
    A finished job reads `<run time>s <input tokens>t<mark>`."""
    mine = [j for j in jobs if j["agent"] == agent and j["tick"] == row["tick"]]
    if not mine:
        if agent.startswith("diag_") and agent[5:] in row["reused"]:
            return "reuse"
        return "—" if row["triage"] == "QUIET" else "·"
    running = [j for j in mine if j.get("finish_s") is None]
    if running and lane_busy is False:
        return "answered"                  # the lane is idle: folded at the next tick
    if running:
        sent = min((j["sent_s"] for j in running if j.get("sent_s") is not None), default=now_s)
        return f"▶{max(0.0, now_s - sent):.0f}s"
    if agent == "bev":
        tot = sum(j["finish_s"] - j["start_s"] for j in mine)
        bad = sum(j["verdict"] in ("bad", "stale") for j in mine)
        return f"{tot:.1f}s ×{len(mine)}" + ("✓" if not bad else f"✗{bad}")
    run = max(j["finish_s"] - j["start_s"] for j in mine)
    toks = [j.get("in_tok") for j in mine]
    tok = f" {sum(t for t in toks if t)}t" if any(toks) else ""
    return f"{run:.1f}s{tok}" + "".join(MARK.get(j["verdict"], "") for j in mine)


def _acc_cells(row: dict) -> tuple[str, str, str]:
    a = row["acc"]
    conf = "" if a["conf"] is None else f"{a['conf']:.2f}"
    return a["pub"], a["bel"], conf


# ===========================================================================
#  The screen
# ===========================================================================
RES_HEAD = ("cpu°C", "npu°C", "memMB", "rssMB")
RES_W = (6, 6, 6, 6)


def res_cells(rec: dict | None) -> tuple[tuple[str, ...], bool]:
    """A tick's resource cells (cpu°C, npu°C, board memory in use MB, the lanes'
    RSS summed MB) and whether its temperatures were carried from an earlier
    sample (shown in brackets). '–' where there is no number."""
    if not rec:
        return ("–",) * 4, False
    carried = not rec.get("own") and rec.get("age_s") is not None

    def temp(v):
        if v is None:
            return "–"
        return f"({v:.1f})" if carried else f"{v:.1f}"
    mem = rec.get("mem_used_mb")
    rss = [v for v in (rec.get("rss_mb") or {}).values() if isinstance(v, (int, float))]
    return (temp(rec.get("cpu_c")), temp(rec.get("npu_c")),
            "–" if mem is None else f"{mem:.0f}", f"{sum(rss):.0f}" if rss else "–"), carried


def _row_text(arch: str, tick: str, mark: str, plant: str, state: str, triage: str, code: str,
              cells: list[str], rule: str, pub: str, bel: str, dec: str, conf: str,
              cause: str, res: tuple = RES_HEAD) -> tuple[str, list]:
    """One tick-table line and the [start, end) spans of the bev columns
    (the decider's cell and the `dec` mark), for highlighting. `res`: the four
    resource cells, between conf and the cause."""
    agents = COLS[arch]
    line = f"{tick:>5}{mark} {plant:<8}  {state:<13} {triage:<11} {code:>6}  "
    spans = []
    for i, (a, x) in enumerate(zip(agents, cells)):
        if i:
            line += " "
        if a in ("decider", "bev"):
            spans.append((len(line), len(line) + CELL_W))
        line += f"{x:>{CELL_W}}"
    bev = arch == "bev"
    line += (f"  {rule:<6}" if bev else "") + f"  {pub:>3} {bel:>3}"
    if bev:
        line += " "
        spans.append((len(line), len(line) + 3))
        line += f"{dec:>3}"
    line += f" {conf:>4} "
    line += "".join(f" {x:>{w}}" for x, w in zip(res, RES_W))
    return line + f"  {cause}", spans


def header(arch: str) -> str:
    heads = [HEAD_SINGLE.get(a, HEAD[a]) if arch == "single" else HEAD[a] for a in COLS[arch]]
    return _row_text(arch, "tick", " ", "plant", "state", "triage", "code", heads, "rule",
                     "pub", "bel", "dec", "conf", "top cause")[0]


def _score_line(model: dict, scores: dict | None, truth: dict | None) -> str | None:
    if scores is None or truth is None:
        return None
    t2, t5 = scores["t2"], scores["t5"]
    if t5.get("applicable"):
        return (f"no-fault episode · ticks not NORMAL so far {t5['fp_ticks']} "
                f"({t5['fp_per_hour']}/h; target <= 2/h)")
    if not t2.get("applicable"):
        return "no library case for this episode's fault: rank-1 is not scored"
    if not t2["n_scored"]:
        return (f"true cause {t2['target']} (group {t2['true_group']}) · nothing scored yet "
                f"(scoring starts at fault onset, plant time {truth['onset']:.0f} s)")
    confs = [r["acc"]["conf"] for r in model["rows"] if r["acc"]["scored"]
             and r["acc"]["conf"] is not None]
    held = " (held-out case: exact top-1 not applicable)" if t2["heldout"] else \
        f" · exact top-1 {t2['top1']:.2f}"
    decs = [r["dec"] for r in model["rows"] if r.get("dec")]
    return (f"true cause {t2['target']} · scored ticks {t2['n_scored']} · published group top-1 "
            f"{t2['group_top1']:.2f} · belief alone {t2['belief_group']:.2f}{held}"
            + (f" · mean shown confidence {statistics.mean(confs):.2f}" if confs else "")
            + (f" · decider's pick right {sum(x in ('✓', '≈') for x in decs)}/{len(decs)}"
               if decs else ""))


def _fmt_span(v: dict | None, unit: str, nd: int = 1) -> str:
    if not v:
        return "–"
    return f"first tick {v['start']:.{nd}f}, peak {v['peak']:.{nd}f}{unit}"


def board_lines(res: dict, rows: list[dict], c, finished: bool = False) -> list[str]:
    """The BOARD unit row (temperatures and memory now) and its dim line (first
    tick and peak over the ticks so far). `res`: meta["res"] (Screen.res_meta)."""
    state = res.get("state")
    label = f" {'BOARD chip temperature and memory':<46} "
    if state == "mock":
        return [label + c("no board on this backend: no temperatures or memory", "dim")]
    if state == "off":
        return [label + c("live feed off (--no-live-resources): saved per tick after "
                          "the episode", "dim")]
    if state == "error":
        return [label + c("board sampler did not start (see the summary's meta.resources)", "dim")]
    samples = res.get("samples") or []
    if not samples:
        why = ("waiting for the first board sample" if state == "live" else
               "no live samples file next to the tick file (written by "
               "scripts/benchmark.sh during a board episode)")
        return [label + c(why, "dim")]
    last = samples[-1]
    now = []
    for name, k in (("CPU", "cpu_c"), ("NPU", "npu_c")):
        if last.get(k) is not None:
            now.append(f"{name} {last[k]:.1f} °C")
    if last.get("mem_used_mb") is not None:
        now.append(f"memory in use {last['mem_used_mb']:,.0f} / {last['mem_total_mb']:,.0f} MB")
    age = res.get("now_t", time.time()) - last["t"] if last.get("t") is not None else None
    if age is not None and not finished:
        now.append(f"sample {age:.1f} s ago")
    out = [label + " · ".join(now)]
    recs = [res["by_tick"][r["tick"]] for r in rows if r["tick"] in (res.get("by_tick") or {})]
    sm = board_resources.summary(recs, samples) if recs else None
    if sm:
        mem = sm.get("mem_used_mb")
        bits = [f"CPU °C {_fmt_span(sm.get('cpu_c'), '')}", f"NPU °C {_fmt_span(sm.get('npu_c'), '')}"]
        if mem:
            bits.append(f"memory MB {_fmt_span(mem, '', 0)}")
        if sm.get("sample_period_s") is not None:
            bits.append(f"a sample every {sm['sample_period_s']:.1f} s")
        bits.append(f"ticks with their own sample {sm['ticks_with_own_sample']}/{sm['n_ticks']}")
        out.append(c("   " + " · ".join(bits), "dim"))
    return out


def lane_rss_line(lane: str, res: dict) -> str | None:
    """'   memory: RSS now (first tick, peak, change)' of one lane's server."""
    samples = res.get("samples") or []
    now = next((s["rss_mb"][lane] for s in reversed(samples) if lane in (s.get("rss_mb") or {})),
               None)
    if now is None:
        return None
    recs = [r for r in (res.get("by_tick") or {}).values() if lane in (r.get("rss_mb") or {})]
    if not recs:
        return f"   memory: RSS {now:,.0f} MB"
    first = recs[0]["rss_mb"][lane]
    peak = max(r["rss_mb"][lane] for r in recs)
    return (f"   memory: RSS {now:,.0f} MB (first tick {first:,.0f}, peak {peak:,.0f}, "
            f"change {now - first:+,.0f})")


def render(model: dict, meta: dict, slots: dict, now_s: float,
           size: tuple[int, int], colour: bool = True, scores: dict | None = None,
           truth: dict | None = None, top: list[str] | None = None) -> list[str]:
    """`top`: lines a runner puts above the monitor (test, episode i of n)."""
    cols, lines = size
    c = _c if colour else (lambda text, *styles: text)
    arch = model.get("arch", "multi")
    agents = COLS[arch]
    rows, jobs, placement = model["rows"], model["jobs"], meta["placement"]
    done = [j for j in jobs if j.get("finish_s") is not None]
    out = [c(line[:cols - 1], "cyan") for line in (top or [])]
    who = {"multi": "multi-agent", "single": "single agent",
           "bev": "multi-agent + bev-decider (System One)",
           "bevideas": "multi-agent + bev ideas (System One)"}[arch]
    out.append(c(f"FieldMind stage monitor, {who}   {meta['episode']}   "
                 f"{'FINISHED' if meta.get('finished') else 'elapsed ' + _clock(now_s)}", "bold"))
    last = rows[-1]["tick"] if rows else "-"
    lock = arch == "single" or bool(meta.get("lockstep"))
    nxt = rows[-1]["tick"] + 1 if rows and not meta.get("finished") else None
    pace = ("BACK TO BACK (lockstep): a tick waits for its answers, the next starts at once"
            if lock else f"real time · tick period {meta['tick_s']:g} s")
    tin = sum(j.get("in_tok") or 0 for j in done)
    tout = sum(j.get("out_tok") or 0 for j in done)
    out.append(f"{pace} · tick {last} of {meta.get('last_tick', '?')} · model calls "
               f"answered {len(done)}" + ("" if lock else f" · still out {len(jobs) - len(done)}")
               + f" · tokens in {tin:,} / out {tout:,}")
    stats = []
    for a in agents:
        mine = [j for j in done if j["agent"] == a]
        if mine:
            med = statistics.median(j["finish_s"] - j["start_s"] for j in mine)
            ins = [j["in_tok"] for j in mine if j.get("in_tok")]
            bad = sum(j["verdict"] in ("bad", "stale") for j in mine)
            stats.append(f"{LABEL[a]} {len(mine)} (median {med:.1f} s"
                         + (f", {statistics.median(ins):.0f} tokens in" if ins else "")
                         + f", {bad} not usable)")
    if stats:
        out.append(c(" · ".join(stats), "dim"))
    score = _score_line(model, scores, truth)
    if score:
        out.append(c(score, "green"))
    out.append("")

    # ---- the compute units -------------------------------------------------
    out.append(f" {'UNIT':<46} NOW")
    p0 = rows[-1]["p0_ms"] if rows else None
    worst = max((r["p0_ms"] for r in rows if r["p0_ms"] is not None), default=None)
    wait = meta["tick_s"] - (now_s % meta["tick_s"])
    code = ("waiting for the first tick" if p0 is None else
            f"tick {last:<4} code path took {p0:.0f} ms (worst {worst:.0f}, limit "
            f"{HARD_LIMIT_MS}) · "
            + (f"tick {nxt} running for {meta.get('since_last_s', 0):.0f} s" if lock
               else f"next tick in {wait:.0f} s"))
    if meta.get("finished"):
        code = "episode finished"
    over = bool(worst and worst > HARD_LIMIT_MS)
    if over and not meta.get("finished"):
        code += " · OVER the limit on some tick"
    out.append(f" {('CODE  ' + meta['host'])[:46]:<46} " + c(code, *(("bold",) if over else ())))
    res = meta.get("res") or {}
    out += board_lines(res, rows, c, finished=bool(meta.get("finished")))
    for lane in meta.get("lanes", ("npu", "cpu")):
        text, working = lane_now(lane, jobs, placement, slots.get(lane), now_s,
                                 nxt if lock else None)
        unit = f"{lane.upper():<5} board · {meta['models'].get(lane, '?')}"
        if lane == "bev":
            # bev-decide reports health only, not whether it is busy
            up = (meta.get("health") or {}).get("bev")
            text = ("up (health ok) · one forward pass per decision, no decode" if up else
                    "NOT ANSWERING /health" if up is False else "health not asked")
            working = False
        elif slots.get(lane) is None and meta.get("poll") and not meta.get("finished"):
            text += "   [lane did not answer]"
        if lane == "bev":
            out.append(c(f" {unit[:46]:<46} ", "teal", "bold") + c(text, "teal"))
        else:
            out.append(f" {unit[:46]:<46} "
                       + c(text, *(("magenta", "bold") if working else ("dim",))))
        rss = lane_rss_line(lane, res)
        if rss:
            out.append(c(rss, "dim"))
        mine = [j for j in done if lane_of(j, placement) == lane]
        if mine:
            j = max(mine, key=lambda j: (j["tick"], j["finish_s"]))
            queue = ("" if j.get("queue_ms") is None
                     else f", waited {j['queue_ms']:.0f} ms in the queue")
            tok = ("" if j.get("in_tok") is None
                   else f", {j['in_tok']} tokens in / {j.get('out_tok')} out")
            out.append(c(f"   last answer: tick {j['tick']} {LABEL.get(j['agent'], j['agent'])}, "
                         f"ran {j['finish_s'] - j['start_s']:.1f} s{tok}{queue}"
                         f"{', ' + j['verdict'] if j['verdict'] else ''}", "dim"))
    out.append("")

    # ---- tick list ---------------------------------------------------------
    head, hspans = _row_text(arch, "tick", " ", "plant", "state", "triage", "code",
                             [HEAD_SINGLE.get(a, HEAD[a]) if arch == "single" else HEAD[a]
                              for a in agents], "rule", "pub", "bel", "dec", "conf", "top cause")
    rmap = res.get("by_tick") or {}
    out.append(_paint(head[:cols - 1], ("bold",), [(a, b, ("teal", "bold")) for a, b in hspans],
                      colour))
    body = []
    for r in rows:
        cells = [cell(r, a, jobs, now_s, slots.get(placement.get(a))) for a in agents]
        pub, bel, conf = _acc_cells(r)
        code_ms = "" if r["p0_ms"] is None else f"{r['p0_ms']:.0f}ms"
        unused = any("✗" in x or "~" in x for x in cells)
        rc, carried = res_cells(rmap.get(r["tick"]))
        line, spans = _row_text(arch, r["tick"], UNUSED_MARK if unused else " ", r["plant"],
                                r["state"], r["triage"], code_ms, cells, r.get("rule", ""),
                                pub, bel, r.get("dec", ""), conf, r["cause"], rc)
        style = (("yellow", "bold") if any(x.startswith("▶") or x == "answered" for x in cells)
                 else ("dim",) if r["triage"] == "QUIET" else ())
        teal = ("teal",) + (("dim",) if "dim" in style else ())
        spans = [(a, b, teal) for a, b in spans] + ([(5, 6, ("dim",))] if unused else [])
        if carried:                                  # the two temperature cells
            a = len(line) - len(r["cause"]) - 2 - sum(w + 1 for w in RES_W)
            spans.append((a, a + 2 * (RES_W[0] + 1), ("dim",)))
        body.append((line[:cols - 1], style, spans))
    room = max(3, lines - len(out) - 3)
    if len(body) > room:
        body = [(f"  … {len(body) - room + 1} earlier ticks (all in the tick file)", ("dim",), [])] \
            + body[-(room - 1):]
    out += [_paint(line, style, spans, colour) for line, style, spans in body]
    out.append(c(("cells: ▶ running · answered = waits for the next tick · 2.5s 712t = call time "
                  "and input tokens · ✓ used · ∅ ranked no shown case · ✗ wrong format or failed · "
                  f"~ stale · reuse · · not asked · — quiet   {UNUSED_MARK} after the tick: a call's "
                  "answer was not used   pub/bel: rank-1 published / belief "
                  "alone ✓ true case ≈ its group ✗ wrong pre before onset   conf: shown "
                  "confidence of rank-1")[:cols - 1], "dim"))
    out.append(c(("cpu°C npu°C: hottest CPU / NPU thermal zone in the tick, (in brackets) = no "
                  "sample inside the tick, the last earlier one · memMB: board memory in use "
                  "(MemTotal - MemAvailable, board-wide) · rssMB: the model "
                  "servers' RSS summed · – none (no board, or no sample yet)")[:cols - 1], "dim"))
    if arch == "bevideas":
        out.append(c(("bev·ideas: every bev-decide call of the tick (explain, first, verifier, notes, "
                      "actions, unknown; shadow calls included): total time ×calls, ✓ all accepted, "
                      "✗n failed or refused")[:cols - 1], "teal"))
    if arch == "bev":
        out.append(c(("decide·bev: the System One decider's call (one forward pass, 0 answer tokens) "
                      "✓ accepted ✗ failed or refused by the gate   rule: the merge rule's regime "
                      "(hybrid) clear / tie / weak, + = the diagnosticians' picks led   dec: the "
                      "decider's own pick ✓ ≈ ✗")[:cols - 1], "teal"))
    return out


# ===========================================================================
#  Reading the run
# ===========================================================================
class Tail:
    """The complete lines of a growing JSONL file, read incrementally."""

    def __init__(self, path: Path):
        self.path, self.pos, self.records = path, 0, []

    def poll(self) -> None:
        if not self.path.exists():
            return
        with self.path.open("rb") as f:
            f.seek(self.pos)
            data = f.read()
        end = data.rfind(b"\n") + 1            # a half-written last line waits
        for line in data[:end].splitlines():
            if line.strip():
                self.records.append(json.loads(line))
        self.pos += end


class SlotPoller(threading.Thread):
    """Asks each lane's llama-server whether its slot is processing."""

    def __init__(self, urls: dict, period_s: float, health_only=()):
        super().__init__(daemon=True, name="slot-poller")
        self.urls, self.period_s, self.busy = urls, period_s, {k: None for k in urls}
        self.health_only = set(health_only)     # lanes asked GET /health only (bev-decide)
        self.up = {k: None for k in self.health_only}

    def run(self) -> None:
        while True:
            for lane, url in self.urls.items():
                if lane in self.health_only:
                    try:
                        with urllib.request.urlopen(url.rstrip("/") + "/health", timeout=1.0) as r:
                            self.up[lane] = json.load(r).get("status") == "ok"
                    except Exception:
                        self.up[lane] = False
                    continue
                try:
                    with urllib.request.urlopen(url.rstrip("/") + "/slots", timeout=1.0) as r:
                        self.busy[lane] = any(s.get("is_processing") for s in json.load(r))
                except Exception:
                    self.busy[lane] = None
            time.sleep(self.period_s)


# breadth assets (B1, B2): folders searched, in order, for an episode that is not dev_*/ep_*
OTHER_EPISODE_DIRS = ("data/episodes_cranfield_dev", "data/episodes_cranfield",
                      "data/episodes_tep_board", "data/episodes_tep_dev", "data/episodes_tep")


def episode_dir(ep: str) -> Path:
    """dev_* episodes live in data/episodes_dev, the reporting ones in data/episodes;
    Cranfield (cf_*) and TEP (tep_*) episodes in their own folders."""
    if ep.startswith(("cf_", "tep_")):
        for d in OTHER_EPISODE_DIRS:
            if (ROOT / d / ep).exists():
                return ROOT / d / ep
        return ROOT / OTHER_EPISODE_DIRS[0] / ep          # not found: a path that does not exist
    return ROOT / ("data/episodes_dev" if ep.startswith("dev_") else "data/episodes") / ep


class Screen:
    """One monitor over one tick file at a time; `frame` renders it."""

    def __init__(self, cfg: dict, arch: str, tick_s: float, poller: SlotPoller | None,
                 lockstep: bool | None = None):
        self.cfg, self.arch, self.tick_s, self.poller = cfg, arch, tick_s, poller
        self.lockstep = lockstep
        self.tail: Tail | None = None
        self.stail: Tail | None = None       # the live board samples (<stem>.samples.live.jsonl)
        self.res_state: str | None = None    # live / off / mock / error; None: viewer on its own
        self.episode = ""
        self.truth = None
        lanes = cfg["multi"]["lanes"]
        self.models = {k: str(v.get("model_file", "?")).split("-Q4_0")[0].replace(".gguf", "")
                       for k, v in lanes.items()}
        if arch == "single":
            mf = cfg["llm"].get("llamaserver", {}).get("model_file") or lanes["npu"].get("model_file")
            self.models = {"npu": str(mf).split("-Q4_0")[0]}

    def follow(self, path: Path, episode: str, samples: Path | None = None,
               res: str | None = None) -> None:
        """`samples`: the live board samples file (default: <stem>.samples.live.jsonl
        next to the tick file); `res`: the runner's word on it (live / off / mock / error)."""
        if samples is None:
            samples = path.with_name(path.name[:-len(".ticks.jsonl")] + ".samples.live.jsonl")
        self.res_state = res
        if self.tail is None or self.tail.path != path:
            self.tail = Tail(path)
            self.stail = Tail(samples)
            self.episode = episode
            self.truth = load_truth(episode_dir(episode))

    def res_meta(self, recs: list[dict]) -> dict:
        """Board samples so far, matched to the ticks so far."""
        samples = []
        if self.stail is not None:
            self.stail.poll()
            samples = self.stail.records
        state = self.res_state or ("live" if samples else None)
        by_tick = ({r["tick"]: r for r in board_resources.match(recs, samples)}
                   if samples else {})
        return {"state": state, "samples": samples, "by_tick": by_tick, "now_t": time.time()}

    def frame(self, size, colour: bool, top: list[str] | None = None,
              finished: bool = False) -> list[str]:
        p = self.parts(finished)
        return render(p["model"], p["meta"], p["slots"], p["now_s"], size, colour=colour,
                      scores=p["scores"], truth=self.truth, top=top)

    def parts(self, finished: bool = False) -> dict:
        """Everything a frame is drawn from (the terminal here, the phone page in
        bench/live_display.py): model, meta, slots, now_s, scores, records."""
        tail = self.tail
        tail.poll()
        recs = tail.records
        n = len(recs)
        arch = arch_of(recs) if recs else self.arch
        if self.arch in ("bev", "bevideas") and arch == "multi":
            arch = self.arch             # bev has not answered yet this episode
        lock = self.lockstep if self.lockstep is not None else (arch == "single" or is_lockstep(recs))
        since = 0.0 if finished or not n or not tail.path.exists() else \
            time.time() - tail.path.stat().st_mtime
        if lock:
            # back to back: the ticks' own real times, plus the tick now running
            now_s = sum(r.get("tick_latency_ms") or 0.0 for r in recs) / 1000 + since
        else:
            # the run's own clock: tick i of the file is due at i * tick_s
            now_s = max(0, n - 1) * self.tick_s + since
        placement = (self.cfg["multi"]["fixed_placement"] if arch != "single"
                     else {"diagnostician": "npu", "verifier": "npu"})
        meta = {"episode": self.episode, "tick_s": self.tick_s, "finished": finished,
                "lockstep": lock, "since_last_s": since,
                "host": f"laptop {socket.gethostname()} ({platform.machine()})",
                "placement": placement, "poll": self.poller is not None,
                "lanes": {"multi": ("npu", "cpu"), "bev": ("npu", "cpu", "bev"),
                          "bevideas": ("npu", "cpu", "bev"), "single": ("npu",)}[arch],
                "models": self.models,
                "health": dict(getattr(self.poller, "up", {}) or {}) if self.poller else {},
                "res": self.res_meta(recs)}
        if self.truth:
            dur = self.truth["gt"]["duration_min"] * 60
            meta["last_tick"] = int(dur // self.cfg["agent"]["tick_period_s"]) - 1
        slots = dict(self.poller.busy) if self.poller is not None and not finished else {}
        model = build(recs, self.truth)
        model["arch"] = arch
        return {"model": model, "meta": meta, "slots": slots, "now_s": now_s,
                "scores": running_scores(recs, self.truth), "records": recs}


def newest(run_dir: Path | None) -> Path | None:
    """The live tick file written to last, in `run_dir` or anywhere under
    results/benchmarks."""
    found = run_dir.glob("*.ticks.jsonl") if run_dir else BENCH_DIR.glob("*/*.ticks.jsonl")
    files = [p for p in found if ".interrupted-" not in p.name]
    return max(files, key=lambda p: p.stat().st_mtime, default=None)


def episode_of(path: Path) -> str:
    """<ep>_<arch>[_rN].ticks.jsonl -> <ep>."""
    stem = path.name[:-len(".ticks.jsonl")]
    for arch in ("_multi", "_single", "_bev"):
        if arch in stem:
            return stem[:stem.rindex(arch)]
    return stem


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dir", default=None, help="a test folder (default: newest under results/benchmarks)")
    ap.add_argument("--episode", default=None, help="default: the newest tick file")
    ap.add_argument("--config", default=str(ROOT / "configs/base.yaml"))
    ap.add_argument("--overlay", default=None,
                    help="default: configs/bev3.yaml for a *_bev tick file, else configs/fast.yaml")
    ap.add_argument("--tick-s", type=float, default=30.0, help="the run's --tick-s")
    ap.add_argument("--refresh", type=float, default=0.5, help="screen refresh, seconds")
    ap.add_argument("--no-poll", action="store_true",
                    help="do not ask the lanes whether they are busy")
    ap.add_argument("--once", action="store_true", help="print one frame and exit")
    args = ap.parse_args()

    from run_demo import load_config
    run_dir = Path(args.dir) if args.dir else None

    def pick() -> Path | None:
        if args.episode:
            found = [p for d in ([run_dir] if run_dir else BENCH_DIR.glob("*"))
                     for p in Path(d).glob(f"{args.episode}_*.ticks.jsonl")]
            return max(found, key=lambda p: p.stat().st_mtime, default=None)
        return newest(run_dir)

    path = pick()
    if path is None:
        print(f"no live tick file in {run_dir or BENCH_DIR} yet: start a run first "
              f"(scripts/benchmark.sh)", file=sys.stderr)
        return 2
    arch = "bev" if "_bev" in path.name else "multi"
    overlay = args.overlay or str(ROOT / ("configs/bev3.yaml" if arch == "bev" else "configs/fast.yaml"))
    cfg = load_config(args.config, None, overlay)
    poller = None
    if not args.no_poll:
        lanes = cfg["multi"]["lanes"]
        poller = SlotPoller({k: v["url"] for k, v in lanes.items()}, 1.0,
                            health_only=[k for k, v in lanes.items() if v.get("kind") == "decider"])
        poller.start()
        time.sleep(0.3 if args.once else 0.0)
    screen = Screen(cfg, arch, args.tick_s, poller)
    screen.follow(path, episode_of(path))
    if args.once or not sys.stdout.isatty():
        print("\n".join(screen.frame(shutil.get_terminal_size((160, 45)), sys.stdout.isatty())))
        return 0
    term = sys.stdout
    term.write("\033[?1049h\033[?25l")                 # alternate screen, hide cursor
    try:
        while True:
            now = pick()
            if now is not None:
                screen.follow(now, episode_of(now))   # the run moved to the next episode
            lines = screen.frame(shutil.get_terminal_size((160, 45)), True)
            term.write("\033[H" + "".join(l + "\033[K\n" for l in lines) + "\033[J")
            term.flush()
            time.sleep(args.refresh)
    except KeyboardInterrupt:
        return 0
    finally:
        term.write("\033[?25h\033[?1049l")
        term.flush()


if __name__ == "__main__":
    raise SystemExit(main())
