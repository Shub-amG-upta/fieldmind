#!/bin/zsh
# M9-S168 / S169 (size-law forward test, prediction option 2): build the two NEW models with the sweep's recipe. Copy of
# bench/build_sweep_models.sh (same steps, same deletions of only its own files, same disk rule); only the model list and the
# record folder differ. Revisions pinned by sha, looked up 2026-11-23 ~20:05 laptop clock.
#   zsh bench/build_s168_models.sh            (from the nd-paper repo root; resumes: a model with a finished GGUF is skipped)
set -u
cd "${0:A:h}/.."
B=${BUILD:-$HOME/fieldmind-build}; L=$B/llama.cpp
OUTJ=results/nd/m9_s168_models; mkdir -p $OUTJ logs $B/gguf; LOG=$B/gguf/RUNLOG_s168_builds.txt
PYC=(env -u PYTHONPATH $B/venv-convert/bin/python); PYR=(env -u PYTHONPATH .venv/bin/python)
# name | repo | revision (sha, looked up 2026-11-16 ~18:40)
MODELS=(
  "OLMo-2-0425-1B-Instruct|allenai/OLMo-2-0425-1B-Instruct|48d788eca847"
  "granite-3.3-2b-instruct|ibm-granite/granite-3.3-2b-instruct|707f574c6205"
)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
freeg() { df -k $B | tail -1 | awk '{printf "%.1f", $4/1048576}'; }
[ "$(git -C $L rev-parse --short=9 HEAD)" = 99b95488c ] || { say "host llama.cpp is not 99b95488c; stop"; exit 1; }
say "s168 build start; free $(freeg) GiB"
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
say "s168 build finished"
