"""
Board helpers for runs that use the QIDK's llama-server lanes (Phase 0b).
Host side only: shells out to adb and talks HTTP to the forwarded lanes.

  chip_temperature()       every thermal zone (type, degC), plus the max over
                           CPU-named and NPU-named zones. Zones are discovered on
                           the board, not assumed.
  lane_health(url)         True when llama-server's /health says ok.
  lane_speed(url, prompt)  one call; prefill/decode tok/s from the server's own
                           `timings` block (never estimated).
  decode_rate_wallclock()  decode tok/s from CLIENT wall clock by differencing
                           two calls that differ only in max_tokens: an
                           independent route to the same quantity, used to
                           re-derive the server's predicted_per_second.

  .venv/bin/python -m bench.board temp
  .venv/bin/python -m bench.board speed http://localhost:8080 [prompt_file]
  .venv/bin/python -m bench.board env      (what the board scripts run with)
  .venv/bin/python -m bench.board start npu <model.gguf>   (also: cpu)
  .venv/bin/python -m bench.board log npu
  .venv/bin/python -m bench.board stop
  .venv/bin/python -m bench.board start bev <bev gguf> [cpu]   (bev-decide, port 8082)
  .venv/bin/python -m bench.board log bev
  .venv/bin/python -m bench.board stop bev

Two host rules for every board script (bench.board, bench.probe_device):
  * PYTHONPATH is unset. This laptop exports PYTHONPATH into the QAIRT SDK's
    python folder, which can shadow or satisfy imports the venv should own.
    drop_pythonpath() re-executes the interpreter without it; clean_env() is
    the environment handed to every adb subprocess.
  * Timestamps are LAPTOP time (laptop_time()). The board's clock is wrong
    (it read 2023-09-20 on 2026-10-03), so board time is never logged.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.request


_SERIAL: str | None = None


def board_serial() -> str | None:
    """The one real board on adb (state 'device', not an 'emulator-*' entry), or None.
    adb treats any local process listening on 5555-5585 as an emulator (on the QIDK
    laptop VS Code listens on 5567, giving a flapping 'emulator-5566 offline'); with
    two entries every un-targeted adb command fails with 'more than one device'."""
    try:
        out = subprocess.run(["adb", "devices"], capture_output=True, text=True,
                             env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"}).stdout
    except FileNotFoundError:            # no adb on this host (mock runs off the laptop): no board
        return None
    real = [l.split()[0] for l in out.splitlines()[1:]
            if l.strip().endswith("device") and not l.startswith("emulator-")]
    return real[0] if len(real) == 1 else None


def clean_env() -> dict:
    """The host environment minus PYTHONPATH; pass as env= to every subprocess.
    Pins ANDROID_SERIAL to the one real board (unless already set), so adb commands
    never fail on a phantom emulator entry."""
    global _SERIAL
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    if "ANDROID_SERIAL" not in env:
        if _SERIAL is None:
            _SERIAL = board_serial()
        if _SERIAL:
            env["ANDROID_SERIAL"] = _SERIAL
    return env


def drop_pythonpath() -> None:
    """Re-execute this interpreter without PYTHONPATH if it is set. Call first
    thing in a board script's __main__; a no-op once it is unset."""
    if "PYTHONPATH" in os.environ:
        os.execve(sys.executable, [sys.executable] + sys.orig_argv[1:], clean_env())


def laptop_time() -> str:
    """ISO local time with UTC offset, from the laptop's clock."""
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")

# Qualcomm thermal zone type names: CPU clusters are cpu*/cpuss*; the Hexagon
# NPU/DSP shows as nsp*, cdsp*, q6* depending on the kernel. Recorded raw too.
_CPU_KEYS = ("cpu",)
_NPU_KEYS = ("nsp", "cdsp", "q6", "npu")

_ZONE_CMD = ('for z in /sys/class/thermal/thermal_zone*; do '
             'echo "$(cat $z/type 2>/dev/null) $(cat $z/temp 2>/dev/null)"; done')


# ---- llama-server lanes -----------------------------------------------------
# Where the pinned llama.cpp Android package and the GGUFs live on the board
# (pushed in the Phase 0b board setup; reports/phase0b_board_setup.md).
DEVICE_PKG = "/data/local/tmp/llm/llama.cpp"
# nondeterminism paper, module 3: non-pinned builds, one folder per build, never DEVICE_PKG
ND_BUILDS = "/data/local/tmp/llm/nd_m3"
DEVICE_MODELS = "/data/local/tmp/llm"
DEVICE_LOGS = "/data/local/tmp/llm/logs"

# HUMAN DECISION 2026-10-03: llama-server is ALWAYS launched with -c 4096 -np 1,
# the same for every model and both lanes. The single-agent prompt is ~2484
# tokens and context size changes NPU speed, so it is fixed, never per-model.
CTX_SIZE = 4096
N_PARALLEL = 1

LANE_PORT = {"npu": 8080, "cpu": 8081, "gpu": 8083}   # gpu: #59 (Adreno via OpenCL, libggml-opencl.so); 8082 is bev

