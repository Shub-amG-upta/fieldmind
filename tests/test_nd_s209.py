"""M9-S209 scorer: readings and validity on synthetic arms; the share on M9-S59's real D_a equals its driver's log."""
from pathlib import Path

import pytest

from bench import nd_s209 as s

LANE = ("ggml-hex: HTP0 hwinfo: threads 8, hvx {hvx}, hmx 1, vtcm 8 MB\n"
        "load_tensors: offloaded 29/29 layers to GPU\nload_tensors:         HTP0 model buffer size =  1911.90 MiB\n")


def rows(arm, vary=False, n=100, fail=0):
    out = []
    for i in range(n):
        lp = -0.1 - (0.001 * (i % 3) if vary else 0.0)
        ok = i >= n - fail
        out.append({"id": i % 20, "lane": "npu", "model": "m.gguf", "build": "9a278b02b", "session": arm, "rep": i // 20,
                    "status": "error" if ok else "ok", "latency_ms": 5000 + i,
                    "tokens": [] if ok else [{"id": 7, "logprob": lp, "top": {"7": lp}}, {"id": 8, "logprob": -0.2, "top": {"8": -0.2}}]})
    return out


def lanes(n1_hvx=1, d_hvx=5):
    return {a: LANE.format(hvx=n1_hvx if a.startswith("N1") else d_hvx) for a in s.ARMS}


def run(vary_a=False, vary_b=False, **kw):
    r = {"D_a": rows("D_a", vary_a), "N1_a": rows("N1_a"), "N1_b": rows("N1_b"), "D_b": rows("D_b", vary_b)}
    r.update(kw.pop("rows", {}))
    return s.read(r, kw.pop("lanes", lanes()))


def test_fixed():
    o = run()
    assert o["reading"] == "fixed at the default" and o["beside"]["N1_repeats"]


def test_persists():
    assert run(True, True)["reading"] == "persists on the newest master"


def test_partly():
    assert run(True, False)["reading"] == "partly"


def test_n1_lane_must_show_one_hvx():
    assert run(lanes=lanes(n1_hvx=6))["reading"] == "no reading: invalid (lanes)"


def test_missing_offload_line_invalid():
    ln = lanes(); ln["D_b"] = ln["D_b"].replace("offloaded 29/29", "offloaded 28/29")
    assert "lanes" in run(lanes=ln)["reading"]


def test_incomplete():
    assert "complete" in run(rows={"N1_b": rows("N1_b", n=99)})["reading"]


def test_answered():
    assert "answered" in run(rows={"D_a": rows("D_a", fail=6)})["reading"]
    assert run(rows={"D_a": rows("D_a", fail=5)})["validity"]["answered"]


def test_lane_lines_preflight_parse():
    x = s.lane_lines(LANE.format(hvx=5))
    assert x == {"threads": 8, "hvx": 5, "all_layers": True, "htp0_mib": 1911.9}
    assert s.lane_lines("nothing")["hvx"] is None


S59 = Path("results/nd/m9_newmaster_sm8750")


@pytest.mark.skipif(not (S59 / "D_a.jsonl").exists(), reason="M9-S59 data not present")
def test_share_on_s59_real_data_matches_its_log():
    import json
    r = [json.loads(x) for x in open(S59 / "D_a.jsonl") if x.strip()]
    st = s.arm_stats(r)
    assert st["share"] == 0.1157 and st["varying"] == 18 and st["failed"] == 1   # S59 m9.log 2026-11-17 18:17:30


def test_first_two_calls_set_aside():
    r = rows("D_a")
    for x in r[:2]:
        x["tokens"][0]["logprob"] = -0.5; x["tokens"][0]["top"] = {"7": -0.5}
    st = s.arm_stats(r)
    assert st["share"] == 1.0 and st["varying"] == 0


def test_s209d_sixty_prompts_need_300_rows():
    full = {a: rows(a, n=300) for a in s.ARMS}
    assert s.read(full, lanes(), want=300)["validity"]["complete"]
    short = dict(full, D_b=rows("D_b", n=299))
    assert "complete" in s.read(short, lanes(), want=300)["reading"]
    assert s.read(short, lanes())["validity"]["complete"]          # default want stays 100 (S209 / S209c unchanged)


def test_cli_prompts_argument_maps_to_rows(tmp_path):
    import json, subprocess, sys
    for a in s.ARMS:
        (tmp_path / f"{a}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows(a, n=299)))
        (tmp_path / f"{a}.lane.log").write_text(lanes()[a])
    out = lambda *x: json.loads(subprocess.run([sys.executable, "-m", "bench.nd_s209", "read", str(tmp_path), "29", *x],
                                               capture_output=True, text=True, check=True).stdout)
    assert out()["validity"]["complete"] and not out("60")["validity"]["complete"]
