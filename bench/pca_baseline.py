#!/usr/bin/env python3
"""
PCA fault-detection baseline (Hotelling's T² and SPE) on TEP and Cranfield, scored by
the evaluator's own detection functions on the ticks FieldMind was scored on
(reports/pca_baseline.md; settings pre-registered there). Host only: numpy, scipy.

    .venv/bin/python -m bench.pca_baseline [--plants tep,cranfield] [--fieldmind DIR]

Fit on normal data only (TEP fault-free training runs; Cranfield T1-T3), standardise,
keep the smallest k explaining >= 90% of the variance, 99% limits (T²: F distribution;
SPE: Jackson-Mudholkar). A sample alarms when T² or SPE is over its limit. A tick alarms
(primary) when the last sample of its window [k·tick, (k+1)·tick) alarms. Ticks: the
ones FieldMind published for the same episode (its run file), so both are scored on
identical ticks by bench.evaluator.t7_detection / t5_false_positives.

Secondary rows, reported and never selected: 95% variance; empirical 99th-percentile
limits; a tick alarms if ANY sample of its window alarms; per-sample rates.
Writes results/pca_baseline/<plant>.json and prints the tables.
"""

from __future__ import annotations

import argparse
import csv
import glob
import gzip
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from bench.evaluator import t5_false_positives, t7_detection  # noqa: E402

ALPHA = 0.99            # pre-registered: 99% limits
VAR_PRIMARY = 0.90      # pre-registered: components explaining >= 90% of normal variance
VAR_SENSITIVITY = 0.95  # pre-registered sensitivity row (never selected)

EPISODE_SETS = {
    "tep": [("tep_board", "data/episodes_tep_board", "tep_v3_board")],
    "cranfield": [("cranfield_dev", "data/episodes_cranfield_dev", "cranfield_dev_v3"),
                  ("cranfield_report", "data/episodes_cranfield", "cranfield_report_v3")],
}


# ---------------------------------------------------------------- normal data
def normal_data(plant: str) -> tuple[np.ndarray, list[str]]:
    """(samples, tags) of normal operation, columns in the episodes' order."""
    if plant == "tep":
        from data.tep import convert as tc
        runs = tc.read_runs("TEP_FaultFree_Training.RData", 500)
        return np.concatenate([runs[(r, 0)] for r in range(1, 501)]), list(tc.TAGS)
    if plant == "cranfield":
        import scipy.io as sio
        from data.cranfield import convert as cc
        cc._unpack()
        T = sio.loadmat(cc.MAT_DIR / "Training.mat")
        return np.concatenate([np.asarray(T[k], float) for k in cc.TRAINING]), list(cc.TAGS)
    raise ValueError(plant)


# ---------------------------------------------------------------- model
def fit(X: np.ndarray, var_target: float, alpha: float = ALPHA) -> dict:
    """Standardised PCA on normal data with 99% T² and SPE limits."""
    from scipy import stats
    sd = X.std(axis=0)
    keep = sd > 0                                       # a constant tag cannot be standardised
    mu, sd = X.mean(axis=0)[keep], sd[keep]
    Z = (X[:, keep] - mu) / sd
    n, p = Z.shape
    lam, vec = np.linalg.eigh(np.cov(Z, rowvar=False))
    order = np.argsort(lam)[::-1]
    lam, vec = np.clip(lam[order], 0.0, None), vec[:, order]
    frac = np.cumsum(lam) / lam.sum()
    k = int(np.searchsorted(frac, var_target) + 1)
    P, lam_k, lam_r = vec[:, :k], lam[:k], lam[k:]
    t2_lim = k * (n - 1) * (n + 1) / (n * (n - k)) * stats.f.ppf(alpha, k, n - k)
    th1, th2, th3 = (float(np.sum(lam_r ** i)) for i in (1, 2, 3))
    if th2 <= 0.0:                      # k == p: no residual space, SPE is 0 for every sample
        spe_lim = float("inf")
    else:
        h0 = 1.0 - 2.0 * th1 * th3 / (3.0 * th2 ** 2)
        ca = stats.norm.ppf(alpha)
        spe_lim = th1 * (ca * np.sqrt(2.0 * th2 * h0 ** 2) / th1 + 1.0
                         + th2 * h0 * (h0 - 1.0) / th1 ** 2) ** (1.0 / h0)
    m = {"keep": keep, "mu": mu, "sd": sd, "P": P, "lam": lam_k, "k": k, "p": p, "n": n,
         "explained": float(frac[k - 1]), "t2_lim": float(t2_lim), "spe_lim": float(spe_lim)}
    t2, spe = scores(m, X)
    m["t2_lim_emp"], m["spe_lim_emp"] = float(np.percentile(t2, 99)), float(np.percentile(spe, 99))
    m["train_alarm_rate"] = float(np.mean((t2 > t2_lim) | (spe > spe_lim)))
    return m


