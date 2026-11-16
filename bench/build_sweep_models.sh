#!/bin/zsh
# #27 model sweep (M9-S46): build the sweep's GGUFs on the Mac with the Phase 0b recipe (reports/phase0b_board_setup.md):
# every weight matrix Q4_0, token embedding and output Q8_0, from the original 16-bit weights, with the pinned host tools
# (~/fieldmind-build: llama.cpp 99b95488c build-host/bin/llama-quantize, venv-convert). Same steps as
# bench/build_candidate_gguf.sh, written for macOS (stat -f, shasum) and with a pinned Hugging Face revision per model.
#   zsh bench/build_sweep_models.sh            (from the nd-paper repo root; resumes: a model with a finished GGUF is skipped)
# Per model: download (revision pinned by sha) -> 16-bit GGUF -> delete the download -> recipe -> type check -> sha256 ->
# delete the 16-bit file. Deletes only files this script created. A model is skipped if free disk < 2 x its size + 3 GiB.
set -u
cd "${0:A:h}/.."
B=${BUILD:-$HOME/fieldmind-build}; L=$B/llama.cpp
OUTJ=results/nd/m9_sweep_models; mkdir -p $OUTJ logs $B/gguf; LOG=$B/gguf/RUNLOG_sweep_builds.txt
PYC=(env -u PYTHONPATH $B/venv-convert/bin/python); PYR=(env -u PYTHONPATH .venv/bin/python)
# name | repo | revision (sha, looked up 2026-11-16 ~18:40)
MODELS=(
  "Qwen3-0.6B|Qwen/Qwen3-0.6B|c1899de289a0"
  "Llama-3.2-1B-Instruct|unsloth/Llama-3.2-1B-Instruct|5a8abab4a5d6"
  "Qwen2.5-1.5B-Instruct|Qwen/Qwen2.5-1.5B-Instruct|989aa7980e4c"
  "SmolLM2-1.7B-Instruct|HuggingFaceTB/SmolLM2-1.7B-Instruct|31b70e2e869a"
  "gemma-2-2b-it|unsloth/gemma-2-2b-it|457f2e15bf55"
  "Qwen2.5-3B-Instruct|Qwen/Qwen2.5-3B-Instruct|aa8e72537993"
)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
freeg() { df -k $B | tail -1 | awk '{printf "%.1f", $4/1048576}'; }
[ "$(git -C $L rev-parse --short=9 HEAD)" = 99b95488c ] || { say "host llama.cpp is not 99b95488c; stop"; exit 1; }
say "sweep build start; free $(freeg) GiB"
for spec in $MODELS; do
  name=${spec%%|*}; r=${spec#*|}; repo=${r%%|*}; rev=${r#*|}
  out=$B/gguf/$name-Q4_0-pure-embq8.gguf; mid=$B/gguf/$name-16bit.gguf; src=$B/hf/sweep-$name
  if [ -s $OUTJ/$name.json ]; then say "$name: built before, skipped"; continue; fi
  full=$("${PYC[@]}" -c "
from huggingface_hub import model_info
i=model_info('$repo', files_metadata=True)
assert i.sha.startswith('$rev'), ('revision moved', i.sha)
print(i.sha, sum((s.size or 0) for s in i.siblings if s.rfilename.endswith('.safetensors')))" 2>>logs/sweep_$name.err) || { say "$name: revision check failed (see logs/sweep_$name.err); skipped"; continue; }
  sha=${full% *}; bytes=${full#* }; need=$(( bytes * 2 / 1073741824 + 4 ))
  if awk "BEGIN{exit !($(freeg) < $need)}"; then say "$name: needs ~$need GiB free, have $(freeg); skipped"; continue; fi
  say "$name: start, $repo @ $sha, $(( bytes / 1048576 )) MiB safetensors, free $(freeg) GiB"
  "${PYC[@]}" -c "
from huggingface_hub import snapshot_download
snapshot_download('$repo', revision='$sha', local_dir='$src',
    allow_patterns=['*.json','*.safetensors','tokenizer*','*.model','*.txt','*.jinja'])" > logs/sweep_dl_$name.log 2>&1 \
    || { say "$name: download failed; skipped"; continue; }
  say "$name: downloaded, free $(freeg) GiB"
  "${PYC[@]}" $L/convert_hf_to_gguf.py $src --outtype auto --outfile $mid > logs/convert_$name.log 2>&1 \
    || { say "$name: convert failed (logs/convert_$name.log); download kept for a look; skipped"; continue; }
  rm -r $src; say "$name: 16-bit $(stat -f %z $mid) B, download deleted, free $(freeg) GiB"
  $L/build-host/bin/llama-quantize --pure --token-embedding-type q8_0 --output-tensor-type q8_0 $mid $out Q4_0 \
    > logs/quantize_$name.log 2>&1 || { say "$name: quantize failed (logs/quantize_$name.log); skipped"; continue; }
  "${PYR[@]}" -m bench.gguf_types $out > logs/gguf_types_$name.log 2>&1
  if ! grep -q '"verdict": "OK' logs/gguf_types_$name.log; then say "$name: STOP rule: a matrix outside Q4_0/Q8_0 (logs/gguf_types_$name.log); 16-bit kept"; continue; fi
  types=$(tr -d '\n ' < logs/gguf_types_$name.log | grep -o '"type_counts":{[^}]*}' | head -1)
  osz=$(stat -f %z $out); osha=$(shasum -a 256 $out | cut -d' ' -f1)
  rm $mid
  print "{\"name\":\"$name\",\"repo\":\"$repo\",\"revision\":\"$sha\",\"file\":\"${out:t}\",\"bytes\":$osz,\"sha256\":\"$osha\",\"llama_cpp\":\"99b95488c\",\"recipe\":\"--pure --token-embedding-type q8_0 --output-tensor-type q8_0 Q4_0\",${types:-\"type_counts\":null}}" > $OUTJ/$name.json
  say "$name: DONE ${out:t} $osz B sha256 $osha; $types; 16-bit deleted, free $(freeg) GiB"
done
say "sweep build finished"
