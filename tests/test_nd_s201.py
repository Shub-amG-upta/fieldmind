"""M9-S201 guard v2: canary choice, the 60 C check between calls, and the adapted scoring (bench/nd_s201*.py), on a fake llama-server."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools" / "ndguard")); sys.path.insert(0, str(ROOT / "tools" / "ndguard" / "tests"))

from bench import nd_s201 as S, nd_s201_run as RUN  # noqa: E402
from ndguard.client import chat_call  # noqa: E402
from test_p2 import Fake  # noqa: E402

LOG_FIX = "ggml-hex: HTP0 hwinfo: threads 4, hvx 4\nnd hmxcap: HMX matmuls use 1 HVX threads (session 4, ND_HMX_NHVX=1, ND_HMX_MATCH=(all))\nload_tensors: offloaded 29/29 layers to GPU\nload_tensors:         HTP0 model buffer size =  1911.90 MiB\n"
LOG_DEF = LOG_FIX.replace("use 1 HVX", "use 4 HVX").replace("NHVX=1", "NHVX=0")
DOC = {"requests": [{"prompt": f"p{i}", "max_tokens": 5, "grammar": None, "id": i} for i in range(20)]}


class HeatingOps:
    """Temperature climbs 2 C per reading from 40 C; the race starts (fake varies) once the chip reaches 60 C."""

    def __init__(self, fake, start=40.0, step=2.0):
        self.fake, self.url, self.starts, self.stops, self.t, self.step = fake, fake.url, [], 0, start, step
        fake.varies = False

    def start(self, env):
        self.starts.append(list(env)); self.fake.capped = "ND_HMX_NHVX=1" in env; self.fake.n = 0

    def stop(self): self.stops += 1
    def log(self): return LOG_FIX if self.fake.capped else LOG_DEF

    def temp(self):
        self.t += self.step
        if self.t >= 60.0:
            self.fake.varies = True
        return self.t


def one_call(url, arm, req):
    return chat_call(url, {"prompt": req["prompt"], "max_tokens": 5}) | {"id": str(req["id"])}


def test_canary_is_prompt_17_first():
    c = RUN.canary_requests(DOC, 3)
    assert [x["prompt"] for x in c] == ["p17", "p0", "p1"]


def test_temperature_check_switches_inside_the_first_block(tmp_path):
    f = Fake()
    try:
        ops = HeatingOps(f)
        r = RUN.run_arm("G1_a", tmp_path, ops, DOC, one_call, call_fn=chat_call)
        ev = [json.loads(x) for x in open(tmp_path / "G1_a.events.jsonl")]
        assert [e["trigger"] for e in ev[:2]] == ["block", "temp"] and ev[0]["switched"] is False and ev[1]["switched"] is True
        assert r["temp_check"] and ops.starts == [[], ["ND_HMX_NHVX=1"]]
        rows = [json.loads(x) for x in open(tmp_path / "G1_a.jsonl")]
        assert len(rows) == 100 and rows[0]["after_switch"] is False and rows[-1]["after_switch"] is True
        assert sum(e["trigger"] == "temp" for e in ev) == 1            # only once per session
    finally:
        f.close()


def test_fixed_server_gets_the_temperature_check_and_no_false_alarm(tmp_path):
    f = Fake()
    try:
        ops = HeatingOps(f)
        RUN.run_arm("G1c_a", tmp_path, ops, DOC, one_call, call_fn=chat_call)
        ev = [json.loads(x) for x in open(tmp_path / "G1c_a.events.jsonl")]
        assert any(e["trigger"] == "temp" for e in ev) and not any(e["switched"] for e in ev)
        assert ops.starts == [["ND_HMX_NHVX=1"]]
    finally:
        f.close()


def row(pid, tok, block, after):
    return {"id": pid, "status": "ok", "tokens": [{"id": tok, "logprob": -0.1}], "block": block, "after_switch": after}


def arm_rows(changed_before=0, changed_after=0, switch_at_call=None):
    out = []
    for n in range(100):
        k, pid = n // 20, str(n % 20)
        after = switch_at_call is not None and n >= switch_at_call
        bad = (not after and n % 20 < changed_before and k == 0) or (after and n % 20 < changed_after)
        out.append(row(pid, 9 if bad else 7, k, after))
    return out


def world(sw_events=("block", "temp"), changed_after=0):
    rows = {a: arm_rows() for a in S.ARMS}
    rows["D_a"] = arm_rows(changed_before=5); rows["D_b"] = arm_rows(changed_before=5)
    ev_sw = [{"trigger": t, "switched": i == len(sw_events) - 1} for i, t in enumerate(sw_events)]
    events = {a: [] for a in S.ARMS}
    for a in ("G1_a", "G1_b", "G3_a", "G3_b"):
        rows[a] = arm_rows(changed_before=3, changed_after=changed_after, switch_at_call=7)
        events[a] = ev_sw + [{"trigger": "block", "switched": False}] * 4
    for a in ("G1c_a", "G1c_b"):
        events[a] = [{"trigger": "block", "switched": False}] * 5 + [{"trigger": "temp", "switched": False}]
    return rows, events


def test_switch_at_the_second_check_works_and_rows_split_by_after_switch():
    out = S.score(*world())
    assert out["arms"]["G1_a"]["sw_check"] == 2 and out["arms"]["G1_a"]["switch_trigger"] == "temp"
    assert out["arms"]["G1_a"]["exposure"] == 3 and out["arms"]["G1_a"]["after_varying"] == 0
    assert out["R1_G1"] == "the guard works" and out["false_alarms_fixed_server"] == 0


def test_a_late_switch_is_partial_and_varying_after_is_counted():
    assert S.score(*world(sw_events=("block", "block", "temp")))["R1_G1"] == "partial"
    assert S.score(*world(changed_after=3))["R1_G1"] == "the guard does not work"


def test_a_change_after_a_mid_block_switch_is_not_exposure():
    ref = {str(i): json.dumps([{"id": 7, "logprob": -0.1}], sort_keys=True) for i in range(20)}
    rows = [row(str(n), 9 if n == 15 else 7, 0, n >= 10) for n in range(20)]
    ev = [{"trigger": "block", "switched": False}, {"trigger": "temp", "switched": True}]
    g = S.guard_arm(rows, ev, ref)
    assert g["exposure"] == 0 and g["after_varying"] == 1