# Log level for timed calls. RULE (human, fixed before the measurement): if
# -lv 4 lowers prefill or decode tok/s by more than 5% (calls 2-3 of each
# launch), use it only for a one-off offload-confirmation launch per model;
# otherwise keep -lv 4 everywhere. MEASURED 2026-10-03 on the pure 3B, NPU lane
# (logs/smoke_C.json): prefill 898.6 vs 899.4 tok/s (-0.09%), decode 16.23 vs
# 16.01 tok/s (+1.37%). Neither is lowered by more than 5%: -lv 4 EVERYWHERE.
TIMED_LOG_LEVEL: int | None = 4

# The only model files a lane may load: the Phase 0b candidates, built by
# bench/build_candidate_gguf.sh (every matrix Q4_0, token embedding and output
# Q8_0). start_lane() checks the file's sha256 ON THE BOARD against this table
# before launching, so the old impure file still on the board can never be
# loaded by accident. Values: reports/phase0b_board_setup.md.
CANDIDATES = {
    "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf":
        "5aa3ece50ab33d09a7181888a75f8755f924c662dc99626e7f45440adfeadcdb",
    # 7.6 (19 Nov): Llama 3.1 8B by the pinned recipe; 5,051,115,200 B. Built on G's Mac 12 Nov (results/echo/RUNLOG.txt,
    # bc-runs) and rebuilt from unsloth/Meta-Llama-3.1-8B-Instruct @ a2856192 on S's laptop 13 Nov with the same sha256
    # (~/fieldmind-build/gguf/RUNLOG_q8_builds.txt). Needs two NPU sessions (GGML_HEXAGON_DEVICES=2): ~5.4 GiB on HTP.
    "Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf":
        "cc8f3ba748a7722fb10bf7ef952c61c031a284d9317cec215ed1a6ba595ee4a6",
    "Qwen3-1.7B-Q4_0-pure-embq8.gguf":
        "4a4ebf10354822c45dfa38b9248a42a59ebae53c0ad992147b881dd7ed09c56c",
    "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf":
        "3a229fece56839877093042f0699939d9c4a65691dda81999f80ff27dae2cc5f",
    "Qwen2.5-0.5B-Instruct-Q4_0-pure-embq8.gguf":
        "00d3bb3f9210f132ef246cc5db2a7d8c9f8b63785679a95aef3558875b50e341",
    # nondeterminism paper, module 2 (8-bit arm): the same 3B, every matrix Q8_0 (`llama-quantize --pure ... Q8_0` from
    # the 16-bit conversion at the pinned commit); identical sha256 on Gagan's and Shubham's Macs (echo-test M2)
    # nondeterminism paper #30 (M9-S73): Cai et al.'s model, microsoft/Phi-3.5-mini-instruct, the Phase 0b recipe
    # (bench/build_candidate_gguf.sh at 99b95488c; every matrix Q4_0, embedding + output Q8_0; gguf_types OK), 18 Nov
    "Phi-3.5-mini-instruct-Q4_0-pure-embq8.gguf":
        "952d95c215941c5248c4234666961ed7375952df451d166c8e058fa75fd0c081",
    "Llama-3.2-3B-Instruct-Q8_0-pure.gguf":
        "d91f61aba2e998c3fbfb46a4cd0710e8ed4c9b9fca2d4290f6dfc80ad0738fc2",
    # nondeterminism paper, M9-S179 (weight format x model): the same recipe at Q8_0 (every matrix Q8_0, `llama-quantize --pure`,
    # RUNLOG_q8_builds.txt, 13 Nov, same source revisions as the Q4_0 files); sha256 from the pendrive's SHA256SUMS, re-hashed 25 Nov
    "Qwen2.5-0.5B-Instruct-Q8_0-pure.gguf":
        "4e54d3d6d0ae447f3146fb5e6ac5af6895b78a7c071a7ffa44fc1573d2ee256d",
    "gemma-3-1b-it-qat-Q8_0-pure.gguf":
        "ec573a51c782d592db2082f5dc7c8f40c9264527cde32d5dda6b1594b3ec300f",
    "Qwen3-1.7B-Q8_0-pure.gguf":
        "65bb9528644297a1e7ce8e749c866a6003e924739339c2bcff1fb7b10b6d96b3",
    # M9-S179 (C): the same gemma-3-1b-it-qat source at F16 (bench/build_f16_gemma3_1b.sh, 25 Nov: unsloth/gemma-3-1b-it-qat @ 82120d4d, 16-bit
    # conversion then `llama-quantize --override-kv tokenizer.ggml.eos_token_id=int:1 ... F16`; 183 F16 matrices + 157 F32 norms (bench.gguf_types);
    # its tensor data equals the Q8_0 file's source: a Q8_0 rebuilt from it has weight_data_sha256 976fddfc... = the 13 Nov Q8_0 file's)
    # M9-S226 (1 Dec): F16 of the core models from the same source revisions (bench/build_f16_s226.sh, host 99b95488c;
    # 16-bit conversion sha256 equal to RUNLOG_q8_builds.txt where logged)
    "Qwen2.5-0.5B-Instruct-F16.gguf":
        "292bc382b832908d8110acdc072bde696c3caa866e0fd81e0be1daf3d95d497c",
    "Qwen3-1.7B-F16.gguf":
        "6c9ed5485ede06ddf0adbcafdc381f43f5e8343850ad61e5218ce530e37c3197",
    "Llama-3.2-1B-Instruct-F16.gguf":
        "ee632fc363516565d52a65a5a9902035c16f09b0dbdbc1a85ad289f00d085a24",
    "Llama-3.2-1B-Instruct-Q8_0-pure.gguf":
        "9ae56e1d682502150d27b0176371d8c372f70f91d3f426c4189c8ed8250ec89c",
    "Llama-3.2-3B-Instruct-F16.gguf":
        "088cc18093015ff0970438e4f97a5f93a22208d09f481221fee6808a743b0cd5",
    "gemma-3-1b-it-qat-F16.gguf":
        "d97c8071d8303260bcb962e2473b9a746e7d4000718a9a5776e51de40024306a",
    # nondeterminism paper, #27 model sweep (M9-S46): bench/build_sweep_models.sh, Phase 0b recipe, host llama.cpp 99b95488c;
    # sha256 from results/nd/m9_sweep_models/<name>.json (re-checked by bench/fix_sweep_records.py)
    "Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf":
        "e98128a58563d115801200e1a4d2099fb72beb5c7151357d4b9b96cddb92bbe5",
    # M9-S194 (27 Nov): F16 made from the Q4_0 above (same weight values), host llama-quantize 99b95488c
    # `--allow-requantize <q4> <f16> F16`, 2357 MiB; amendment M9-S194 in reports/nd/m9_cause_prereg.md
    "Llama-3.2-1B-Instruct-F16-from-q4.gguf":
        "17fc197bc4dd7231ddb5b7bef4aab2ae64c9b46e75470724e27299c6e5647e85",
    # M9-S200 file b (27 Nov): Q4_K_M made from the registered 3B Q4_0 (5aa3ece5...) by the pinned host llama-quantize 99b95488c
    # `--allow-requantize ... Q4_K_M`, 2,019,377,376 B; S and G made it separately and got the same sha256
    "Llama-3.2-3B-Instruct-Q4_K_M-from-q4.gguf":
        "cb86f38de3c32274c2a38960bae448d51eab4e283ac86eb3391b24d69e45952f",
    # M9-S200 file a (28 Nov): the community bartowski Llama-3.2-3B-Instruct-Q4_0.gguf already on the SM8650 in
    # /data/local/tmp/geniex/models (1,921,909,280 B), reached by a symlink; sha256 read on the board 28 Nov 03:5x (S200 run note 1)
    "Llama-3.2-3B-Instruct-Q4_0-bartowski.gguf":
        "4d491003bf6b470e4d04233824c5c939b76d6c81974ba17a3ff207343e1d8e85",
    "Qwen2.5-1.5B-Instruct-Q4_0-pure-embq8.gguf":
        "db159d3980c65f0dd31f489158d059fd2c5efd1dc5520ceb48d52209840e5ebd",
    "Qwen3-0.6B-Q4_0-pure-embq8.gguf":
        "77da93aa8cadd37adcb93d8b4bcf215138cb8993bc6a53015b3d16e93ee49fcd",
    "SmolLM2-1.7B-Instruct-Q4_0-pure-embq8.gguf":
        "a07eb227eeb2e20c0096a759be6934db05776bb77f080962d532d3436b3b1150",
    "gemma-2-2b-it-Q4_0-pure-embq8.gguf":
        "d8ac329d3e5bbbb5f9d226800ad61b7c01a8d56724584f0c5909d168ccff598c",
    "Qwen2.5-3B-Instruct-Q4_0-pure-embq8.gguf":
        "85ba08bd4424db8968ef9b17de8409c72f9da16f3adcac58cc84077a26cb9038",
    # M9-S168 / S169 size-law forward test: bench/build_s168_models.sh, Phase 0b recipe, host llama.cpp 99b95488c, 23 Nov
    # (allenai/OLMo-2-0425-1B-Instruct @ 48d788eca847; record results/nd/m9_s168_models/OLMo-2-0425-1B-Instruct.json)
    "OLMo-2-0425-1B-Instruct-Q4_0-pure-embq8.gguf":
        "39a4c7b5c5a29626b42eaf4b8c405aa35173d7c6478017301693ec2580f7f4ac",
    "granite-3.3-2b-instruct-Q4_0-pure-embq8.gguf":   # ibm-granite/granite-3.3-2b-instruct @ 707f574c6205
        "2c5388bda39d9c9a4be34476a5c36741b25d9abcf2740dc8da90e0e09870143a",
}


