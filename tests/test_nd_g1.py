"""M9-G1 scorer (bench.nd_g1) and the two runner options it needs (bench.nd_genie --prompt-file / --wall).
Outcome tests on synthetic rows: each registered reading and each validity rule must be reachable and must fail when broken."""
from __future__ import annotations

import json

from bench import nd_g1, nd_genie

PROMPTS = [f"T1400_s{i}" for i in range(6)]


def rows(n_calls=300, odd_at=(), failed_at=(), start_c=70.0, t0=0.0, dt=10.0, wall=True):
    out = []
    for i in range(n_calls):
        pid = PROMPTS[i % 6]
        r = {"id": pid, "session": "x", "rep": i // 6, "runtime": "genie", "status": "ok", "reply": f"answer {pid}", "start_cpu_c": start_c,
             "latency_ms": 4000.0}
        if i in odd_at:
            r["reply"] = f"other {pid}"
        if i in failed_at:
            r |= {"status": "error", "reply": None}
        if wall:
            r |= {"t_start_s": t0 + i * dt, "t_end_s": t0 + i * dt + dt * 0.9}
        out.append(r)
    return out


def files(odd1=0, odd2=0, **kw):
    f = {"H1_a": rows(odd_at=range(10, 10 + odd1)), "H1_b": rows()}
    for a in ("H2_a", "H2_b"):
        f[f"{a}_p1"] = rows(odd_at=range(10, 10 + odd2), **kw)
        f[f"{a}_p2"] = rows(t0=3.0, **kw)
    return f


def test_no_effect_when_rates_match():
    r = nd_g1.read(files(odd1=2, odd2=4))      # 2 / ~596 vs 4 / ~1192: same rate
    assert all(r["validity"].values()) and r["reading"] == "no two-process effect shown"


def test_two_processes_raise_it():
    r = nd_g1.read(files(odd1=0, odd2=30))
    assert r["reading"] == "two processes raise Genie's variation" and r["p_two_sided"] < nd_g1.ALPHA


def test_two_processes_lower_it():
    r = nd_g1.read(files(odd1=40, odd2=0))
    assert r["reading"] == "two processes lower Genie's variation"


def test_invalid_when_processes_do_not_overlap():
    f = files(odd2=30)
    for a in ("H2_a", "H2_b"):
        f[f"{a}_p2"] = rows(t0=1e6)            # p2 runs long after p1: no concurrency
    r = nd_g1.read(f)
    assert r["validity"]["overlap"] is False and r["reading"].startswith("no reading")


def test_invalid_when_heat_not_held():
    f = files()
    f["H1_a"] = rows(start_c=90.0)
    f["H1_b"] = rows(start_c=90.0)
    r = nd_g1.read(f)
    assert r["validity"]["held"] is False and r["reading"].startswith("no reading")


def test_invalid_when_a_process_mostly_fails():
    f = files()
    f["H2_a_p2"] = rows(t0=3.0, failed_at=range(0, 40))
    r = nd_g1.read(f)
    assert r["validity"]["answered"] is False


def test_invalid_when_an_arm_file_is_missing():
    f = files()
    del f["H2_b_p2"]
    assert nd_g1.read(f)["validity"]["answered"] is False


def test_read_dir_ignores_temps_and_partial_files(tmp_path):
    for k, v in files(odd2=30).items():
        (tmp_path / f"{k}.jsonl").write_text("\n".join(json.dumps(x) for x in v))
    (tmp_path / "H1_a.temps.jsonl").write_text(json.dumps({"session": "H1_a", "call": 0}))
    (tmp_path / "H2_a_p1.partial.1200.jsonl").write_text(json.dumps(rows(odd_at=range(300))[0]))
    r = nd_g1.read_dir(tmp_path)
    assert set(r["per_file"]) == {"H1_a", "H1_b", "H2_a_p1", "H2_a_p2", "H2_b_p1", "H2_b_p2"}


class FakeBoard:
    def __init__(self, prompt_file):
        self.config, self.prompt_file, self.pushed = "c.json", prompt_file, []

    def sha256(self, name):
        return "s"

    def push_prompt(self, text):
        self.pushed.append(self.prompt_file)
        return True

    def generate(self, tag):
        return 0, "[BEGIN]: hello[END]", ""

    def profile(self, tag):
        return {}


def test_board_prompt_file_default_unchanged_and_settable():
    assert nd_genie.Board("x").prompt_file == nd_genie.PROMPT_FILE
    b = nd_genie.Board("x", prompt_file="_nd_genie_prompt_p2.txt")
    assert b.prompt_file == "_nd_genie_prompt_p2.txt"


def test_generate_command_uses_the_boards_own_prompt_file(monkeypatch):
    seen = []
    monkeypatch.setattr(nd_genie, "_sh", lambda serial, cmd, timeout=0: seen.append(cmd) or type("P", (), {"returncode": 0, "stdout": "", "stderr": ""})())
    nd_genie.Board("x", prompt_file="_nd_genie_prompt_p2.txt").generate("t")
    assert "--prompt_file _nd_genie_prompt_p2.txt" in seen[0]


def test_wall_times_only_when_asked(tmp_path):
    doc = {"requests": [{"id": "a", "prompt": "hi"}]}
    out1, out2 = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    nd_genie.run(doc, FakeBoard("p"), "S", 1, str(out1), temp=lambda: {"cpu_max_c": 40.0})
    clock = iter([100.0, 102.5])
    nd_genie.run(doc, FakeBoard("p"), "S", 1, str(out2), temp=lambda: {"cpu_max_c": 40.0}, wall=True, clock=lambda: next(clock))
    r1, r2 = json.loads(out1.read_text()), json.loads(out2.read_text())
    assert "t_start_s" not in r1 and (r2["t_start_s"], r2["t_end_s"]) == (100.0, 102.5)
