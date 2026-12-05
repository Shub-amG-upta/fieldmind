"""M9-S194 scorer and runner (bench/nd_s194.py): outcomes on synthetic arms and a fake board."""
import json

import pytest

from bench import nd_s194 as S
from bench.nd_s185 import ARMS, parts


def row(pid: str, tok: int, lp: float = -0.1) -> dict:
    return {"id": pid, "status": "ok", "tokens": [{"id": tok, "logprob": lp}], "latency_ms": 1000.0}


def arm_rows(n_vary: int, logprob_only: bool = False, n_prompts: int = 12, reps: int = 10) -> list[dict]:
    out = []
    for rep in range(reps):
        for p in range(n_prompts):
            odd = p < n_vary and rep == 3
            if odd and logprob_only:
                out.append(row(f"p{p}", 7, -0.2))
            else:
                out.append(row(f"p{p}", 8 if odd else 7))
    return out


LANE_OK = "hwinfo: threads 4, x\noffloaded 17/17 layers to GPU\nHTP0 model buffer size = 700.0 MiB\n"


def build(vary: dict | None = None, lanes: dict | None = None, starts: dict | None = None):
    vary = vary or {}
    rows = {a: arm_rows(vary.get(a, 0)) for a in ARMS}
    lane = {a: LANE_OK + (S.CAP_LINE if a.startswith("C") else "") for a in ARMS} | (lanes or {})
    st = {}
    for a in ARMS:
        cond = parts(a)[2]
        st[a] = {"gate_c": 34.0, "cpu_max_c": 70.0 if cond == "hot" else 38.0}
    for a, v in (starts or {}).items():
        st[a] = st[a] | v
    return rows, lane, st


HOT4 = {"D4h_a": 5, "D4h_b": 4}


def test_control_varies_f16_repeats():
    out = S.score(*build(HOT4))
    assert all(out["validity"].values())
    assert out["reading"] == "the control varies; F16 repeats when hot"
    assert out["arms"]["D4h_a"]["changed"] == 5


def test_f16_varies_when_hot():
    out = S.score(*build(HOT4 | {"Dhh_a": 3, "Dhh_b": 6}))
    assert out["R2_F16_hot"] == "F16 varies when hot"


def test_partly_and_no_control():
    assert S.score(*build(HOT4 | {"Dhh_a": 2, "Dhh_b": 6}))["R2_F16_hot"] == "partly"
    out = S.score(*build({"D4h_a": 5, "D4h_b": 2, "Dhh_a": 9, "Dhh_b": 9}))
    assert out["R1_control"] == "no reading: the control did not vary"


@pytest.mark.parametrize("starts,key", [
    ({"D4c_a": {"gate_c": 35.2}}, "V3_start_temperatures"),     # cool gate above 35.1
    ({"Dhh_b": {"cpu_max_c": 65.4}}, "V3_start_temperatures"),   # hot start below 65.5
    ({"D4h_a": {"cpu_max_c": 95.0}}, "V3_start_temperatures"),   # at the safety limit
])
def test_start_temperatures(starts, key):
    out = S.score(*build(HOT4, starts=starts))
    assert not out["validity"][key] and out["reading"].startswith("no reading")


def test_boundaries_pass():
    out = S.score(*build(HOT4, starts={"D4c_a": {"gate_c": 35.1}, "Dhh_b": {"cpu_max_c": 65.5}}))
    assert out["validity"]["V3_start_temperatures"]


def test_layers_threads_and_completeness():
    out = S.score(*build(HOT4, lanes={"Dhc_a": LANE_OK.replace("17/17", "16/17")}))
    assert not out["validity"]["V2_threads_and_npu"]
    out = S.score(*build(HOT4, lanes={"Ch_b": LANE_OK.replace("threads 4", "threads 6") + S.CAP_LINE}))
    assert not out["validity"]["V2_threads_and_npu"]
    rows, lanes, st = build(HOT4)
    rows["Dhc_b"] = rows["Dhc_b"][:-1]
    assert not S.score(rows, lanes, st)["validity"]["V4_complete_records"]


def test_fix_arms_must_agree():
    rows, lanes, st = build(HOT4)
    rows["Ch_b"] = arm_rows(1)
    assert not S.score(rows, lanes, st)["validity"]["V1_fix_records_agree"]


def test_logprob_only_counts_for_level_but_not_tokens():
    rows, lanes, st = build(HOT4)
    rows["Dhh_a"] = arm_rows(4, logprob_only=True)
    rows["Dhh_b"] = arm_rows(4, logprob_only=True)
    out = S.score(rows, lanes, st)
    assert out["R2_F16_hot"] == "F16 varies when hot"
    assert out["R3_reported"]["token_only_varying"]["Dhh_a"] == 0


def test_registered_constants():
    from bench.board import CANDIDATES
    assert (S.HOT_C, S.COOL_C, S.N_PROMPTS, S.REPS, S.THREADS, S.LAYERS) == (65.5, 35.1, 12, 10, 4, 17)
    assert CANDIDATES[S.MODELS["h"]] == "17fc197bc4dd7231ddb5b7bef4aab2ae64c9b46e75470724e27299c6e5647e85"
    assert CANDIDATES[S.MODELS["4"]].startswith("e98128a58563d115")
    assert len(json.load(open(S.PROMPTS))["requests"]) == 12