def scores(m: dict, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    Z = (X[:, m["keep"]] - m["mu"]) / m["sd"]
    T = Z @ m["P"]
    t2 = np.sum(T ** 2 / m["lam"], axis=1)
    R = Z - T @ m["P"].T
    return t2, np.sum(R ** 2, axis=1)


def sample_alarms(m: dict, X: np.ndarray, empirical: bool = False) -> np.ndarray:
    t2, spe = scores(m, X)
    a, b = (m["t2_lim_emp"], m["spe_lim_emp"]) if empirical else (m["t2_lim"], m["spe_lim"])
    return (t2 > a) | (spe > b)


# ---------------------------------------------------------------- ticks and scoring
def tick_states(t: np.ndarray, alarm: np.ndarray, ticks: list[int], tick_s: float,
                rule: str = "last") -> list[dict]:
    """One assessment per FieldMind tick: ALARM if the tick's last sample (rule
    "last") or any sample (rule "any") of [k·tick, (k+1)·tick) alarms."""
    out = []
    for k in ticks:
        idx = np.nonzero((t >= k * tick_s) & (t < (k + 1) * tick_s))[0]
        if idx.size == 0:
            raise ValueError(f"tick {k}: no sample in [{k * tick_s}, {(k + 1) * tick_s})")
        hit = bool(alarm[idx[-1]]) if rule == "last" else bool(alarm[idx].any())
        out.append({"tick": k, "state": "ALARM" if hit else "NORMAL"})
    return out


def read_episode(d: Path, tags: list[str]) -> tuple[np.ndarray, np.ndarray, dict]:
    with open(d / "timeseries.csv") as fh:
        r = csv.reader(fh)
        head = next(r)
        if head[1:] != tags:
            raise ValueError(f"{d.name}: columns differ from the training tags")
        rows = np.array([[float(x) for x in row] for row in r])
    return rows[:, 0], rows[:, 1:], json.loads((d / "ground_truth.json").read_text())


def fieldmind_ticks(run_dir: Path, episode: str) -> tuple[list[int], dict]:
    """FieldMind's published ticks and its T7 / T5 blocks for one episode."""
    f = glob.glob(str(run_dir / f"{episode}_*.run.json.gz"))
    s = glob.glob(str(run_dir / f"{episode}_*.summary.json"))
    if len(f) != 1 or len(s) != 1:
        raise SystemExit(f"{run_dir}: no single run / summary for {episode}")
    run = json.load(gzip.open(f[0], "rt"))
    ev = json.load(open(s[0]))["evaluation"]
    return [a["tick"] for a in run["assessments"]], {"T7": ev.get("T7_detection"),
                                                    "T5": ev.get("T5_false_positives")}


def score_episode(states: list[dict], gt: dict) -> dict:
    run = {"assessments": states, "ground_truth": gt}
    return {"T7": t7_detection(run), "T5": t5_false_positives(run, float(gt.get("tick_period_s", 30)))}


def per_sample(t: np.ndarray, alarm: np.ndarray, gt: dict) -> dict:
    wins = gt.get("fault_windows") or []
    inside = np.zeros(t.size, bool)
    for s, e in wins:
        inside |= (t >= s) & (t < e)
    before = t < wins[0][0] if wins else np.ones(t.size, bool)
    return {"detection": float(alarm[inside].mean()) if inside.any() else None,
            "far_before": float(alarm[before].mean()) if before.any() else None}


def evaluate(plant: str, fm_root: Path) -> dict:
    X, tags = normal_data(plant)
    models = {"primary": fit(X, VAR_PRIMARY), "var95": fit(X, VAR_SENSITIVITY)}
    res = {"plant": plant, "tags": len(tags),
           "dropped_constant_tags": [t for t, k in zip(tags, models["primary"]["keep"]) if not k],
           "models": {k: {x: m[x] for x in ("k", "p", "n", "explained", "t2_lim", "spe_lim",
                                            "t2_lim_emp", "spe_lim_emp", "train_alarm_rate")}
                      for k, m in models.items()},
           "sets": {}}
    for set_name, ep_dir, fm_test in EPISODE_SETS[plant]:
        rows = {}
        for d in sorted(Path(ROOT / ep_dir).iterdir()):
            if not (d / "timeseries.csv").exists():
                continue
            t, Xe, gt = read_episode(d, tags)
            ticks, fm = fieldmind_ticks(fm_root / fm_test, d.name)
            tick_s = float(gt.get("tick_period_s", 30))
            a_pri = sample_alarms(models["primary"], Xe)
            rows[d.name] = {
                "fault": gt.get("family"),
                "pca": score_episode(tick_states(t, a_pri, ticks, tick_s, "last"), gt),
                "pca_any": score_episode(tick_states(t, a_pri, ticks, tick_s, "any"), gt),
                "pca_var95": score_episode(tick_states(t, sample_alarms(models["var95"], Xe), ticks, tick_s), gt),
                "pca_emp": score_episode(tick_states(t, sample_alarms(models["primary"], Xe, True), ticks, tick_s), gt),
                "pca_per_sample": per_sample(t, a_pri, gt),
                "fieldmind": fm,
            }
        res["sets"][set_name] = rows
    return res


# ---------------------------------------------------------------- report
def _mean(vals):
    v = [x for x in vals if x is not None]
    return sum(v) / len(v) if v else None


def summary(rows: dict, arm: str) -> dict:
    fault = [r for r in rows.values() if r["fault"] != "N"]
    normal = [r for r in rows.values() if r["fault"] == "N"]
    t7 = [r[arm]["T7"] for r in fault if r[arm]["T7"] and r[arm]["T7"].get("applicable")]
    t5 = [r[arm]["T5"] for r in normal if r[arm]["T5"] and r[arm]["T5"].get("applicable")]
    delays = [x["detection_delay_s"] for x in t7]
    return {"episodes": len(fault),
            "detection": _mean([x["detection_rate"] for x in t7]),
            "far_before": _mean([x["far_before_fault"] for x in t7]),
            "far_after": _mean([x["far_after_fault"] for x in t7]),
            "delay_s_median": float(np.median([d for d in delays if d is not None])) if any(d is not None for d in delays) else None,
            "undetected": sum(d is None for d in delays),
            "fault_free_fa_per_h": _mean([x["fp_per_hour"] for x in t5]) if t5 else None}


def fmt(x, nd=3):
    return "–" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="PCA T²/SPE detection baseline")
    ap.add_argument("--plants", default="tep,cranfield")
    ap.add_argument("--fieldmind", default=str(ROOT / "results" / "benchmarks"),
                    help="folder holding FieldMind's board tests (tep_v3_board, cranfield_*_v3)")
    a = ap.parse_args(argv)
    out = ROOT / "results" / "pca_baseline"
    out.mkdir(parents=True, exist_ok=True)
    for plant in a.plants.split(","):
        res = evaluate(plant, Path(a.fieldmind))
        (out / f"{plant}.json").write_text(json.dumps(res, indent=1))
        mp = res["models"]["primary"]
        print(f"\n== {plant}: {res['tags']} tags, dropped constant {res['dropped_constant_tags']}; "
              f"k = {mp['k']} of {mp['p']} ({mp['explained']:.3f} of variance), n = {mp['n']}; "
              f"limits T² {mp['t2_lim']:.2f}, SPE {mp['spe_lim']:.2f}; training alarm rate {mp['train_alarm_rate']:.4f}")
        for set_name, rows in res["sets"].items():
            print(f"  {set_name}:")
            print(f"    {'arm':26s} {'eps':>3s} {'detect':>7s} {'FA before':>9s} {'FA after':>8s} "
                  f"{'delay s':>8s} {'undet':>5s} {'FA/h ff':>7s}")
            for arm, label in (("fieldmind", "FieldMind L1"), ("pca", "PCA (primary)"),
                               ("pca_any", "PCA, any sample"), ("pca_var95", "PCA, 95% variance"),
                               ("pca_emp", "PCA, empirical limits")):
                s = summary(rows, arm)
                print(f"    {label:26s} {s['episodes']:>3d} {fmt(s['detection']):>7s} {fmt(s['far_before']):>9s} "
                      f"{fmt(s['far_after']):>8s} {fmt(s['delay_s_median'], 0):>8s} {s['undetected']:>5d} "
                      f"{fmt(s['fault_free_fa_per_h'], 2):>7s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