class ModelNotAllowed(RuntimeError):
    pass


def board_sha256(model_file: str, serial: str = "") -> str:
    out = _adb("shell", f"sha256sum {DEVICE_MODELS}/{model_file}", serial=serial,
               timeout=300).stdout.split()
    return out[0] if out else ""


def check_model(model_file: str, serial: str = "") -> str:
    """Raise unless model_file is a known candidate AND its sha256 on the board
    equals the recorded one. Returns the sha256."""
    want = CANDIDATES.get(model_file)
    if want is None:
        raise ModelNotAllowed(f"{model_file!r} is not in bench.board.CANDIDATES")
    got = board_sha256(model_file, serial)
    if got != want:
        raise ModelNotAllowed(f"{model_file}: board sha256 {got or '(missing)'} != {want}")
    return got


# ---- nondeterminism paper, module 9: one backend setting changed per server start ----
# Only Hexagon backend variables (read by ggml-hexagon.cpp at the pinned commit) and a few
# server flags may be changed; values are plain numbers or on/off/auto, so nothing can be
# injected into the board shell. Unset (the default) = the standard lane command, unchanged.
_ND_ENV_RE = re.compile(r"^GGML_HEXAGON_(NHVX|NHMX|MM_SELECT|FA_SELECT|OPFUSION|OPBATCH|OPQUEUE|HOSTBUF)=[0-9]{1,4}$"
                         # M9-19 hash probe only: trace mode (3) and its buffer size; other profile modes stay refused
                         r"|^GGML_HEXAGON_PROFILE=3$|^GGML_HEXAGON_OPTRACE=[0-9]{1,5}$"
                         # M9-S83 (#67, pin-hmxcap only): cap the HVX threads of HMX matmuls
                         r"|^ND_HMX_NHVX=[1-8]$"
                         # M9-S135 (11.5, pin-hmxsel only): limit that cap to weights named attn* or ffn*
                         r"|^ND_HMX_MATCH=(attn|ffn|token_embd)(\+(attn|ffn|token_embd)){0,2}$"   # M9-S157 (pin-wqsel2): '+'-joined parts
                         # M9-S137 (11.5b, pin-hmxinl only): run these HMX-matmul stages with one thread
                         r"|^ND_HMX_INLINE=(act|deq|out)(\+(act|deq|out)){0,2}$"
                         # M9-S152 / S153 (11.41, pin-wqonce only): a worker never re-visits a task; consumer-side syncht
                         r"|^ND_WQ_ONCE=1$|^ND_WQ_CBAR=1$|^ND_WQ_SELFTEST=1$"
                         # M9-S165 / S166 (11.46, pin-line only): one wait / HMX release at the named hand-offs
                         r"|^ND_LINE=(dma|deq|out|act|unl|hmw)(\+(dma|deq|out|act|unl|hmw)){0,1}$"
                         # M9-S171 / S172 (pin-nopipe only): synchronous HMX loop; HMX thread keeps HVX; ND_LINE wait length 1-255 us
                         r"|^ND_NOPIPE=1$|^ND_HMX_KEEPHVX=1$|^ND_LINE_US=([1-9]|[1-9][0-9]|1[0-9][0-9]|2[0-4][0-9]|25[0-5])$"
                         # M9-S174 (pin-dmsync only): dmsyncht after every DMA pop
                         r"|^ND_DMSYNC=1$"
                         # M9-S177 (pin-stale only): re-read the HMX output after each copy and count differences; its positive control
                         r"|^ND_STALE=1$|^ND_STALE_SELFTEST=1$"
                         r"|^GGML_HEXAGON_DEVICES=[1-4]$"   # 7.6: split a model over 1-4 NPU sessions (pinned build reads it)
                         # M9-S88 (1.1, pin-readcap only): cap the HVX threads of every op in reading-pass graphs
                         r"|^ND_READ_NHVX=[1-8]$"
                         # M9-S163 (1.6, S 23 Nov): pin the whole server process (every thread) with taskset; masks = the SM8650's
                         # cpu0-1 (2.27 GHz) and cpu2-4 (3.15 GHz), cpuinfo_max_freq read from the board 23 Nov
                         r"|^ND_TASKSET=(03|1c)$")