class FakeOps:
    url = "http://fake"

    def __init__(self, temps):
        self.temps, self.started, self.stopped = list(temps), [], 0

    def temp(self):
        return self.temps.pop(0) if len(self.temps) > 1 else self.temps[0]

    def start(self, model, env):
        self.started.append((model, env))

    def stop(self):
        self.stopped += 1

    def log(self):
        return LANE_OK


def test_run_arm_hot_tops_up_and_fix_env(tmp_path):
    calls = []

    def block(url, arm, k):
        calls.append(arm)
        return arm_rows(0)
    ops = FakeOps([30.0, 40.0, 55.0, 66.0])     # before start, topup start, after 1 pass, after 2 passes
    r = S.run_arm("Dhh_a", tmp_path, ops, block, lambda u: None, gate_c=34.0)
    assert calls == ["heat", "heat", "Dhh_a"] and r["heat"]["reached"] and r["rows"] == 120
    assert ops.started == [(S.MODELS["h"], [])] and ops.stopped == 1
    st = json.loads((tmp_path / "Dhh_a.start.json").read_text())
    assert st["gate_c"] == 34.0 and st["cpu_max_c"] == 66.0
    ops = FakeOps([30.0])
    S.run_arm("C4_a", tmp_path, ops, block, lambda u: None, gate_c=34.0)
    assert ops.started == [(S.MODELS["4"], [S.FIX_ENV])] and calls[-1] == "C4_a"
    with pytest.raises(RuntimeError, match="never overwritten"):
        S.run_arm("C4_a", tmp_path, FakeOps([30.0]), block, lambda u: None, gate_c=34.0)


def test_run_arm_refuses_hot_board(tmp_path):
    with pytest.raises(RuntimeError, match="unsafe"):
        S.run_arm("D4c_a", tmp_path, FakeOps([95.0]), lambda *a: [], lambda u: None, gate_c=34.0)


def test_chip_constants_for_s199():
    assert S.CHIPS["sm8650"] == {"hot_c": S.HOT_C, "cool_c": S.COOL_C, "threads": S.THREADS}
    assert S.CHIPS["sm8750"] == {"hot_c": 74.5, "cool_c": 42.0, "threads": 6}
    lane6 = LANE_OK.replace("threads 4", "threads 6")
    rows, lanes, st = build(HOT4, starts={"D4c_a": {"gate_c": 41.0}})
    lanes = {a: v.replace("threads 4", "threads 6") for a, v in lanes.items()}
    for a in st:
        if parts(a)[2] == "hot":
            st[a]["cpu_max_c"] = 74.6
    assert all(S.score(rows, lanes, st, **S.CHIPS["sm8750"])["validity"].values())
    st["Dhh_a"]["cpu_max_c"] = 70.0                 # hot enough for the 8 Gen 3, not for the 8 Elite
    assert not S.score(rows, lanes, st, **S.CHIPS["sm8750"])["validity"]["V3_start_temperatures"]
    assert lane6


def test_run_arm_uses_the_chips_hot_gate(tmp_path):
    seen = []
    def topup(ops, block, hot_c):
        seen.append(hot_c)
        return {"reached": True}
    S.run_arm("D4h_a", tmp_path, FakeOps([30.0]), lambda *a: arm_rows(0), lambda u: None, gate_c=40.0, topup=topup, hot_c=74.5)
    assert seen == [74.5]


# ---------- M9-S194r rules ----------

def hot_after_topup(end_c: float, start_c: float = 57.0) -> dict:
    return {a: {"cpu_max_c": start_c, "heat_topup": {"end_c": end_c, "reached": end_c >= 65.5}} for a in ARMS if parts(a)[2] == "hot"}


def test_s194r_v1_ignores_logprob_only_cap_differences_but_not_token_ones():
    rows, lanes, st = build(HOT4)
    rows["Ch_a"] = arm_rows(2, logprob_only=True); rows["Ch_b"] = arm_rows(2, logprob_only=True)
    assert not S.score(rows, lanes, st)["validity"]["V1_fix_records_agree"]
    assert S.score(rows, lanes, st, rules="s194r")["validity"]["V1_fix_records_agree"]
    rows["Ch_b"] = arm_rows(1)
    assert not S.score(rows, lanes, st, rules="s194r")["validity"]["V1_fix_records_agree"]


def test_s194r_v3_reads_the_topup_end_not_the_later_reading():
    rows, lanes, st = build(HOT4, starts=hot_after_topup(65.5))
    assert not S.score(rows, lanes, st)["validity"]["V3_start_temperatures"]
    out = S.score(rows, lanes, st, rules="s194r")
    assert out["validity"]["V3_start_temperatures"] and out["reading"] == "the control varies; F16 repeats when hot"
    assert out["arms"]["D4h_a"]["topup_end_c"] == 65.5 and out["arms"]["D4h_a"]["start_c"] == 57.0
    rows, lanes, st = build(HOT4, starts=hot_after_topup(65.4, 70.0))
    assert not S.score(rows, lanes, st, rules="s194r")["validity"]["V3_start_temperatures"]
    rows, lanes, st = build(HOT4)                          # no top-up record at all
    assert not S.score(rows, lanes, st, rules="s194r")["validity"]["V3_start_temperatures"]


def test_s194r_levels_still_count_logprob_only_differences():
    rows, lanes, st = build(HOT4, starts=hot_after_topup(66.0))
    rows["Dhh_a"] = arm_rows(4, logprob_only=True); rows["Dhh_b"] = arm_rows(4, logprob_only=True)
    assert S.score(rows, lanes, st, rules="s194r")["R2_F16_hot"] == "F16 varies when hot"
