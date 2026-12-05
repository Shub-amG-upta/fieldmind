"""M9-S139 (bench/nd_s139.py): the hold gate, the two laws, the cell readings, on synthetic rows."""
import json
import math

from bench import nd_s139 as S

LAWS = {"v75": {"A": {"form": "A", "lam_per_1k": 1.0}, "B": {"form": "B", "a_per_token": 1e-3, "d_c": 12.0}}}


def row(pid, L, lp, T=50.0):
    return {"id": pid, "length": L, "status": "ok", "tokens": [{"id": 1, "logprob": lp}], "start_c": {"npu_max_c": T}}


def sessions(clean_frac, T=50.0, n=40):
    """per length one prompt; n calls per length, the first round(clean_frac[L] * n) clean (logprob -0.5), the rest unique."""
    out = [row("w", 250, 0.0), row("w", 250, 0.0)]
    for L, f in clean_frac.items():
        k = round(f * n)
        out += [row(f"p{L}", L, -0.5, T) for _ in range(k)] + [row(f"p{L}", L, -0.5 - 1e-4 * (i + 1), T) for i in range(n - k)]
    return out


REF = [row("w", 250, 0.0), row("w", 250, 0.0)] + [row(f"p{L}", L, -0.5) for L in S.LENGTHS]


def test_law_A_holds_when_shares_follow_it():
    f = {L: math.exp(-1.0 * L / 1000) for L in S.LENGTHS}
    r = S.score(LAWS, "v75", REF, {"K": [sessions(f)], "W": [sessions(f)]})
    assert r["laws"]["A"]["reading"] == "holds" and r["laws"]["A"]["inside"] == 8
    assert r["P1_falls_with_length"] == {"K": True, "W": True}


def test_law_fails_and_ranks():
    flat = {L: 0.9 for L in S.LENGTHS}
    r = S.score(LAWS, "v75", REF, {"K": [sessions(flat)], "W": [sessions(flat)]})
    assert r["laws"]["A"]["reading"] == "fails"          # long cells far above the law, no ordering
    scaled = {L: min(1.0, 0.5 * math.exp(-1.0 * L / 1000)) for L in S.LENGTHS}
    r = S.score(LAWS, "v75", REF, {"K": [sessions(scaled, n=200)]})
    assert r["laws"]["A"]["reading"] == "ranks the cells"   # right order, wrong level


def test_law_B_uses_the_start_temperature():
    assert S.predict(LAWS["v75"]["B"], 1000, 72.0) == math.exp(-1.0 * 2.0)
    assert S.start_temp({"start_c": {"cpu_max_c": 41.0, "npu_max_c": None}}) == 41.0


def test_hold_gate_waits_until_cool(tmp_path):
    temps = iter([{"cpu_max_c": 60.0}, {"cpu_max_c": 50.0}, {"cpu_max_c": 44.0}])
    slept = []
    out = tmp_path / "K.jsonl"
    S.run({"requests": [{"id": "x", "length": 250, "ids": [1]}]}, "u", "K_a", 1, str(out), hold=45.0,
          caller=lambda u, ids: {"status": "ok", "tokens": []}, temp=lambda: next(temps), sleep=slept.append)
    r = json.loads(out.read_text())
    assert r["start_c"]["cpu_max_c"] == 44.0 and r["waited_s"] == 10 and not r["hold_timeout"] and len(slept) == 2