# "-c": only 2048, for M9-S79 (Shubham 18 Nov 22:22: the context exception for the Phi -c 2048 control run only;
# the human rule keeps -c 4096 everywhere else). Appended after the default -c 4096, and llama-server keeps the last.
# "-np": only 2, for 7.3 (Shubham 20 Nov 20:59: two parallel slots as an exception to the -np 1 rule, for 7.3 only).
# "--slot-save-path": only the fixed board folder, for 2.7 (M9-S111, G 21 Nov): llama-server accepts POST /slots/0?action=erase
# only when started with a save path; nothing is saved (erase only).
_ND_ARG_VALUES = {"-fa": ("on", "off", "auto"), "-ub": None, "-b": None, "-c": ("2048",), "-np": ("2",),
                  "--slot-save-path": ("/data/local/tmp/llm/nd_slots/",),
                  # 7.6 (M9-S112, G 21 Nov): an 8B split over two NPU sessions (with GGML_HEXAGON_DEVICES=2); appended after the
                  # lane's own --device, and llama-server keeps the last
                  "--device": ("HTP0,HTP1",)}


def nd_knobs(env: str = "", args: str = "") -> tuple[list[str], list[str]]:
    """Parse ND_LANE_ENV ("GGML_HEXAGON_NHVX=1 ...") and ND_LANE_ARGS ("-fa off -ub 32").
    Raises ValueError on anything outside the whitelist."""
    envs = env.split()
    for e in envs:
        if not _ND_ENV_RE.match(e):
            raise ValueError(f"lane setting not allowed: {e!r}")
    toks = args.split()
    if len(toks) % 2:
        raise ValueError(f"lane flags must be flag/value pairs: {args!r}")
    pairs = []
    for flag, val in zip(toks[::2], toks[1::2]):
        if flag not in _ND_ARG_VALUES:
            raise ValueError(f"lane flag not allowed: {flag!r}")
        ok = _ND_ARG_VALUES[flag]
        if (ok is None and not (val.isdigit() and 0 < int(val) <= 4096)) or (ok is not None and val not in ok):
            raise ValueError(f"bad value for {flag}: {val!r}")
        pairs += [flag, val]
    return envs, pairs


