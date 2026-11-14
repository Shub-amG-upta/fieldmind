#!/bin/zsh
# Amendment A4 (reports/ext_faultexplainer_prereg.md): FaultExplainer's three prompt forms on 90 new TEP cases, on the
# 24 GB Mac. One llama-server at a time (the reading test's flags). Resumable.
#   caffeinate -dimsu zsh results/run_fe_runs_mac.sh
set -u
cd "${0:A:h}/.."
B=${BUILD:-~/fieldmind-build}; G=$B/gguf; PY=(env -u PYTHONPATH .venv/bin/python); URL=http://127.0.0.1:8090
REQ=reports/data/ext_faultexplainer_runs2_11.json; OUT=results/ext; LOG=$OUT/RUNLOG_fe_runs.txt; mkdir -p $OUT
log() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
for spec in "fe_m2_q8_0|$G/Llama-3.2-3B-Instruct-Q8_0-pure.gguf" "fe_m3_qwen25_7b_q8_0|$G/Qwen2.5-7B-Instruct-Q8_0-pure.gguf"; do
  label=${spec%%|*}; gguf=${spec#*|}
  [ -f $gguf ] || { log "$label FAILED: missing $gguf"; continue; }
  log "arm $label file $gguf sha256 $(shasum -a 256 $gguf | cut -c1-64)"
  $B/llama.cpp/build-host/bin/llama-server -m $gguf --port 8090 -c 4096 -np 1 -ngl 99 --cache-ram 0 > $OUT/server_fe_$label.log 2>&1 &
  sp=$!; for i in {1..180}; do curl -s -m 2 $URL/health | grep -q ok && break; sleep 1; done
  "${PY[@]}" bench/ext_faultexplainer.py run $REQ --url $URL --model ${gguf:t} --label $label --forms eval,eval_noleak,app \
      --only original --out $OUT/fe_runs_$label.jsonl >> $LOG 2>&1 || log "$label FAILED"
  kill $sp; wait $sp 2>/dev/null
  log "$label done: $(wc -l < $OUT/fe_runs_$label.jsonl) rows"
done
