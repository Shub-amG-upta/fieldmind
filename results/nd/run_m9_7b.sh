#!/bin/zsh
# Amendment M9-7 B: gemma-3-1b and Qwen2.5-0.5B, default threads (20 prompts x 5); NHVX=2 for any model under 95% bit-identical.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_small_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-13 20:00:00' +%s)
REQ=reports/data/nd_m9_first20.json
last=$(date +%s)
run() {  # name model env
  print "probs $REQ $2 npu ${1%%_*} $OUT/$1.jsonl" > $OUT/$1.jobs
  say "arm $1 model $2 env='$3'"
  ND_LANE_ENV="$3" DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$1.jobs $LOG; last=$(date +%s)
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$1.jsonl > $OUT/$1.analysis.json 2>&1
}
share() { .venv/bin/python -c "import json; print(list(json.load(open('$OUT/$1.analysis.json')).values())[0]['jitter']['share_bit_identical'])"; }
for pair in "G:gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf" "Q25:Qwen2.5-0.5B-Instruct-Q4_0-pure-embq8.gguf"; do
  tag=${pair%%:*}; m=${pair#*:}
  run ${tag}B0_baseline $m ""
  s=$(share ${tag}B0_baseline); say "${tag}B0 bit-identical share $s"
  if awk "BEGIN{exit !($s < 0.95)}"; then run ${tag}B6_nhvx2 $m "GGML_HEXAGON_NHVX=2"; say "${tag}B6 bit-identical share $(share ${tag}B6_nhvx2)"; else say "${tag}B0 >= 95%: NHVX=2 not run (pre-registered)"; fi
done
say "M9-7 B done"
