"""Board scripts run with PYTHONPATH unset and stamp laptop time (Phase 0b setup)."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from bench import board

ROOT = Path(__file__).resolve().parent.parent


def test_board_script_drops_pythonpath():
    env = dict(os.environ, PYTHONPATH="/nonexistent/qairt/lib/python")
    p = subprocess.run([sys.executable, "-m", "bench.board", "env"], cwd=ROOT,
                       env=env, capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout)["PYTHONPATH"] is None


def test_clean_env_has_no_pythonpath(monkeypatch):
    monkeypatch.setenv("PYTHONPATH", "/x")
    env = board.clean_env()
    assert "PYTHONPATH" not in env and env["PATH"] == os.environ["PATH"]


def test_adb_subprocess_gets_clean_env(monkeypatch):
    monkeypatch.setenv("PYTHONPATH", "/x")
    seen = {}

    def fake_run(cmd, **kw):
        seen.update(kw)
        return subprocess.CompletedProcess(cmd, 0, "cpu-0-0-0 31000\n", "")

    monkeypatch.setattr(board.subprocess, "run", fake_run)
    out = board.chip_temperature()
    assert "PYTHONPATH" not in seen["env"]
    # laptop time: ISO with a UTC offset, and the laptop's year, not the board's
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d{4}", out["t"])


def test_lanes_always_use_ctx_4096_np_1():
    # HUMAN DECISION 2026-10-03: -c 4096 -np 1 for every model and both lanes.
    import yaml
    for lane, model in (("npu", "a.gguf"), ("cpu", "b.gguf"), ("npu", "c.gguf")):
        cmd = board.lane_command(lane, model)
        assert " -c 4096 -np 1 " in cmd
        assert f"-m /data/local/tmp/llm/{model} " in cmd
    cfg = yaml.safe_load((ROOT / "configs/base.yaml").read_text())
    assert cfg["llm"]["llamaserver"]["ctx_size"] == 4096


def test_lane_command_env_and_offload():
    lib = "/data/local/tmp/llm/llama.cpp/lib"
    npu, cpu = board.lane_command("npu", "m.gguf"), board.lane_command("cpu", "m.gguf", threads=6)
    for cmd in (npu, cpu):
        # both variables on every launch; the folder holds libggml-htp-v75.so
        assert f"LD_LIBRARY_PATH={lib} " in cmd and f"ADSP_LIBRARY_PATH={lib} " in cmd
    assert "--device HTP0 -ngl 99" in npu and "--port 8080" in npu
    assert "--device none -ngl 0 -t 6" in cpu and "--port 8081" in cpu
    assert "HTP0" not in cpu
    # loader lines (type counts, offloaded layers, HTP0 buffer) need log level 4
    assert npu.endswith("-fit off --cache-ram 0 -lv 4") and cpu.endswith("-fit off --cache-ram 0 -lv 4")


def _fake_adb(sha_on_board):
    calls = []

    def fake(*args, serial="", timeout=60):
        calls.append(args)
        out = f"{sha_on_board}  /data/local/tmp/llm/x\n" if "sha256sum" in args[-1] else ""
        return subprocess.CompletedProcess(args, 0, out, "")
    return fake, calls


def test_lane_refuses_a_file_outside_the_manifest(monkeypatch):
    import pytest
    fake, calls = _fake_adb("0" * 64)
    monkeypatch.setattr(board, "_adb", fake)
    # the old impure file still on the board, reached by a relative path
    with pytest.raises(board.ModelNotAllowed):
        board.start_lane("npu", "../geniex/models/Llama-3.2-3B-Instruct-Q4_0.gguf")
    assert not any("llama-server" in a[-1] for a in calls)      # nothing was launched


def test_lane_refuses_a_wrong_sha256_and_accepts_the_right_one(monkeypatch):
    import pytest
    name = "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf"
    fake, calls = _fake_adb("f" * 64)
    monkeypatch.setattr(board, "_adb", fake)
    with pytest.raises(board.ModelNotAllowed):
        board.start_lane("npu", name)
    assert not any("llama-server" in a[-1] for a in calls)
    fake, calls = _fake_adb(board.CANDIDATES[name])
    monkeypatch.setattr(board, "_adb", fake)
    info = board.start_lane("npu", name)
    assert info["model_sha256"] == board.CANDIDATES[name]
    assert any("llama-server" in a[-1] for a in calls)


def test_log_level_is_optional():
    assert " -lv " not in board.lane_command("npu", "m.gguf", log_level=None)
    assert board.lane_command("npu", "m.gguf", log_level=None).endswith("-fit off --cache-ram 0")


def test_every_lane_and_model_has_the_host_prompt_cache_off():
    # HUMAN DECISION 2026-10-03: --cache-ram 0 on every lane, every model
    for lane in ("npu", "cpu"):
        for model in board.CANDIDATES:
            for lv in (4, None):
                assert " --cache-ram 0" in board.lane_command(lane, model, log_level=lv)


def test_gpu_lane_offloads_to_opencl_on_its_own_port():
    """#59: the Adreno GPU lane, same flags as the others, OpenCL device, port 8083 (8082 is bev)."""
    gpu = board.lane_command("gpu", "m.gguf")
    assert "--device GPUOpenCL -ngl 99" in gpu and "--port 8083" in gpu
    assert " -c 4096 -np 1 " in gpu and gpu.endswith("-fit off --cache-ram 0 -lv 4")
    assert "HTP0" not in gpu and board.LANE_PORT["gpu"] not in (board.LANE_PORT["npu"], board.LANE_PORT["cpu"], 8082)


