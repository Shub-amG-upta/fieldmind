# Compile a bigger LLM for the MediaTek NPU (MT6993) — instructions for Claude on Aarav's laptop

You are helping a research project (on-device LLM nondeterminism on phone NPUs). Your job is to **build model files**,
not to run any experiment. The phone tests happen later, on another machine, under a pre-registered design.

## Goal
Produce `.litertlm` files that run **on the NPU** of a vivo X300 (MediaTek **MT6993**, Dimensity 9500) under LiteRT-LM,
for models bigger than the 1B we already have. Try in this order, and stop at the first size that fails twice:

1. **Dry run:** Gemma 3 1B IT for MT6993 (Google already publishes this file; compiling it ourselves proves the toolchain).
2. **~2B:** Gemma 2 2B IT (or Gemma 4 E2B IT if the toolchain supports it better).
3. **3B:** Llama 3.2 3B Instruct.
4. **4B:** Gemma 3 4B IT or Qwen3 4B.

Target shapes, to match Google's published NPU builds (`Gemma3-1B-IT_q4_ekv1280_mt6993.litertlm`): prefill length 128,
decode 1, KV cache 1,280, 4-bit weights.

## Hard rules
- **Do not invent anything.** If an API, flag or recipe is not in the official docs or the package's own source or help
  text, say so and stop that step. Never claim a file runs on the NPU; that can only be checked on the phone.
- Use only official sources: PyPI packages from Google (`ai-edge-litert`, `ai-edge-litert-sdk-mediatek`, `litert-torch`
  or `ai-edge-torch`, `litert-lm` tools), Google's LiteRT / LiteRT-LM docs and GitHub repos, and Hugging Face model repos
  (gated models need the owner's HF token; never print the token).
- Record **exact versions** of every package and model revision (commit hash), and the **sha256** of every output file.
- Don't delete anything outside the work folder you create (`~/mtk_compile`). Don't post anything anywhere (no issues,
  PRs, uploads). Don't push to git unless Aarav says so.
- If memory runs out, try adding swap once. If it still fails, record it and move to the next step or stop. Don't fight it
  for hours.
- When a decision isn't covered here, pick the option that changes less (stays closer to Google's published 1B recipe),
  write down what you chose and why, and continue.

## Step 0 — machine check (report all of it)
`uname -a`, `cat /etc/os-release`, `free -g`, `df -h ~`, `nproc`, `python3 --version`.
Needs **Linux x86_64** (MediaTek's compiler refuses anything else). Memory: 16 GB is enough for 1B / 2B, 3B is borderline,
4B wants 32 GB+.

## Step 1 — toolchain
- Create `~/mtk_compile` and a Python 3.11 or 3.12 venv inside it (LiteRT tools often lag behind the newest Python).
- `pip install ai-edge-litert ai-edge-litert-sdk-mediatek litert-torch`. Record versions with `pip freeze`.
  - `ai-edge-litert-sdk-mediatek` downloads MediaTek's NeuroPilot SDK during install (Linux x86 only). Report whether
    that succeeded.
- Find the **official** way to:
  - (a) export an LLM to LiteRT with fixed prefill / decode signatures and KV cache size (litert-torch / ai-edge-torch
    "generative" examples);
  - (b) AOT-compile a `.tflite` for a MediaTek target (`ai_edge_litert.aot`, or the `litert` CLI's `compile` with a
    MediaTek target: check whether `MT6993` is a listed target);
  - (c) package the result into a `.litertlm` (LiteRT-LM's builder / `litertlm` tooling).

  Write down the doc URL or the source file you took each from.

## Step 2 — dry run with the 1B
- Download Google's published `Gemma3-1B-IT_q4_ekv1280_mt6993.litertlm` from `litert-community/Gemma3-1B-IT` (gated).
  Record its sha256. If the toolchain can **inspect** it (signatures, ops, quantisation), save that report. It is the
  recipe to copy.
- Build the 1B yourself for MT6993 with the same shapes. Report every step's command and output. Success = a `.litertlm`
  file. Compare its signatures and size with Google's.
- If the 1B cannot be built, stop here and report why. The bigger models will not work either.

## Step 3 — bigger models (2B, then 3B, then 4B)
Same recipe as the 1B dry run, changing only the model. For each, report the commands, peak memory, time, output size,
sha256, and any op the compiler could not place on the NPU (save the compiler log in full).

## Step 4 — hand back
Put in `~/mtk_compile/out/`: each `.litertlm`, a `MANIFEST.sha256`, `versions.txt` (pip freeze, model revisions), and
`build_log.md` (every command, its output tail, the doc or source each step came from, and every decision with its
reason). Tell Aarav the folder is ready to send. Shubham's side then registers the phone test before any call.
