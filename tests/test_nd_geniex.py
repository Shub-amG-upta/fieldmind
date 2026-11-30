"""M9-S212 GenieX adapter: outcomes on geniex-bench's real stdout form; failures stay failures."""
import json
import subprocess

from bench import nd_genie, nd_genie_pair, nd_geniex as X

OK = ("[info] stop_reason=length\n[gen ]  with a dataset\n[gen ] \n[gen ] 1. kscmh\n"
      "[ok  ] cell  plugin=qairt device=npu(id=NPU) ngl=0 ttft=484.1ms prefill=2908.4tps decode=47.2tps gen=200 tok\n")
REQS = {"requests": [{"id": f"T1400_s{i}", "raw": True, "prompt": f"q{i}"} for i in range(6)]}


def board(monkeypatch, stdout, rc=0):
    sent = []

    def sh(serial, cmd, timeout=180.0):
        sent.append(cmd)
        return subprocess.CompletedProcess([], rc, stdout, "")
    monkeypatch.setattr(nd_genie, "_sh", sh)
    monkeypatch.setattr(X.GenieXBoard, "push_prompt", lambda self, t: True)
    return sent


def rows(tmp_path, monkeypatch, stdout, rc=0):
    sent = board(monkeypatch, stdout, rc)
    out = tmp_path / "p.jsonl"
    nd_genie_pair.run(REQS, {k: X.GenieXBoard("s", nd_genie_pair.PF[k]) for k in "AB"}, str(out), temp=lambda: {"cpu_max_c": 40.0}, steps=4)
    return [json.loads(x) for x in open(out)], sent


def test_reply_keeps_blank_lines_and_every_line(tmp_path, monkeypatch):
    r, sent = rows(tmp_path, monkeypatch, OK)
    assert len(r) == 8 and all(x["status"] == "ok" and x["reply"] == "with a dataset\n\n1. kscmh" for x in r)


def test_prompt_file_per_slot_greedy_and_cap(tmp_path, monkeypatch):
    r, sent = rows(tmp_path, monkeypatch, OK)
    gens = [c for c in sent if "geniex-bench" in c]
    assert all("-n 200 --temperature 0 " in c and "--device npu" in c for c in gens)
    assert {f for f in nd_genie_pair.PF.values() if any(f in c for c in gens)} == set(nd_genie_pair.PF.values())


def test_not_on_the_npu_is_a_failed_call(tmp_path, monkeypatch):
    r, _ = rows(tmp_path, monkeypatch, OK.replace("device=npu(id=NPU)", "device=cpu(id=CPU)"))
    assert all(x["status"] == "error" for x in r)


def test_truncated_output_is_a_failed_call(tmp_path, monkeypatch):
    r, _ = rows(tmp_path, monkeypatch, OK.split("[ok  ]")[0])
    assert all(x["status"] == "error" for x in r)


def test_nonzero_exit_is_a_failed_call(tmp_path, monkeypatch):
    r, _ = rows(tmp_path, monkeypatch, OK, rc=1)
    assert all(x["status"] == "error" for x in r)


def test_different_reply_text_is_seen(monkeypatch):
    assert X.gen_text(OK) != X.gen_text(OK.replace("kscmh", "kg/hr"))
