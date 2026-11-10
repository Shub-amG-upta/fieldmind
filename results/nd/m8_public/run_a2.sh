#!/bin/zsh
# A2 / module 8: MMLU repeat test (300 questions, seed 0, reports/data/nd_public_requests.json) on all 4 models,
# 5 reps per session, 2 sessions per lane. One lane on the board at a time. Before every
# session: cooling rule (DESIGN, as in m1): at least 10 min since the last session ended and
# cpu_max_c <= 35.1 °C. Run from the repo root, wrapped in `caffeinate -dimsu`.
# The board start refuses any file whose board sha256 differs from bench.board.CANDIDATES.
set -u
cd "${0:A:h}/../../.."
OUT=results/nd/m8_public
DEADLINE=${DEADLINE:-0}  # epoch s; no new session starts after it (human: board work for the next 9 hours)
PY=(env -u PYTHONPATH .venv/bin/python)
MODELS=(Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf Qwen3-1.7B-Q4_0-pure-embq8.gguf gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf Qwen2.5-0.5B-Instruct-Q4_0-pure-embq8.gguf)
typeset -A PORT=(npu 8080 cpu 8081)

cool() {  # $1: epoch seconds when the last session ended (0 = none)
  while true; do
    c=$("${PY[@]}" -m bench.board temp 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])')
    now=$(date +%s)
    echo "$(date '+%F %T') cool cpu_max_c=$c waited=$((now-$1))s"
    if [[ $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= 35.1)}"; then return; fi
    sleep 30
  done
}

last=$(( $(date +%s) - 600 ))
for m in $MODELS; do
  short=${m%%-Q4_0*}
  for lane in npu cpu; do
    for s in s1 s2; do
      tag=${short}_${lane}_${s}
      if [ -s $OUT/$tag.jsonl ]; then echo "skip $tag (exists)"; continue; fi
      cool $last
      if [ $DEADLINE -gt 0 ] && [ $(date +%s) -ge $DEADLINE ]; then echo "$(date "+%F %T") deadline reached, not starting $tag"; exit 0; fi
      "${PY[@]}" -m bench.board temp > $OUT/$tag.before.json
      "${PY[@]}" -m bench.board start $lane $m > $OUT/$tag.start.txt 2>&1 || { echo "start failed $tag"; cat $OUT/$tag.start.txt; exit 1; }
      cmd=("${PY[@]}" -m bench.nd_repeat run reports/data/nd_public_requests.json --url http://localhost:${PORT[$lane]}
           --lane $lane --model $m --build 99b95488c --session $s --reps 5 --out $OUT/$tag.jsonl)
      echo "${cmd[*]}" >> $OUT/commands.txt
      echo "$(date '+%F %T') run $tag"
      "${cmd[@]}" > $OUT/$tag.client.txt 2>&1; rc=$?
      "${PY[@]}" -m bench.board temp > $OUT/$tag.after.json
      "${PY[@]}" -m bench.board log $lane > $OUT/$tag.lane.log 2>&1
      "${PY[@]}" -m bench.board stop > /dev/null
      last=$(date +%s)
      echo "$(date '+%F %T') done $tag rc=$rc rows=$(wc -l < $OUT/$tag.jsonl)"
      [ $rc -eq 0 ] || { echo "client failed $tag"; tail -5 $OUT/$tag.client.txt; exit 1; }
    done
  done
done
echo "$(date '+%F %T') A2 all done"