def lane_command(lane: str, model_file: str, threads: int = 6,
                 log_level: int | None = 4, pkg: str = DEVICE_PKG,
                 nd_env: tuple[str, ...] | list[str] = (), nd_args: tuple[str, ...] | list[str] = ()) -> str:
    """The board-side shell command for one lane (no redirection, no &).
    LD_LIBRARY_PATH and ADSP_LIBRARY_PATH both point at the package's lib/
    folder: it holds libggml-hexagon.so (host side) and libggml-htp-v75.so (the
    code the DSP loads; without ADSP_LIBRARY_PATH the NPU lane cannot start it).
    -fit off: nothing is silently adjusted to "fit" (HTP0 reports 0 MiB free).
    --cache-ram 0: HUMAN DECISION 2026-10-03, every lane, every model. The
    server's host prompt cache (default 8192 MiB) kept a KV copy of every
    finished prompt, although no prompt is ever reused (cache_prompt false); on
    the 3B it filled board memory after ~36 calls and the next call stalled
    (soak test, reports/phase0b_board_setup.md).
    -lv 4: at the default level this build prints no loader lines; level 4 adds
    the tensor-type counts, "offloaded N/N layers" and the HTP0 buffer sizes
    that the NPU-confirmation rule reads from the startup log."""
    if lane == "npu":
        offload = "--device HTP0 -ngl 99"
    elif lane == "cpu":
        offload = f"--device none -ngl 0 -t {threads}"
    elif lane == "gpu":
        # #59 (Shubham 17 Nov): the Adreno GPU through the package's OpenCL backend (device name "GPUOpenCL" in
        # libggml-opencl.so), every layer offloaded; same server, flags and model files as the other lanes
        offload = "--device GPUOpenCL -ngl 99"
    else:
        raise ValueError(f"unknown lane {lane!r}")
    check_pkg(pkg)
    nd_env, nd_args = nd_knobs(" ".join(nd_env), " ".join(nd_args))
    ts = [e.split("=", 1)[1] for e in nd_env if e.startswith("ND_TASKSET=")]
    nd_env = [e for e in nd_env if not e.startswith("ND_TASKSET=")]
    return (f"cd {pkg} && LD_LIBRARY_PATH={pkg}/lib "
            f"ADSP_LIBRARY_PATH={pkg}/lib " + "".join(e + " " for e in nd_env) + (f"taskset {ts[0]} " if ts else "") + "./bin/llama-server "
            f"-m {DEVICE_MODELS}/{model_file} --host 0.0.0.0 --port {LANE_PORT[lane]} "
            f"-c {CTX_SIZE} -np {N_PARALLEL} {offload} -fit off --cache-ram 0"
            + (f" -lv {log_level}" if log_level is not None else "")
            + "".join(" " + a for a in nd_args))


# ---- bev-decide: the decider lane (bev-decider, reports/bev_decider.md) -----
BEV_PORT = 8082
# The only files bev-decide may load (under DEVICE_MODELS), with the sha256
# printed by device/bev_decide/build_gguf.sh; and its binary (under DEVICE_PKG)
# with the sha256 printed by build_android.sh. None = not built yet: start_bev
# refuses until the value is recorded here (the CANDIDATES rule, applied to the
# third lane). The 16-bit GGUF is for the board-CPU conformance run only.
BEV_FILES: dict[str, str | None] = {
    # built 2026-10-08 on the QIDK laptop; laptop == board, checked after the push
    "bev-decider-0.4B-backbone-Q8_0.gguf": "da8243f690026122654ab8cbcc51e7bc7d2ba99ab315726712b9aa9ebe60300b",
    "backbone-16bit.gguf": "4712816c0c834fcb2ceb4b6f013d7fa99f4a11ae9492fa519dd69af2262fb4f4",
    "bev_head.bin": "17000e160f67f26daad8ccf5c3e027009dc0822278d7d6f59912105d3d4bb0e2",
    "bev_head.json": "390561c37a82bbb9e94af42b249bbd0eab104e050f7a60f8c4af038c1c37a2a1",
}
BEV_MODELS = ("bev-decider-0.4B-backbone-Q8_0.gguf", "backbone-16bit.gguf")
BEV_BINARY = "bin/bev-decide"
BEV_BINARY_SHA256: str | None = "b56071e7005a4db2616e4c578a685524424f5f7d8a16162cf02008bc09968fe9"


def bev_command(model_file: str, device: str = "npu", threads: int = 6) -> str:
    """The board-side command for bev-decide: the lanes' library variables,
    -c 4096 (CTX_SIZE), NPU (--device HTP0 -ngl 99) or board CPU (--device none).
    bev-decide installs no log filter, so libllama's default logger should
    print the loader lines (offload, HTP0 buffer) without an -lv flag: NOT YET
    SEEN on this build; confirm on the first board start (Part C step 4)."""
    if device == "npu":
        offload = "--device HTP0 -ngl 99"
    elif device == "cpu":
        offload = f"--device none -t {threads}"
    else:
        raise ValueError(f"unknown device {device!r}")
    return (f"cd {DEVICE_PKG} && LD_LIBRARY_PATH={DEVICE_PKG}/lib "
            f"ADSP_LIBRARY_PATH={DEVICE_PKG}/lib ./{BEV_BINARY} "
            f"-m {DEVICE_MODELS}/{model_file} --head {DEVICE_MODELS}/bev_head.json "
            f"--host 0.0.0.0 --port {BEV_PORT} -c {CTX_SIZE} {offload}")


