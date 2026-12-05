#!/bin/bash
# Step (3) after the .task unzip: the model member is TF_LITE_PREFILL_DECODE (no .tflite suffix; magic TFL3 checked),
# hard-linked as gemma3_1b_seq128_q8_ekv1280.tflite. Compile for MT6897; log to ~/nd-mtk/run.log.
# Try 2 (23 Nov): run from ~/nd-mtk/cwd. On Linux the MediaTek plugin loads libneuron_adapter.so only from an optional
# directory option and then the RELATIVE path third_party/neuro_pilot/v8_latest/host/lib (LiteRT main,
# neuron_adapter_api.cc LoadSymbols); LD_LIBRARY_PATH is not used. cwd/third_party/neuro_pilot/v8_latest/host/lib is a
# symlink to the pip SDK's v8_0_10/host/lib. Try 1's empty output is kept in out/out_mt6897_try1_empty.
# Try 3: the 2.4.0 wheel compiles in external/neuro_pilot/v8_latest/host/lib (strings), not third_party/...; cwd/external/... links to the same SDK dir.
W=$HOME/nd-mtk; LOG=$W/run.log; T=$W/model/x/gemma3_1b_seq128_q8_ekv1280.tflite
say() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
say "try 3 (external/ path): same model ($(sha256sum $T | cut -c1-64)), run from $W/cwd (relative SDK path -> pip SDK v8_0_10/host/lib)"
say "compiling $T for MT6897"
cd $W/cwd && /usr/bin/time -v $W/venv/bin/python -I $W/scripts/compile.py "$T" $W/out/out_mt6897 >> "$LOG" 2>&1
say "compile exit $?"
say "outputs:"; find $W/out/out_mt6897 -type f -exec ls -l {} \; | tee -a "$LOG"
find $W/out/out_mt6897 -type f -exec sha256sum {} \; | tee -a "$LOG"
say "done"