def test_context_override_only_2048_and_after_the_default():
    from bench import board
    cmd = board.lane_command("npu", "x.gguf", nd_args=["-c", "2048"])
    assert cmd.index("-c 4096") < cmd.index("-c 2048")          # the last -c wins in llama-server
    import pytest
    for bad in ("4096", "1024", "8192"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_args=["-c", bad])
    assert "-c 2048" not in board.lane_command("npu", "x.gguf")  # the default stays 4096


def test_hmx_cap_env_allowed_only_as_a_small_integer():
    from bench import board
    import pytest
    assert "ND_HMX_NHVX=3 " in board.lane_command("npu", "x.gguf", nd_env=["ND_HMX_NHVX=3"])
    for bad in ("ND_HMX_NHVX=0", "ND_HMX_NHVX=12", "ND_HMX_NHVX=3;rm", "ND_HMX=3"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_env=[bad])


def test_hmx_match_env_allowed_only_as_attn_or_ffn():
    from bench import board
    import pytest
    cmd = board.lane_command("npu", "x.gguf", nd_env=["ND_HMX_NHVX=1", "ND_HMX_MATCH=ffn"])
    assert "ND_HMX_NHVX=1 " in cmd and "ND_HMX_MATCH=ffn " in cmd
    assert "ND_HMX_MATCH=attn " in board.lane_command("npu", "x.gguf", nd_env=["ND_HMX_MATCH=attn"])
    for bad in ("ND_HMX_MATCH=", "ND_HMX_MATCH=output", "ND_HMX_MATCH=ffn;rm", "ND_HMX_MATCH=attn ffn", "ND_HMX_MATCH=ATTN"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_env=bad.split())


def test_hmx_inline_env_allowed_only_as_stage_names():
    from bench import board
    import pytest
    for ok in ("ND_HMX_INLINE=out", "ND_HMX_INLINE=act+deq+out", "ND_HMX_INLINE=deq+act"):
        assert ok + " " in board.lane_command("npu", "x.gguf", nd_env=[ok])
    for bad in ("ND_HMX_INLINE=", "ND_HMX_INLINE=all", "ND_HMX_INLINE=out;rm", "ND_HMX_INLINE=out+", "ND_HMX_INLINE=act+deq+out+act"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_env=[bad])


def test_read_cap_env_allowed_only_as_a_small_integer():
    from bench import board
    import pytest
    assert "ND_READ_NHVX=1 " in board.lane_command("npu", "x.gguf", nd_env=["ND_READ_NHVX=1"])
    for bad in ("ND_READ_NHVX=0", "ND_READ_NHVX=9", "ND_READ_NHVX=1;rm", "ND_READ=1"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_env=[bad])