def check_bev(model_file: str, serial: str = "") -> dict:
    """Raise unless model_file is a bev-decide model and it, the head and the
    binary all have a recorded sha256 that the board matches."""
    if model_file not in BEV_MODELS:
        raise ModelNotAllowed(f"{model_file!r} is not a bev-decide model {BEV_MODELS}")
    want = {f"{DEVICE_MODELS}/{f}": BEV_FILES[f] for f in (model_file, "bev_head.bin", "bev_head.json")}
    want[f"{DEVICE_PKG}/{BEV_BINARY}"] = BEV_BINARY_SHA256
    missing = [p for p, v in want.items() if v is None]
    if missing:
        raise ModelNotAllowed(f"no recorded sha256 for {missing}: record the build's values in "
                              f"bench.board.BEV_FILES / BEV_BINARY_SHA256 first")
    got = {}
    for path, sha in want.items():
        out = _adb("shell", f"sha256sum {path}", serial=serial, timeout=300).stdout.split()
        got[path] = out[0] if out else ""
        if got[path] != sha:
            raise ModelNotAllowed(f"{path}: board sha256 {got[path] or '(missing)'} != {sha}")
    return got


def start_bev(model_file: str, device: str = "npu", threads: int = 6, serial: str = "") -> dict:
    """Start bev-decide in the background and forward its port (8082)."""
    shas = check_bev(model_file, serial)
    cmd = bev_command(model_file, device, threads)
    _adb("shell", f"mkdir -p {DEVICE_LOGS}", serial=serial)
    _adb("shell", f"nohup sh -c '{cmd}' > {lane_log_path('bev')} 2>&1 &", serial=serial)
    _adb("forward", f"tcp:{BEV_PORT}", f"tcp:{BEV_PORT}", serial=serial)
    return {"lane": "bev", "device": device, "started_laptop_time": laptop_time(),
            "command": cmd, "model_file": model_file, "sha256": shas,
            "board_log": lane_log_path("bev"), "url": f"http://localhost:{BEV_PORT}"}


def stop_bev(serial: str = "") -> str:
    """Stop bev-decide by process name only. Never deletes files."""
    return _adb("shell", "pkill bev-decide; sleep 1; pgrep -l bev-decide",
                serial=serial).stdout.strip()


def _adb(*args: str, serial: str = "", timeout: float = 60) -> subprocess.CompletedProcess:
    cmd = ["adb"] + (["-s", serial] if serial else []) + list(args)
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                          env=clean_env())


def lane_log_path(lane: str) -> str:
    return f"{DEVICE_LOGS}/lane_{lane}.log"


def check_pkg(pkg: str) -> str:
    """The pinned package, or a nondeterminism-paper build kept apart from it (module 3):
    any other folder must sit under ND_BUILDS, so the pinned package is never the one replaced."""
    if pkg != DEVICE_PKG and not pkg.startswith(ND_BUILDS + "/"):
        raise SystemExit(f"package {pkg!r} is neither {DEVICE_PKG} nor under {ND_BUILDS}/")
    return pkg


def host_port_offset() -> int:
    """ND_HOST_PORT_OFFSET (G, 19 Nov, second device): the laptop port is the lane's port plus this offset, so a second
    device (e.g. the SM8550 phone, offset 10 -> laptop 8090) never takes over the board's forwarded 8080. Off (0) by
    default; only 0, 10, 20, 30 are accepted."""
    v = os.environ.get("ND_HOST_PORT_OFFSET", "").strip()
    if not v:
        return 0
    if v not in ("0", "10", "20", "30"):
        raise SystemExit(f"ND_HOST_PORT_OFFSET={v!r} not allowed (0, 10, 20, 30)")
    return int(v)


def start_lane(lane: str, model_file: str, threads: int = 6, serial: str = "",
               log_level: int | None = 4, pkg: str = DEVICE_PKG,
               nd_env: tuple[str, ...] | list[str] = (), nd_args: tuple[str, ...] | list[str] = ()) -> dict:
    """Start one lane in the background on the board and forward its port.
    Refuses any file that is not a known candidate with the recorded sha256.
    Returns the command and the LAPTOP start time (the board clock is wrong)."""
    cmd = lane_command(lane, model_file, threads, log_level, pkg, nd_env, nd_args)
    sha = check_model(model_file, serial)
    port = LANE_PORT[lane]
    host = port + host_port_offset()
    _adb("shell", f"mkdir -p {DEVICE_LOGS}", serial=serial)
    _adb("shell", f"nohup sh -c '{cmd}' > {lane_log_path(lane)} 2>&1 &", serial=serial)
    _adb("forward", f"tcp:{host}", f"tcp:{port}", serial=serial)
    return {"lane": lane, "started_laptop_time": laptop_time(), "command": cmd,
            "model_file": model_file, "model_sha256": sha, "package": pkg,
            "board_log": lane_log_path(lane), "url": f"http://localhost:{host}"}


def stop_lanes(serial: str = "") -> str:
    """Stop llama-server by process name only. Never deletes files."""
    return _adb("shell", "pkill llama-server; sleep 1; pgrep -l llama-server",
                serial=serial).stdout.strip()


