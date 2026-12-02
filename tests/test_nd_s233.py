"""M9-S233: admission timing on a fake server (Q never overlaps, O does) and the reading on synthetic arms."""
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench import nd_s233 as s
from bench.nd_queue_followups import overlap, paired_callers


def _fake_run(serialize, n=4):
    def stamped(u, req):
        sent = time.time()
        time.sleep(0.02)
        return {"status": "ok", "reply": "x", "tokens": [1], "sent_at": sent, "received_at": time.time()}
    d = paired_callers(stamped, serialize=serialize)
    rows = {"A": [], "B": []}

    def go(c):
        f = d(c)
        for i in range(n):
            rows[c].append(f("u", {"id": i}))
    with ThreadPoolExecutor(2) as p:
        list(p.map(go, "AB"))
    return rows


def test_q_admission_never_overlaps_and_o_does():
    q, o = _fake_run(True), _fake_run(False)
    assert overlap(q["A"], q["B"]) == 0 and overlap(o["A"], o["B"]) == 1


def _arm(out: Path, label: str, odd_a=0, odd_b=0, ov=True, rows=100):
    d = out / label
    d.mkdir(parents=True)
    for c, odd in (("A", odd_a), ("B", odd_b)):
        with open(d / f"{c}.jsonl", "w") as f:
            for k in range(rows):
                pid, rep = k % 20, k // 20
                t0 = 1000 + 10 * k + (0 if (ov or c == "A") else 5)
                reply = f"r{pid}" + ("!" if rep == 4 and pid < odd else "")
                f.write(json.dumps({"id": pid, "rep": rep, "status": "ok", "reply": reply, "tokens": [{"id": 1, "logprob": 0, "top": {}}],
                                    "sent_at": t0, "received_at": t0 + (4 if not ov else 6), "offered_at": 1000 + 10 * k,
                                    "pair_index": k}) + "\n")


def _all(tmp, o=(2, 1), q=(0, 0), **kw):
    for a, (x, y) in (("O_a", (o[0], 0)), ("O_b", (o[1], 0)), ("Q_a", (q[0], 0)), ("Q_b", (q[1], 0))):
        _arm(tmp, a, x, y, ov=a[0] == "O", **kw)
    return s.read(tmp)


def test_both_o_vary_and_q_hold_reads_vary(tmp_path):
    r = _all(tmp_path)
    assert r["invalid"] == [] and r["reading"] == "two slots vary on the CPU"


def test_nothing_varies_reads_hold(tmp_path):
    assert _all(tmp_path, o=(0, 0))["reading"] == "two slots hold on the CPU"


def test_one_o_arm_only_reads_mixed(tmp_path):
    assert _all(tmp_path, o=(2, 0))["reading"] == "mixed"


def test_q_varying_reads_mixed(tmp_path):
    assert _all(tmp_path, q=(1, 0))["reading"] == "mixed"


def test_short_arm_is_invalid(tmp_path):
    assert _all(tmp_path, rows=90)["reading"] == "no reading: invalid"


def test_q_arm_that_overlapped_is_invalid(tmp_path):
    for a in ("O_a", "O_b", "Q_a", "Q_b"):
        _arm(tmp_path, a, 1 if a[0] == "O" else 0, 0, ov=True)
    r = s.read(tmp_path)
    assert r["reading"] == "no reading: invalid" and any("Q_a: overlap" in x for x in r["invalid"])
