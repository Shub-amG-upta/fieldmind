"""M9-S124: a SECOND llama.cpp NPU server on the board (port 8084), beside bench.board's NPU lane (8080).

The command is bench.board.lane_command("npu", ...) with only the port and the log file changed, so the second server is
the same binary, model check, flags (-c 4096 -np 1 --cache-ram 0 -fit off -lv 4) and ND_LANE_ENV knobs as the first.
    python -m bench.nd_twoproc start <model.gguf> [pkg]  # ND_LANE_ENV as for bench.board; pkg default = the pin
    python -m bench.nd_twoproc log                       # the second server's startup log
`bench.board stop` stops both (it kills every llama-server by name).
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import board  # noqa: E402

PORT2 = 8084          # DESIGN (M9-S124): unused by every other lane (8080 npu, 8081 cpu, 8082 bev, 8083 gpu)
LOG2 = f"{board.DEVICE_LOGS}/lane_npu2.log"


def command2(model_file: str, nd_env=(), nd_args=(), pkg: str = board.DEVICE_PKG) -> str:
    cmd = board.lane_command("npu", model_file, pkg=pkg, nd_env=nd_env, nd_args=nd_args)
    old = f"--port {board.LANE_PORT['npu']}"
    if cmd.count(old) != 1:
        raise RuntimeError("could not find the NPU lane's port in its command")
    return cmd.replace(old, f"--port {PORT2}")


def start2(model_file: str, serial: str = "", pkg: str = board.DEVICE_PKG) -> dict:
    nd_env, nd_args = board.nd_knobs(os.environ.get("ND_LANE_ENV", ""), os.environ.get("ND_LANE_ARGS", ""))
    cmd = command2(model_file, nd_env, nd_args, pkg)
    sha = board.check_model(model_file, serial)
    board._adb("shell", f"mkdir -p {board.DEVICE_LOGS}", serial=serial)
    board._adb("shell", f"nohup sh -c '{cmd}' > {LOG2} 2>&1 &", serial=serial)
    board._adb("forward", f"tcp:{PORT2}", f"tcp:{PORT2}", serial=serial)
    return {"lane": "npu2", "started_laptop_time": board.laptop_time(), "command": cmd, "model_file": model_file,
            "model_sha256": sha, "board_log": LOG2, "url": f"http://localhost:{PORT2}"}


def main(argv=None) -> int:
    a = sys.argv[1:] if argv is None else argv
    if len(a) in (2, 3) and a[0] == "start":          # optional package folder (M9-S216: the newest master), default the pin
        print(json.dumps(start2(a[1], pkg=a[2] if len(a) == 3 else board.DEVICE_PKG), indent=1))
    elif a == ["log"]:
        print(board._adb("shell", f"cat {LOG2}").stdout)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
