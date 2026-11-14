"""The conclusion-test boiler set (HANDOFF_CONCLUSION_TEST.md, reports/conclusion_test_build.md): new dev episodes with
new seeds, a held-out request file, and the prompts-only reading of mock replies."""
from __future__ import annotations

import dataclasses
import gzip
import json
from pathlib import Path

import pytest

from bench import echo_causes as C
from bench import echo_test as E
from data.generator import episode_build as B

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "reports/data"
CONC = DATA / "conclusion_requests_boiler.json"


def test_the_conclusion_catalogue_is_the_dev_fault_specs_with_new_seeds_and_nothing_else_changed():
    conc, dev = B.conclusion_catalogue(), [s for s in B.dev_catalogue() if s.family != "N"]
    assert len(conc) == len(dev) == 24
    fam = lambda specs: sorted(s.family for s in specs)   # noqa: E731
    assert fam(conc) == fam(dev) and set(fam(conc)) == set("ABCDE")
    for c, d in zip(conc, dev):
        assert c.episode_id == "dev2_" + d.episode_id[len("dev_"):]
        for f in dataclasses.fields(c):
            if f.name not in ("episode_id", "seed", "repeat_of"):
                assert getattr(c, f.name) == getattr(d, f.name), (c.episode_id, f.name)   # severities unchanged
    report = {s.seed for s in B.catalogue()}
    devs = {s.seed + o for s in B.dev_catalogue() for o in B.DEV_RETRY_OFFSETS}
    new = {s.seed + o for s in conc for o in B.DEV_RETRY_OFFSETS}
    assert not new & report and not new & devs                       # every seed and retry seed is new


def test_new_episodes_have_their_own_folder_and_count_as_dev():
    from bench import stage_monitor_multi as M
    assert M.episode_dir("dev2_A01_fcv_seize") == ROOT / "data/episodes_dev2/dev2_A01_fcv_seize"
    assert M.episode_dir("dev_A01_fcv_seize") == ROOT / "data/episodes_dev/dev_A01_fcv_seize"
    assert "data/episodes_dev2" in E.DEV_DIRS and "data/episodes" not in E.DEV_DIRS


def test_the_request_file_is_held_out_scored_and_new():
    d = json.loads(CONC.read_text())
    old = [json.loads((DATA / "echo_requests.json").read_text()), json.loads((DATA / "echo_4bit_requests.json").read_text())]
    rs = d["requests"]
    assert d["seed"] == 20261115 and d["held_out"] is True and d["refused"] == 0
    assert all(r["episode"].startswith("dev2_") and r["asset"] == "boiler" for r in rs)
    assert all(C._right(r, None)[1] is not None and not r["saved_replies"] for r in rs)
    assert not {r["episode"] for r in rs} & {r["episode"] for o in old for r in o["requests"]}
    assert not {r["prompt"] for r in rs} & {r["prompt"] for o in old for r in o["requests"]}
    assert [r["id"] for r in rs] == list(range(len(rs)))


def _run(tmp_path, prompt, reply, episode="dev2_A01_fcv_seize"):
    run = {"episode_id": episode, "backend": "mock",
           "ground_truth": {"asset": "boiler", "root_cause_id": "RCA-01", "fault_onset_t": 0, "tick_period_s": 30},
           "assessments": [{"tick": 50, "envelopes": [{"agent": "diagnostician", "status": "ok", "tick": 50,
                                                       "prompt": prompt, "raw_reply": reply}]}]}
    d = tmp_path / f"r{abs(hash(reply)) % 10 ** 8}"
    d.mkdir()
    (d / f"{episode}_multi.run.json.gz").write_bytes(gzip.compress(json.dumps(run).encode()))
    return str(d)


@pytest.fixture(scope="module")
def prompt():
    """A real prompt of the set with at least 2 fact lines and 2 case lines."""
    for r in json.loads(CONC.read_text())["requests"]:
        n_facts, n_cases, _ = E.line_counts(r["prompt"])
        if n_facts >= 2 and n_cases >= 2:
            return r["prompt"]


def test_a_mock_reply_with_descending_fact_lines_is_read_as_the_grammar_would_write_it(tmp_path, prompt):
    dev = {"dev2_A01_fcv_seize"}
    desc = '{"g": "A", "r": [[1, [2, 1]], [2, [2, 1]]], "sep": 1, "n": [], "x": [2, 1]}'
    ok = E.select([_run(tmp_path, prompt, desc)], 10, 0, dev=dev, mock_prompts=True)
    assert ok["refused"] == 0 and len(ok["requests"]) == 1
    assert E._mock_as_grammar_reply(desc, prompt) == '{"r":[[1,[1,2]],[2,[1,2]]],"sep":1,"n":[],"x":[1,2]}'


def test_a_mock_reply_the_grammar_cannot_accept_is_still_refused(tmp_path, prompt):
    dev = {"dev2_A01_fcv_seize"}
    n_facts, n_cases, _ = E.line_counts(prompt)
    too_many = json.dumps({"r": [[1, list(range(1, n_facts + 2))]], "sep": 1, "n": [], "x": []})   # a line not shown
    unshown_case = json.dumps({"r": [[n_cases + 1, [1]]], "sep": 1, "n": [], "x": []})
    for reply in (too_many, unshown_case):
        assert E.select([_run(tmp_path, prompt, reply)], 10, 0, dev=dev, mock_prompts=True)["refused"] == 1
