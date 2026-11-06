#!/usr/bin/env python3
"""Board resources per tick: board samples (bench/board_sampler.series) matched
to the ticks of an episode run. One rule, used by the live monitor
(bench/stage_monitor_multi.py), the saved <stem>.tick_resources.jsonl
(bench/benchmark.py) and bench/episode_stats.py, so they cannot disagree.

A tick's window is (previous tick's publish time, its own publish time], laptop
clock (the tick file's `wall_t`); the first tick's window starts at its publish
time minus its own run time. Windows tile the run, so every sample belongs to
exactly one tick.

  cpu_c, npu_c   the hottest sample inside the window. A tick with no sample of
                 its own shows the last earlier sample, marked `own: false` with
                 its `age_s` (the board samples about once a second; a lockstep
                 tick can be shorter). Never interpolated, never estimated.
  mem_used_mb    board memory in use (MemTotal - MemAvailable) and each lane's
  rss_mb         RSS, from the last sample at or before the tick's end.
  None           no sample at or before the tick, or no clock link.

Host-side tool; imports nothing from fieldmind/.
"""

from __future__ import annotations

import bisect
import json
import statistics
from pathlib import Path

FIELDS = ("cpu_c", "npu_c")


def _num(xs):
    return [x for x in xs if isinstance(x, (int, float))]


def match(ticks: list[dict], samples: list[dict]) -> list[dict]:
    """One record per tick (ticks in file order; each needs `tick`, `wall_t`
    and `tick_latency_ms`). `samples`: series() records with laptop time `t`."""
    smp = sorted((s for s in samples if s.get("t") is not None), key=lambda s: s["t"])
    ts = [s["t"] for s in smp]
    out, prev = [], None
    for d in ticks:
        t1 = d.get("wall_t")
        rec = {"tick": d.get("tick"), "t0": None, "t1": t1, "n_samples": 0, "own": False,
               "age_s": None, "cpu_c": None, "npu_c": None, "mem_used_mb": None,
               "mem_total_mb": None, "rss_mb": {}}
        if t1 is None:
            out.append(rec)
            continue
        if prev is None:
            t0 = t1 - float(d.get("tick_latency_ms") or 0.0) / 1000
            lo = bisect.bisect_left(ts, t0)            # first window: closed at the start
        else:
            t0 = prev
            lo = bisect.bisect_right(ts, t0)
        hi = bisect.bisect_right(ts, t1)               # samples with t <= t1
        prev = t1
        rec["t0"] = round(t0, 3)
        own = smp[lo:hi]
        last = smp[hi - 1] if hi else None
        if own:
            rec.update(n_samples=len(own), own=True)
            for k in FIELDS:
                v = _num(s.get(k) for s in own)
                rec[k] = max(v) if v else None
        elif last is not None:
            for k in FIELDS:
                rec[k] = last.get(k)
        if last is not None:
            rec["age_s"] = round(t1 - last["t"], 3)
            rec.update(mem_used_mb=last.get("mem_used_mb"), mem_total_mb=last.get("mem_total_mb"),
                       rss_mb=dict(last.get("rss_mb") or {}))
        out.append(rec)
    return out


def _span(vals: list) -> dict | None:
    v = _num(vals)
    if not v:
        return None
    return {"start": v[0], "peak": max(v), "end": v[-1]}


def summary(rows: list[dict], samples: list[dict] | None = None) -> dict:
    """Per-episode numbers from the per-tick records: start / peak / end of each
    temperature and memory figure over the ticks, each lane's RSS growth (end -
    start), how many ticks had a sample of their own, and the measured sample
    period (median gap between samples)."""
    lanes = sorted({k for r in rows for k in r.get("rss_mb") or {}})
    rss = {}
    for lane in lanes:
        s = _span([(r.get("rss_mb") or {}).get(lane) for r in rows])
        if s:
            s["growth"] = round(s["end"] - s["start"], 1)
            rss[lane] = s
    ts = sorted(s["t"] for s in (samples or []) if s.get("t") is not None)
    gaps = [b - a for a, b in zip(ts, ts[1:])]
    totals = _num(r.get("mem_total_mb") for r in rows)
    mem = _span([r.get("mem_used_mb") for r in rows])
    if mem and totals:
        mem["total"] = totals[-1]
    return {"n_ticks": len(rows), "ticks_with_own_sample": sum(bool(r.get("own")) for r in rows),
            "ticks_with_no_sample": sum(r.get("age_s") is None for r in rows),
            "sample_period_s": round(statistics.median(gaps), 2) if gaps else None,
            "cpu_c": _span([r.get("cpu_c") for r in rows]),
            "npu_c": _span([r.get("npu_c") for r in rows]),
            "mem_used_mb": mem, "rss_mb": rss or None}


def read_jsonl(path: Path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:            # a half-written last line
                pass
    return out


def write_jsonl(path: Path, rows: list[dict]) -> None:
    Path(path).write_text("".join(json.dumps(r) + "\n" for r in rows))
