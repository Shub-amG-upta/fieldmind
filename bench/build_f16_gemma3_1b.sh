#!/usr/bin/env bash
# F16 build of gemma-3-1b-it-qat from the SAME source revision as the Q4_0 and Q8_0 files (RUNLOG_q8_builds.txt, 13 Nov):
# download unsloth/gemma-3-1b-it-qat @ 82120d4d, convert at the source precision (must reproduce the logged 16-bit sha f1594fa9...),
# then llama-quantize to F16 with the same eos override. Pinned llama.cpp 99b95488c. Laptop only.
set -euo pipefail
unset PYTHONPATH
B=$HOME/fieldmind-build; L=$B/llama.cpp; D=$1; mkdir -p $D
echo "$(date '+%F %T') download"
$B/venv-convert/bin/python - <<PY
from huggingface_hub import snapshot_download
p=snapshot_download("unsloth/gemma-3-1b-it-qat", revision="82120d4d65f3d6227a1f8b007f1aef7bddc014e7", local_dir="$D/hf")
print(p)
PY
echo "$(date '+%F %T') convert (source precision)"
$B/venv-convert/bin/python $L/convert_hf_to_gguf.py $D/hf --outtype auto --outfile $D/gemma-3-1b-it-qat-16bit.gguf > $D/convert.log 2>&1
echo "16-bit: $(stat -f %z $D/gemma-3-1b-it-qat-16bit.gguf) B $(shasum -a 256 $D/gemma-3-1b-it-qat-16bit.gguf | cut -d' ' -f1)"
echo "logged:  2006573824 B f1594fa98ca6721dddaaa72e2b2fb0fcd4d86506835a627cf7c9cb15d9d522b3"
echo "$(date '+%F %T') quantize to F16"
$L/build-host/bin/llama-quantize --override-kv tokenizer.ggml.eos_token_id=int:1 $D/gemma-3-1b-it-qat-16bit.gguf $D/gemma-3-1b-it-qat-F16.gguf F16 > $D/quantize.log 2>&1
echo "F16: $(stat -f %z $D/gemma-3-1b-it-qat-F16.gguf) B $(shasum -a 256 $D/gemma-3-1b-it-qat-F16.gguf | cut -d' ' -f1)"
echo "$(date '+%F %T') done"
