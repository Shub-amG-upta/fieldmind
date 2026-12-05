#!/bin/zsh
# A4 (cool then hot on one server) and A0b (baseline again), after the queue. Board pinned by ANDROID_SERIAL.
set -u
cd "${0:A:h}/../../.."
R=results/nd/m2_settings; PY=(env -u PYTHONPATH .venv/bin/python); L=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
log() { echo "$(date '+%F %T') $*" | tee -a $R/A4.log; }
temp() { "${PY[@]}" -m bench.board temp | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
probe() { "${PY[@]}" -m bench.nd_probs run $1 --url http://localhost:8080 --lane npu --model $L --build 99b95488c --session $2 --reps $3 --out $4; }
start=$(date +%s); until c=$(temp); [ $(( $(date +%s) - start )) -ge 600 ] && awk "BEGIN{exit !($c <= 35.1)}"; do sleep 30; done
log "A4 cool start, cpu_max_c $(temp)"; "${PY[@]}" -m bench.board start npu $L > $R/A4.start.txt 2>&1
for p in 0 1; do log "A4 cool pass $p chip $(temp)"; probe reports/data/nd_m2_first50.json A4cool_p$p 1 $R/A4_cool.jsonl > /dev/null; done
for p in 0 1 2; do log "A4 warm-up pass $p chip $(temp)"; probe reports/data/nd_requests.json A4warm_p$p 1 $R/A4_warmup.jsonl > /dev/null; done
for p in 0 1; do log "A4 hot pass $p chip $(temp)"; probe reports/data/nd_m2_first50.json A4hot_p$p 1 $R/A4_hot.jsonl > /dev/null; done
log "A4 end chip $(temp)"; "${PY[@]}" -m bench.board log npu > $R/A4.lane.log 2>&1; "${PY[@]}" -m bench.board stop > /dev/null
printf 'probs reports/data/nd_requests.json %s npu A0b %s/A0b_baseline_again.jsonl\n' $L $R > $R/A0b.jobs
LAST_END=$(date +%s) bench/nd_queue.sh $R/A0b.jobs $R/A0b.log > /dev/null 2>&1
log "A0b done"
