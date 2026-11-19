#!/bin/zsh
# Amendment M9-S96 (v73): OnePlus Open (SM8550), pinned default vs pin-hmxcap ND_HMX_NHVX=1 vs pinned 1 thread,
# palindromic D_a C_a T_a T_b C_b D_b, 20 prompts x 5, date pinned, laptop port 8090. Files already pushed and checked.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s96.sh > results/nd/m9_s96.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=8b898790 ND_HOST_PORT_OFFSET=10 ND_DATE_STRING="26 Jul 2024" ALLOW_ERRORS=1
COOL_C=45.0; URL=http://localhost:8090
OUT=results/nd/m9_v73_sm8550; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf   # note 1: 3B cannot map
PKG=/data/local/tmp/llm/llama.cpp; HC=/data/local/tmp/llm/nd_m3/pin-hmxcap
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S96 driver start"
grep -q '^## Amendment M9-S96' reports/nd/m9_cause_prereg.md || { say "M9-S96 not in the pre-registration; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8550* ]] || { say "device is $soc; stop"; exit 1; }
[[ "$(adb shell sha256sum /data/local/tmp/llm/$MODEL < /dev/null | cut -c1-16)" == e98128a58563d115 ]] || { say "model sha differs; stop"; exit 1; }
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
last=$(( $(date +%s) - 600 ))
for spec in "D_a pin" "C_a cap" "T_a t1" "T_b t1" "C_b cap" "D_b pin"; do
  arm=${spec%% *}; v=${spec#* }
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: done before, skipped"; continue; }
  while true; do c=$(temp | cut -d' ' -f1); [[ $c != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; say "cool cpu_max_c=$c waited=$(( $(date +%s) - last ))s"; sleep 30; done
  temp > $OUT/$arm.before.txt
  case $v in pin) P=$PKG; B=99b95488c; E="";; cap) P=$HC; B=29fde96d6; E="ND_HMX_NHVX=1";; t1) P=$PKG; B=99b95488c; E="GGML_HEXAGON_NHVX=1";; esac
  ND_LANE_ENV="$E" "${PY[@]}" -m bench.board start npu $MODEL $P > $OUT/$arm.start.txt 2>&1 || { say "start failed ($arm); stop"; exit 1; }
  grep -q "\"ready_after_s\": null" $OUT/$arm.start.txt && { "${PY[@]}" -m bench.board log npu > $OUT/$arm.startfail.lane.log 2>&1; "${PY[@]}" -m bench.board stop > /dev/null 2>&1; say "arm $arm: server never healthy (see $arm.startfail.lane.log); stop, nothing scored"; exit 1; }
  for i in {1..60}; do curl -s $URL/health 2>/dev/null | grep -q ok && break; sleep 5; done
  say "arm $arm start ($v, env '$E', build $B, $(temp))"
  "${PY[@]}" -m bench.nd_probs run $REQ --url $URL --lane npu --model $MODEL --build $B --session $arm --reps 5 --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1 < /dev/null
  "${PY[@]}" -m bench.board log npu > $OUT/$arm.lane.log 2>&1; "${PY[@]}" -m bench.board stop > /dev/null 2>&1
  temp > $OUT/$arm.after.txt; last=$(date +%s)
  "${PY[@]}" -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  s=$("${PY[@]}" -c "
import json,sys,statistics; sys.path.insert(0,'.')
from bench.nd_tune import record_hash, odd_calls
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
by={}
for r in rows[2:]:
    if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
lp=[t['logprob'] for r in rows if r.get('tokens') for t in r['tokens'] if t.get('logprob') is not None]
lat=[r['latency_ms'] for r in rows if r.get('latency_ms')]
print('varying', sum(len(v)>1 for v in by.values()), 'odd', odd_calls(rows)['odd'], 'failed', sum(r['status']!='ok' for r in rows), 'of', len(rows), 'median_lp', round(statistics.median(lp),3) if lp else None, 'median_s', round(statistics.median(lat)/1000,3) if lat else None)")
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1); cap=$(grep -o "nd hmxcap[^(]*" $OUT/$arm.lane.log | head -1)
  say "$arm done: $hw ${cap:+; $cap}; $s; after $(cat $OUT/$arm.after.txt)"
  if [[ $arm == D_a ]]; then
    "${PY[@]}" -c "
import json,statistics,sys
rows=[json.loads(l) for l in open('$OUT/D_a.jsonl')]
lp=[t['logprob'] for r in rows if r.get('tokens') for t in r['tokens'] if t.get('logprob') is not None]
bad = sum(r['status']!='ok' for r in rows) > len(rows)/2 or (not lp) or statistics.median(lp) < -3.0
sys.exit(1 if bad else 0)" || { say "stop check: NPU path broken on this v73 (reading 0); other arms not run"; say "M9-S96 done"; exit 0; }
    say "stop check passed"
  fi
done
say "M9-S96 done"