def test_npu_sessions_env_allowed_only_as_a_small_integer_and_8b_listed():
    """7.6: GGML_HEXAGON_DEVICES (two NPU sessions for the 8B) passes only as 1-4; the 8B is a listed candidate."""
    from bench import board
    import pytest
    assert "GGML_HEXAGON_DEVICES=2 " in board.lane_command("npu", "x.gguf", nd_env=["GGML_HEXAGON_DEVICES=2"])
    for bad in ("GGML_HEXAGON_DEVICES=0", "GGML_HEXAGON_DEVICES=5", "GGML_HEXAGON_DEVICES=HTP0,HTP1", "GGML_HEXAGON_DEVICES=2;x"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_env=[bad])
    assert board.CANDIDATES["Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf"].startswith("cc8f3ba7")


def test_host_port_offset_moves_only_the_laptop_side(monkeypatch):
    """A second device must not take over the board's laptop port 8080 (G, 19 Nov)."""
    calls = []
    monkeypatch.setattr(board, "_adb", lambda *a, **k: calls.append(a) or subprocess.CompletedProcess(a, 0, "", ""))
    monkeypatch.setattr(board, "check_model", lambda *a, **k: "sha")
    monkeypatch.setenv("ND_HOST_PORT_OFFSET", "10")
    out = board.start_lane("npu", "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", serial="x")
    assert ("forward", "tcp:8090", "tcp:8080") in calls
    assert out["url"] == "http://localhost:8090"
    monkeypatch.delenv("ND_HOST_PORT_OFFSET")
    calls.clear()
    out = board.start_lane("npu", "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", serial="x")
    assert ("forward", "tcp:8080", "tcp:8080") in calls and out["url"] == "http://localhost:8080"
    monkeypatch.setenv("ND_HOST_PORT_OFFSET", "1")
    import pytest
    with pytest.raises(SystemExit):
        board.start_lane("npu", "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", serial="x")


def test_parallel_slots_only_2_and_after_the_default():
    """7.3: -np 2 is the one allowed override (Shubham's exception), placed after the default -np 1 so it wins."""
    from bench import board
    import pytest
    cmd = board.lane_command("npu", "x.gguf", nd_args=["-np", "2"])
    assert cmd.index("-np 1") < cmd.index("-np 2")
    for bad in ("1", "3", "4"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_args=["-np", bad])
    assert "-np 2" not in board.lane_command("npu", "x.gguf")


def test_slot_save_path_only_the_fixed_folder():
    """2.7 (M9-S111): --slot-save-path is allowed only with the fixed board folder (needed for slot erase)."""
    from bench import board
    import pytest
    cmd = board.lane_command("npu", "x.gguf", nd_args=["--slot-save-path", "/data/local/tmp/llm/nd_slots/"])
    assert "--slot-save-path /data/local/tmp/llm/nd_slots/" in cmd
    for bad in ("/data/local/tmp/", "/sdcard/x/", "../nd_slots/"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_args=["--slot-save-path", bad])
    assert "--slot-save-path" not in board.lane_command("npu", "x.gguf")


def test_device_override_only_two_npu_sessions():
    """7.6 (M9-S112): --device may only become HTP0,HTP1 (two NPU sessions), after the lane's own --device."""
    from bench import board
    import pytest
    cmd = board.lane_command("npu", "x.gguf", nd_args=["--device", "HTP0,HTP1"])
    assert cmd.index("--device HTP0 ") < cmd.index("--device HTP0,HTP1")
    for bad in ("none", "HTP1", "GPUOpenCL", "HTP0,HTP1,HTP2"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_args=["--device", bad])
    assert "HTP0,HTP1" not in board.lane_command("npu", "x.gguf")


