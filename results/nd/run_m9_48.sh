#!/bin/zsh
# Amendment M9-48 (#26, SM8750 part): Qualcomm Genie (the board's Llama 3.2 1B W4A16 AI Hub bundle, v79) on the 20 agent
# prompts x 5 (GN) and on M9-S53's 1B length prompts up to 2,500 tokens (GA, GB), against llama.cpp's Llama-3.2-1B at the
# default 6 threads on the same length prompts (LA, LB). One smoke call first. Pushes the cap-60 Genie config (done at
# registration) and the 1B GGUF if absent (sha256 checked); deletes nothing. Waits for M9-47.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_48.sh > results/nd/m9_48.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40; COOL=36.0
OUT=results/nd/m9_genie_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python); URL=http://127.0.0.1:8080
AGENT=reports/data/nd_m9_first20.json; LREQ=reports/data/nd_genie_length_requests_sm8750_1b.json
LREQ_SHA=f96ebb9b8a2f5577955c88fa415314a3b8530c9fed3330230e3e99e1f51872a2
CFG=genie_config_nd_cap60_sm8750.json; CFG_SHA=c219bd22fa06f029b185ec0d8022f8846293faac3582365299b7c94c6d097b0b
IDS=results/nd/m9_fixlong_sm8750/ids_Llama-3.2-1B-Instruct.json
M1B=Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf; M1B_SHA=$("${PY[@]}" -c "import json; print(json.load(open('results/nd/m9_sweep_models/Llama-3.2-1B-Instruct.json'))['sha256'])")
GEN=(--serial $ANDROID_SERIAL --config $CFG --ld-path /data/local/tmp/qairt/lib/aarch64-android --adsp-path /data/local/tmp/qairt/lib/hexagon-v79/unsigned)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-19 18:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}" && break; sleep 30; done; say "cooled to $c C"; }
say "M9-48 driver start; waiting for M9-47"
grep -q '^## Amendment M9-48' reports/nd/m9_cause_prereg.md || { say "M9-48 not in the pre-registration; stop"; exit 1; }
[[ $(shasum -a 256 $LREQ | cut -d' ' -f1) == $LREQ_SHA ]] || { say "length request file sha256 differs; stop"; exit 1; }
while pgrep -f "run_m9_47.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
b=$(adb shell sha256sum /data/local/tmp/genie_bundle/$CFG < /dev/null | cut -d' ' -f1)
[[ $b == $CFG_SHA ]] || { say "Genie config sha256 differs ($b); stop"; exit 1; }
say "request file and Genie config checked by sha256"
# smoke call (not counted): one agent prompt, one call
"${PY[@]}" -m bench.nd_genie run $AGENT --session SMOKE --reps 1 --limit 1 --out $OUT/smoke.jsonl $GEN < /dev/null >> $LOG 2>&1
st=$("${PY[@]}" -c "import json; r=[json.loads(l) for l in open('$OUT/smoke.jsonl')][-1]; print(r['status'], r.get('rc'), (r.get('stderr_tail') or '')[-120:].replace(chr(10),' '))" 2>/dev/null)
say "smoke call: $st"
[[ $st == ok* ]] || { say "Genie smoke call failed; stop (no counted call made)"; exit 1; }
last=$(( $(date +%s) - 600 ))
genie_pass() {   # session file order
  local s=$1 f=$2 o=${3:-}; local out=$OUT/$s.jsonl n=$4
  [ -s $out ] && [ $(wc -l < $out) -ge $n ] && { say "$s done before, skipped"; return; }
  [ $(date +%s) -lt $DEADLINE ] || { say "deadline: $s not run"; return 1; }
  cool $last; "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$s.before.json 2>/dev/null
  say "$s start (Genie), temp $(temp)"
  local oarg=(); [[ -n $o ]] && oarg=(--order $o)   # an array: zsh passes "${o:+--order $o}" as one word (fixed 14:05, GA/GB had made no call)
  "${PY[@]}" -m bench.nd_genie run $f $oarg --session $s --reps 5 --out $out $GEN < /dev/null >> $LOG 2>&1
  "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$s.after.json 2>/dev/null
  last=$(date +%s); say "$s end: rows $(wc -l < $out | tr -d ' '), temp $(temp)"
}
llama_pass() {   # session order
  local s=$1 o=$2; local out=$OUT/$s.jsonl
  [ -s $out ] && { say "$s done before, skipped"; return; }
  [ $(date +%s) -lt $DEADLINE ] || { say "deadline: $s not run"; return 1; }
  if [[ "$(adb shell sha256sum /data/local/tmp/llm/$M1B < /dev/null 2>/dev/null | cut -d' ' -f1)" != $M1B_SHA ]]; then
    adb push ~/fieldmind-build/gguf/$M1B /data/local/tmp/llm/ < /dev/null | tail -1 >> $LOG
    [[ "$(adb shell sha256sum /data/local/tmp/llm/$M1B < /dev/null | cut -d' ' -f1)" == $M1B_SHA ]] || { say "1B push: sha256 mismatch; stop"; exit 1; }
    say "pushed $M1B (sha256 equal; left on the board, nothing deleted)"
  fi
  cool $last
  "${PY[@]}" -m bench.board start npu $M1B < /dev/null > $OUT/$s.start.txt 2>&1 || { say "$s: start failed; stop"; exit 1; }
  ok=0; for i in {1..150}; do curl -s -m 2 $URL/health | grep -q ok && { ok=1; break; }; sleep 2; done
  [ $ok = 1 ] || { say "$s: lane not healthy; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$s.lane.log 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$s.lane.log | head -1); say "$s start (llama.cpp 1B): $hw; temp $(temp)"
  [[ $hw == "hwinfo: threads 6" ]] || { say "$s: thread count not 6; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  "${PY[@]}" -m bench.nd_length_sweep run $IDS --url $URL --session $s --order $o --reps 5 --out $out --model $M1B < /dev/null >> $LOG 2>&1
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$s.lane.log 2>&1
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null
  last=$(date +%s); say "$s end: rows $(wc -l < $out | tr -d ' '), temp $(temp)"
}
genie_pass GN $AGENT "" 100 || true
genie_pass GA $LREQ A 360 || true
llama_pass LA A || true
genie_pass GB $LREQ B 360 || true
llama_pass LB B || true
"${PY[@]}" -m bench.nd_genie analyse $OUT/GN.jsonl > $OUT/result_agent.json 2>&1
"${PY[@]}" -m bench.nd_genie analyse-lengths $OUT/GA.jsonl $OUT/GB.jsonl > $OUT/result_lengths.json 2>&1
"${PY[@]}" -c "
import json, sys; sys.path.insert(0, '.')
from bench.nd_length_sweep import varying_cells
for p in ['LA', 'LB']:
    try: rows = [json.loads(l) | {'_order': i} for i, l in enumerate(open('$OUT/' + p + '.jsonl')) if l.strip()]
    except FileNotFoundError: continue
    print(p, 'llama.cpp 1B long cells', varying_cells(rows)[p])
" >> $LOG 2>&1
say "M9-48 done"
