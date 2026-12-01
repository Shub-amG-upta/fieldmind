#!/usr/bin/env bash
# M9-S226 files: F16 (and, for Llama 3.2 1B, Q8_0) of the core models from the SAME source revisions as their Q4_0 / Q8_0
# files, by the pinned host llama.cpp 99b95488c, the recipe of bench/build_f16_gemma3_1b.sh: convert at the source precision
# (--outtype auto; every source here is BF16), compare the 16-bit sha256 with RUNLOG_q8_builds.txt where it is logged, then
# llama-quantize to F16 (and `--pure ... Q8_0` for the 1B, as the 13 Nov Q8_0 builds). Laptop only; no board step here.
#   bench/build_f16_s226.sh <name> <hf dir> <logged 16-bit sha256 or -> [extra llama-quantize args]
# The HF folder must hold README.md too (the converter reads model-card metadata into the header; without it the 16-bit
# file is 512 B smaller and its sha256 differs, found 1 Dec on Qwen2.5 0.5B).
# Deletes only what it made: the 16-bit intermediate (after the F16 is written). The download folder is left for the caller.
set -euo pipefail
unset PYTHONPATH
B=$HOME/fieldmind-build; L=$B/llama.cpp; O=$B/gguf/s226; mkdir -p $O
name=$1; src=$2; want=$3; shift 3
[[ "$(git -C $L rev-parse --short=9 HEAD)" == 99b95488c ]] || { echo "host llama.cpp is not 99b95488c"; exit 1; }
mid=$O/$name-16bit.gguf
echo "$(date '+%F %T') $name: convert (source precision)"
$B/venv-convert/bin/python $L/convert_hf_to_gguf.py $src --outtype auto --outfile $mid > $O/$name.convert.log 2>&1
s=$(shasum -a 256 $mid | cut -d' ' -f1)
echo "$name 16-bit: $(stat -f %z $mid) B $s (logged: $want)"
if [[ $want != - && $s != $want ]]; then echo "$name: 16-bit sha256 differs from the logged one; stop"; exit 2; fi
# S226_DEL_SRC=1: delete the downloaded safetensors once the 16-bit file is checked (laptop space; re-downloadable by revision)
if [[ ${S226_DEL_SRC:-0} == 1 ]]; then rm $src/*.safetensors; echo "$name: source safetensors deleted"; fi
echo "$(date '+%F %T') $name: quantize F16"
$L/build-host/bin/llama-quantize "$@" $mid $O/$name-F16.gguf F16 > $O/$name.f16.log 2>&1
echo "$name F16: $(stat -f %z $O/$name-F16.gguf) B $(shasum -a 256 $O/$name-F16.gguf | cut -d' ' -f1)"
# a full disk truncates the output silently (llama-quantize does not check its writes; 1 Dec, Qwen3: 628 MB of 4.07 GB):
# BF16 -> F16 keeps every byte count, so the F16 file must be exactly as large as the 16-bit file
[[ $(stat -f %z $O/$name-F16.gguf) == $(stat -f %z $mid) ]] || { echo "$name: F16 size differs from the 16-bit size (truncated?); stop"; exit 4; }
if [[ ${S226_Q8:-0} == 1 ]]; then
  $L/build-host/bin/llama-quantize --pure "$@" $mid $O/$name-Q8_0-pure.gguf Q8_0 > $O/$name.q8.log 2>&1
  echo "$name Q8_0: $(stat -f %z $O/$name-Q8_0-pure.gguf) B $(shasum -a 256 $O/$name-Q8_0-pure.gguf | cut -d' ' -f1)"
  grep -q "quant size" $O/$name.q8.log && want_q8=$(awk '/quant size/{print $(NF-3)}' $O/$name.q8.log) && echo "$name Q8_0: log says quant size $want_q8 MiB"
fi
rm $mid
echo "$(date '+%F %T') $name: done"