def test_wq_env_allowed_only_as_one():
    from bench import board
    import pytest
    for ok in ("ND_WQ_ONCE=1", "ND_WQ_CBAR=1"):
        assert ok + " " in board.lane_command("npu", "x.gguf", nd_env=[ok])
    for bad in ("ND_WQ_ONCE=0", "ND_WQ_ONCE=", "ND_WQ_CBAR=2", "ND_WQ_ONCE=1;rm", "ND_WQ_CBAR=on", "ND_WQ_ONCE=11"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_env=[bad])


def test_wqsel2_env():
    from bench import board
    import pytest
    for ok in ("ND_HMX_MATCH=token_embd", "ND_HMX_MATCH=ffn+token_embd", "ND_HMX_MATCH=attn+ffn", "ND_WQ_SELFTEST=1"):
        assert ok + " " in board.lane_command("npu", "x.gguf", nd_env=[ok])
    for bad in ("ND_HMX_MATCH=ffn+", "ND_HMX_MATCH=ffn+output", "ND_HMX_MATCH=ffn+attn+token_embd+ffn", "ND_WQ_SELFTEST=2",
                "ND_HMX_MATCH=ffn;rm"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_env=[bad])


def test_line_env_one_or_two_named_handoffs():
    from bench import board
    import pytest
    for ok in ("ND_LINE=out", "ND_LINE=deq", "ND_LINE=dma", "ND_LINE=act", "ND_LINE=unl", "ND_LINE=hmw", "ND_LINE=deq+out"):
        assert ok + " " in board.lane_command("npu", "x.gguf", nd_env=[ok])
    for bad in ("ND_LINE=", "ND_LINE=out+", "ND_LINE=copy", "ND_LINE=deq+out+dma", "ND_LINE=out;rm -rf /", "ND_LINE=OUT"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_env=[bad])


def test_nopipe_keephvx_and_wait_length():
    from bench import board
    import pytest
    for ok in ("ND_NOPIPE=1", "ND_HMX_KEEPHVX=1", "ND_LINE_US=1", "ND_LINE_US=30", "ND_LINE_US=100", "ND_LINE_US=255"):
        assert ok + " " in board.lane_command("npu", "x.gguf", nd_env=[ok])
    cmd = board.lane_command("npu", "x.gguf", nd_env=["ND_LINE=out", "ND_LINE_US=60"])
    assert "ND_LINE=out " in cmd and "ND_LINE_US=60 " in cmd
    for bad in ("ND_NOPIPE=0", "ND_NOPIPE=2", "ND_HMX_KEEPHVX=yes", "ND_LINE_US=0", "ND_LINE_US=256", "ND_LINE_US=030", "ND_LINE_US=1000"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_env=[bad])


def test_dmsync_only_one():
    from bench import board
    import pytest
    assert "ND_DMSYNC=1 " in board.lane_command("npu", "x.gguf", nd_env=["ND_DMSYNC=1"])
    for bad in ("ND_DMSYNC=0", "ND_DMSYNC=2", "ND_DMSYNC=yes", "ND_DMSYNC="):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_env=[bad])


def test_taskset_only_the_two_core_classes_and_before_the_binary():
    """1.6 (M9-S163): ND_TASKSET allows only 03 (cpu0-1) and 1c (cpu2-4) of the SM8650; it becomes a taskset prefix on the server."""
    from bench import board
    import pytest
    for m in ("03", "1c"):
        cmd = board.lane_command("npu", "x.gguf", nd_env=[f"ND_TASKSET={m}"])
        assert f"taskset {m} ./bin/llama-server" in cmd and "ND_TASKSET" not in cmd
    for bad in ("80", "ff", "0x1c", "1C", "00", ""):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_env=[f"ND_TASKSET={bad}"])
    assert "taskset" not in board.lane_command("npu", "x.gguf")


def test_stale_detector_switches_m9_s177():
    for e in ("ND_STALE=1", "ND_STALE_SELFTEST=1"):
        assert e + " " in board.lane_command("npu", "x.gguf", nd_env=[e])
    import pytest
    for bad in ("ND_STALE=0", "ND_STALE=2", "ND_STALE=yes", "ND_STALE=", "ND_STALE_SELFTEST=0"):
        with pytest.raises(ValueError):
            board.lane_command("npu", "x.gguf", nd_env=[bad])
