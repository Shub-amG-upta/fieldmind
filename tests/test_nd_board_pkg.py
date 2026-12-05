"""bench.board package folders (module 3): the pinned package or an nd_m3 build, nothing else."""
from __future__ import annotations

import pytest

from bench import board


def test_default_lane_command_uses_the_pinned_package():
    cmd = board.lane_command("npu", "m.gguf")
    assert cmd.startswith(f"cd {board.DEVICE_PKG} && LD_LIBRARY_PATH={board.DEVICE_PKG}/lib "
                          f"ADSP_LIBRARY_PATH={board.DEVICE_PKG}/lib ./bin/llama-server ")


def test_an_nd_build_folder_is_used_for_every_path():
    pkg = board.ND_BUILDS + "/fix-c479922"
    cmd = board.lane_command("cpu", "m.gguf", pkg=pkg)
    assert cmd.count(pkg) == 3 and board.DEVICE_PKG not in cmd


@pytest.mark.parametrize("pkg", ["/data/local/tmp/llm/other", board.ND_BUILDS, board.ND_BUILDS + "x/a",
                                 "/data/local/tmp/llm"])
def test_any_other_folder_is_refused(pkg):
    with pytest.raises(SystemExit, match="neither"):
        board.lane_command("npu", "m.gguf", pkg=pkg)
