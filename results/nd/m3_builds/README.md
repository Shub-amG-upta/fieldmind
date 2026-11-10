# m3_builds — llama.cpp builds for the fix test (module 3)

Human OK 2026-11-10: build in Docker on the Mac; if it fails, delete everything and revert.

| build | commit | what it is |
|---|---|---|
| `pin-99b95488c` | 99b95488cac0f00ce3f05af113a8c1e287753f87 | control: the pinned commit rebuilt by this route, to compare against the board package |
| `parent-5ad1c5d` | 5ad1c5da0ad7f6176256b823925aad19134f0263 | the parent of the fix: the build just before it |
| `fix-c479922` | c479922ac520a08969b4c1dc154d7bbb3c386d85 | llama.cpp PR #30067, "hexagon: CPY/CONCAT/CONT/DUP overhaul to use DMA/HVX for all cases" |

The pin is an ancestor of the fix, 87 commits before it. The one-change comparison is parent vs fix. The pin
control checks that this build route reproduces the board's package.

- **Route:** `bench/nd_build_m3.sh`, the same steps as llama.cpp's `docs/backend/snapdragon/README.md` (manual CMake
  build). Container `ghcr.io/snapdragon-toolchain/arm64-android@sha256:c012b8174f4154088ee027077e9cb80e68cc9a494d46f63454a050fa4789897b`
  (the digest recorded for the pinned board package), run `--platform linux/amd64` under emulation on an arm64
  Mac (Docker 29.5.2). Preset `arm64-android-snapdragon-release`, `-DLLAMA_BUILD_SERVER=ON -DLLAMA_OPENSSL=OFF`,
  `cmake --install` into `pkg/llama.cpp`. Each commit was built in its own full clone.
- **Built:** 2026-11-10 11:49–12:47 laptop time, about 19 min each. Each build has 134 files with the same file list
  (`*.MANIFEST.sha256`), the same count as the board package. The commit stamp in `lib/libllama-common.so`
  (`strings`) reads `99b95488c`, `5ad1c5da0` and `c479922ac`.
- **Not yet checked:**
  - control `*.MANIFEST.sha256` against the board package's sha256 (`/data/local/tmp/llm/llama.cpp`);
  - `llama-server --version` on the board;
  - NPU offload with each build.
- **Board folders (planned):** `/data/local/tmp/llm/nd_m3/<build>/`, separate from the pinned package
  (`bench.board.ND_BUILDS`; `bench.board.check_pkg` refuses any other folder).
- **Laptop load:** the builds ran while GSM8K NPU s1 ran on the board. Per-call latency in that session includes
  any laptop-side slowdown; the replies are computed on the board.

## Board checks (2026-11-10 12:53–12:56 laptop time, board idle)
- Pushed to `/data/local/tmp/llm/nd_m3/{pin-99b95488c,parent-5ad1c5d,fix-c479922}` (134 files each). Board `sha256sum`
  equals the laptop manifest for all 134 files of each build.
- `llama-server --version` on the board: pinned package `build 11371, commit 99b95488c`; control `build 11371, commit
  99b95488c`; parent `build 11457, commit 5ad1c5da0`; fix `build 11458, commit c479922ac`. The parent and the fix are
  adjacent builds.
- **Control against the board's pinned package:** 133 / 134 files byte-identical, including every inference library
  (`libggml*.so`, `libggml-hexagon.so`, `libggml-htp-v73/v75/v79/v81.so`, `libllama.so`, `libllama-common.so`).
  `lib/libllama-server-impl.so` differs (same size, 37,292,656 bytes; about 2.8 M bytes differ; the differing readable
  strings are embedded 64-hex-digit hashes). Cause not tested; it is not an inference library. The board package also has
  `bin/bev-decide` (a teammate's binary, not part of this build).

## Expected outcome, stated before any module 3 run
Llama 3.2 3B, NPU, the 100 dev requests of m1, 5 repeats × 2 sessions per build; builds interleaved (s1 of each, then
s2 of each). Build labels: `99b95488c-rebuild`, `5ad1c5d`, `c479922`.
1. Control rebuild ≈ m1's pinned NPU rate (17.8% of pairs).
2. If #30067 removes the variation: fix ≈ 0, and parent ≈ the pin's rate. If fix ≈ parent, the PR is not the cause.
3. Either way, the reply text at temperature 0 may change between builds (different kernels). That is a build effect,
   reported separately from the within-build repeat rate.
Qwen3-1.7B parent and fix (s1 each) follow as a second model. No threshold is tuned on these runs.

## Sessions (Llama 3.2 3B, NPU, 100 dev requests × 5 repeats; 2026-11-10 laptop time)
Run by `bench/nd_queue.sh` (`results/nd/queue_2026-11-10.jobs`, log `results/nd/queue_2026-11-10.log`). Every lane
log shows 29/29 layers offloaded (output layer included) and a 1,911.90 MiB HTP0 model buffer.

| file | server started | chip before (cpu / npu °C) | chip after | median s / call | calls ok | package |
|---|---|---|---|---|---|---|
| rebuild-99b95488c_npu_s1 | 14:54:25 | 32.0 / 32.0 | 70.5 / 67.5 (15:20:33) | 2.96 | 500 | pin-99b95488c |
| parent-5ad1c5d_npu_s1 | 15:31:05 | 33.6 / 32.0 | 76.8 / 73.3 (16:03:50) | 3.72 | 500 | parent-5ad1c5d |
| fix-c479922_npu_s1 | 16:14:23 | 33.3 / 32.8 | 71.7 / 69.9 (16:41:05) | 3.01 | 500 | fix-c479922 |
| rebuild-99b95488c_npu_s2 | 16:51:37 | 34.3 / 32.4 | 72.5 / 70.6 (17:18:28) | 3.04 | 500 | pin-99b95488c |
| parent-5ad1c5d_npu_s2 | 17:29:00 | 34.3 / 33.2 | 74.4 / 70.2 (18:01:17) | 3.63 | 500 | parent-5ad1c5d |
| fix-c479922_npu_s2 | 18:11:49 | 32.1 / 31.6 | 70.2 / 67.9 (18:38:00) | 2.96 | 500 | fix-c479922 |