def lane_log(lane: str, serial: str = "") -> str:
    return _adb("shell", f"cat {lane_log_path(lane)}", serial=serial).stdout


# ---- leftover-server guard (G, 2026-11-25, S's yes 2026-11-24 23:29) -------------------------------------------------
# M9-S175's SM8750 twin: W0_a's llama-server outlived its arm (stop's pkill did not end it), so W30_a's and W60_a's own
# servers could not bind port 8080 ("couldn't bind HTTP server socket") and the old server answered their calls with
# W0's settings; their start records showed ready_after_s 0.0 (normal: 2.0). The guard makes that fail loudly:
#   start: refuse if a llama-server already serves this lane's port, or the forwarded port already answers;
#          after launch, fail if the server is ready in < GUARD_MIN_READY_S or its board log says "couldn't bind".
#   stop:  after pkill, re-check pgrep for up to STOP_WAIT_S; fail (exit 4) if a llama-server is still there.
# A normal start / stop behaves as before. Affects every caller of `bench.board start` / `stop` (bench/nd_queue.sh and
# every driver that uses it, bench/board_session.sh, bench/campaign.py, ...). The bev lane (bev-decide, 8082) is not touched.
GUARD_MIN_READY_S = 1.0   # wait_health polls every 2 s from t=0; a fresh 1-3B server is never healthy at the first poll
STOP_WAIT_S = 10.0


def lane_pids(lane: str, serial: str = "") -> list[str]:
    """PIDs of llama-server processes (and their sh -c wrappers) serving this lane's port. The [l] keeps pgrep from
    matching its own adb shell command line."""
    out = _adb("shell", f"pgrep -f '[l]lama-server.*--port {LANE_PORT[lane]}'", serial=serial).stdout
    return [p for p in out.split() if p.strip().isdigit()]


def guarded_start(lane: str, model_file: str, pkg: str = DEVICE_PKG, nd_env=(), nd_args=(), serial: str = "") -> tuple[dict, int]:
    """`bench.board start` with the leftover-server guard. Returns (record, exit code): 0 ok, 3 refused / failed."""
    url = f"http://localhost:{LANE_PORT[lane] + host_port_offset()}"
    pids = lane_pids(lane, serial)
    if pids or lane_health(url):
        why = f"llama-server already on port {LANE_PORT[lane]} (pids {' '.join(pids)})" if pids else f"{url} already answers"
        return {"lane": lane, "laptop_time": laptop_time(), "guard": f"refused: {why}"}, 3
    info = start_lane(lane, model_file, pkg=pkg, nd_env=nd_env, nd_args=nd_args, serial=serial)
    info["nd_env"], info["nd_args"] = list(nd_env), list(nd_args)
    info["ready_after_s"] = wait_health(info["url"])
    bad = []
    if info["ready_after_s"] is not None and info["ready_after_s"] < GUARD_MIN_READY_S:
        bad.append(f"ready after {info['ready_after_s']} s (< {GUARD_MIN_READY_S}: another server answered)")
    if "couldn't bind" in lane_log(lane, serial):
        bad.append("board log: couldn't bind")
    info["guard"] = "failed: " + "; ".join(bad) if bad else "ok"
    return info, (3 if bad else 0)


def checked_stop(serial: str = "", wait_s: float = STOP_WAIT_S) -> tuple[dict, int]:
    """`bench.board stop`, then re-check for up to wait_s. Returns (record, exit code): 0 none left, 4 still running."""
    still = stop_lanes(serial)
    t0 = time.perf_counter()
    while still and time.perf_counter() - t0 < wait_s:
        time.sleep(1)
        still = _adb("shell", "pgrep -l llama-server", serial=serial).stdout.strip()
    return {"laptop_time": laptop_time(), "still_running": still}, (4 if still else 0)


def wait_health(url: str, timeout_s: float = 300) -> float | None:
    """Seconds until /health is ok, or None on timeout (laptop wall clock)."""
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout_s:
        if lane_health(url):
            return round(time.perf_counter() - t0, 1)
        time.sleep(2)
    return None


def _to_c(v: int) -> float:
    # sysfs thermal reports millidegrees C (kernel ABI, Documentation/ABI/testing/
    # sysfs-class-thermal); a few vendor zones report degrees. >= 1000 => milli.
    return v / 1000.0 if abs(v) >= 1000 else float(v)


def parse_zones(text: str) -> list[tuple[str, float]]:
    out = []
    for ln in text.splitlines():
        parts = ln.split()
        if len(parts) != 2:
            continue
        try:
            out.append((parts[0], _to_c(int(parts[1]))))
        except ValueError:
            continue
    return out


def summarise(zones: list[tuple[str, float]]) -> dict:
    def mx(keys):
        v = [t for name, t in zones if any(k in name.lower() for k in keys)
             and -20.0 < t < 150.0]
        return round(max(v), 1) if v else None
    return {"t": laptop_time(),
            "cpu_max_c": mx(_CPU_KEYS), "npu_max_c": mx(_NPU_KEYS),
            "n_zones": len(zones)}


def chip_temperature(adb_serial: str = "", raw: bool = False) -> dict:
    cmd = ["adb"] + (["-s", adb_serial] if adb_serial else []) + ["shell", _ZONE_CMD]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=20,
                           env=clean_env())
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"error": str(e)}
    zones = parse_zones(p.stdout)
    out = summarise(zones)
    if raw:
        out["zones"] = zones
    return out


