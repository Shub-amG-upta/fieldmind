"""Leftover-server guard in bench.board (G, 2026-11-25; S's yes 2026-11-24 23:29).

Outcome tests on a faked board: each case reproduces one way M9-S175's SM8750 twin went wrong (W0_a's server outlived its
arm; W30_a / W60_a then could not bind port 8080 and were answered by the old server, ready_after_s 0.0) and checks that
start / stop now report it with a non-zero exit code, while a normal start / stop is unchanged.
"""
from __future__ import annotations

import subprocess
import types

import pytest

from bench import board


class FakeBoard:
    """Answers the adb shell commands the guard sends. pgrep_lane / pgrep_any are lists of successive replies."""

    def __init__(self, pgrep_lane=("",), pgrep_any=("",), log="srv listening on http://0.0.0.0:8080\n"):
        self.pgrep_lane, self.pgrep_any, self.log = list(pgrep_lane), list(pgrep_any), log
        self.calls: list[tuple] = []

    def _next(self, seq):
        return seq.pop(0) if len(seq) > 1 else seq[0]

    def adb(self, *args, serial="", timeout=60):
        self.calls.append(args)
        out = ""
        if args[0] == "shell":
            cmd = args[1]
            if cmd.startswith("pgrep -f"):
                out = self._next(self.pgrep_lane)
            elif cmd.startswith("pkill llama-server") or cmd.startswith("pgrep -l llama-server"):
                out = self._next(self.pgrep_any)
            elif cmd.startswith("cat "):
                out = self.log
        return types.SimpleNamespace(stdout=out, stderr="", returncode=0)


@pytest.fixture
def fake(monkeypatch):
    def make(health_before=False, ready=2.0, **kw):
        fb = FakeBoard(**kw)
        monkeypatch.setattr(board, "_adb", fb.adb)
        monkeypatch.setattr(board, "lane_health", lambda url: health_before)
        monkeypatch.setattr(board, "wait_health", lambda url, timeout_s=300: ready)
        monkeypatch.setattr(board, "check_model", lambda f, s="": "a" * 64)
        monkeypatch.setattr(board.time, "sleep", lambda s: None)
        return fb
    return make


MODEL = "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf"


def test_normal_start_is_ok_and_launches(fake):
    fb = fake()
    info, rc = board.guarded_start("npu", MODEL)
    assert rc == 0 and info["guard"] == "ok" and info["ready_after_s"] == 2.0
    assert any(a[0] == "shell" and "nohup" in a[1] for a in fb.calls), "the server was not launched"


def test_start_refused_when_a_server_already_holds_the_lane_port(fake):
    fb = fake(pgrep_lane=("19325\n19326\n",))
    info, rc = board.guarded_start("npu", MODEL)
    assert rc == 3 and info["guard"].startswith("refused") and "19325" in info["guard"]
    assert not any(a[0] == "shell" and "nohup" in a[1] for a in fb.calls), "a second server was launched"


def test_start_refused_when_the_forwarded_port_already_answers(fake):
    fb = fake(health_before=True)
    info, rc = board.guarded_start("npu", MODEL)
    assert rc == 3 and "already answers" in info["guard"]
    assert not any(a[0] == "shell" and "nohup" in a[1] for a in fb.calls)


def test_start_fails_when_ready_at_once(fake):
    fake(ready=0.0)                      # M9-S175 W30_a / W60_a
    info, rc = board.guarded_start("npu", MODEL)
    assert rc == 3 and "ready after 0.0 s" in info["guard"]


def test_start_fails_when_the_board_log_says_couldnt_bind(fake):
    fake(log="start: couldn't bind HTTP server socket, hostname: 0.0.0.0, port: 8080\n")   # M9-S175 W60_a
    info, rc = board.guarded_start("npu", MODEL)
    assert rc == 3 and "couldn't bind" in info["guard"]


def test_lane_pids_matches_the_lanes_own_port_and_not_itself(fake):
    fb = fake(pgrep_lane=("123\n",))
    assert board.lane_pids("cpu") == ["123"]
    cmd = [a[1] for a in fb.calls if a[0] == "shell"][-1]
    assert "--port 8081" in cmd and "[l]lama-server" in cmd


def test_stop_ok_when_the_server_goes(fake):
    fake(pgrep_any=("12710 llama-server", ""))   # still there right after pkill, gone one second later
    rec, rc = board.checked_stop(wait_s=5)
    assert rc == 0 and rec["still_running"] == ""


def test_stop_fails_loudly_when_a_server_stays(fake, monkeypatch):
    fake(pgrep_any=("12710 llama-server",))
    clock = iter(range(0, 1000))
    monkeypatch.setattr(board.time, "perf_counter", lambda: next(clock))
    rec, rc = board.checked_stop(wait_s=5)
    assert rc == 4 and "12710" in rec["still_running"]


def test_cli_exit_codes(tmp_path):
    """The module's CLI must turn a guard failure into a non-zero exit (nd_queue stops on it)."""
    src = open(board.__file__).read()
    assert "sys.exit(rc)" in src.split('sys.argv[1] == "start"')[1].split("elif")[0]
    assert "sys.exit(rc)" in src.split('sys.argv[1] == "stop"')[1].split("elif")[0]