def lane_health(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url.rstrip('/')}/health", timeout=5) as r:
            return json.loads(r.read().decode()).get("status") == "ok"
    except Exception:
        return False


def _chat(url: str, prompt: str, max_tokens: int, timeout: float = 300) -> tuple[dict, float]:
    body = {"messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens,
            "temperature": 0.0, "seed": 0, "cache_prompt": False, "stream": False}
    req = urllib.request.Request(f"{url.rstrip('/')}/v1/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode())
    return data, (time.perf_counter() - t0) * 1000


def lane_speed(url: str, prompt: str, max_tokens: int = 64) -> dict:
    data, wall = _chat(url, prompt, max_tokens)
    tm = data.get("timings") or {}
    out = {"url": url, "model": data.get("model"),
           "prompt_tokens": tm.get("prompt_n"), "decode_tokens": tm.get("predicted_n"),
           "prefill_tok_s": tm.get("prompt_per_second"),
           "decode_tok_s": tm.get("predicted_per_second"),
           "ttft_ms_server": tm.get("prompt_ms"), "wall_ms": round(wall, 1)}
    # a field the server did not send stays None and is listed, never filled
    out["missing"] = [k for k, v in out.items() if v is None]
    return out


def mean_rates(samples: list[dict]) -> dict:
    """Mean of each lane_speed() rate field over several calls, skipping None;
    reports how many samples were missing each field."""
    out = {}
    for k in ("prompt_tokens", "decode_tokens", "prefill_tok_s", "decode_tok_s",
              "ttft_ms_server"):
        vals = [s[k] for s in samples if s.get(k) is not None]
        out[k] = round(sum(vals) / len(vals), 2) if vals else None
        out[f"{k}_missing"] = len(samples) - len(vals)
    out["n"] = len(samples)
    return out


def decode_rate_wallclock(url: str, prompt: str, n1: int = 16, n2: int = 80) -> dict:
    """(t2 - t1) / (d2 - d1) from client wall clock. The prompt is identical, so
    the prefill and HTTP overhead cancel; only the extra decoded tokens remain.
    Uses predicted_n only to know how many tokens were actually decoded (a call
    can stop early at EOS), not the server's timing."""
    d1, w1 = _chat(url, prompt, n1)
    d2, w2 = _chat(url, prompt, n2)
    k1 = (d1.get("timings") or {}).get("predicted_n")
    k2 = (d2.get("timings") or {}).get("predicted_n")
    ok = k1 is not None and k2 is not None and k2 > k1 and w2 > w1
    rate = (k2 - k1) / ((w2 - w1) / 1000) if ok else None   # None if a count is missing
    return {"decoded": [k1, k2], "wall_ms": [round(w1, 1), round(w2, 1)],
            "decode_tok_s_wallclock": round(rate, 2) if rate else None,
            "decode_tok_s_server": (d2.get("timings") or {}).get("predicted_per_second")}


if __name__ == "__main__":
    drop_pythonpath()
    if len(sys.argv) >= 2 and sys.argv[1] == "env":
        print(json.dumps({"laptop_time": laptop_time(),
                          "PYTHONPATH": os.environ.get("PYTHONPATH")}))
    elif len(sys.argv) >= 4 and sys.argv[1:3] == ["start", "bev"]:
        dev = sys.argv[4] if len(sys.argv) > 4 else "npu"
        info = start_bev(sys.argv[3], dev)
        info["ready_after_s"] = wait_health(info["url"])
        print(json.dumps(info, indent=1))
    elif sys.argv[1:3] == ["stop", "bev"]:
        print(json.dumps({"laptop_time": laptop_time(), "still_running": stop_bev()}))
    elif len(sys.argv) >= 4 and sys.argv[1] == "start":
        nd_env, nd_args = nd_knobs(os.environ.get("ND_LANE_ENV", ""), os.environ.get("ND_LANE_ARGS", ""))
        info, rc = guarded_start(sys.argv[2], sys.argv[3], pkg=sys.argv[4] if len(sys.argv) > 4 else DEVICE_PKG,
                                 nd_env=nd_env, nd_args=nd_args)
        print(json.dumps(info, indent=1))
        if rc:
            print(f"bench.board start: {info['guard']}", file=sys.stderr)
            sys.exit(rc)
    elif len(sys.argv) >= 2 and sys.argv[1] == "stop":
        rec, rc = checked_stop()
        print(json.dumps(rec))
        if rc:
            print(f"bench.board stop: llama-server still running after {STOP_WAIT_S} s: {rec['still_running']}", file=sys.stderr)
            sys.exit(rc)
    elif len(sys.argv) >= 3 and sys.argv[1] == "log":
        print(lane_log(sys.argv[2]))
    elif len(sys.argv) >= 2 and sys.argv[1] == "temp":
        print(json.dumps(chip_temperature(raw=True), indent=1))
    elif len(sys.argv) >= 3 and sys.argv[1] == "speed":
        pr = open(sys.argv[3]).read() if len(sys.argv) > 3 else "Say hello in five words."
        print(json.dumps(lane_speed(sys.argv[2], pr), indent=1))
    else:
        print(__doc__)
