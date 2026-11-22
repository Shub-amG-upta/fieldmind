#!/bin/zsh
# Amendment M9-S141 (reports/nd/m9_cause_prereg.md; G runs, SM8750): Llama 3.1 8B at the answer level with a frozen clean-share
# prediction. Renews M9-S112's agent design: load test (one NPU session, else two), then D_a F_a F_b D_b (D default 6 threads,
# F pin-hmxcap ND_HMX_NHVX=1), 20 agent prompts x 5, date pinned, cooling <= 36.0 C and >= 10 min. Scored by bench.nd_s141.
# Space step by Gagan BY HAND before this driver (M9-S112 note 1): the 8B must already be on the board; this driver pushes and
# deletes nothing (it only checks). No step starts after 2026-12-03 12:00 laptop time.
#   ANDROID_SERIAL=1d9c8f40 WAIT_FOR=<pattern> nohup caffeinate -dimsu zsh results/nd/run_m9_s141.sh > results/nd/m9_s141_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40} COOL_C=36.0 ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
WAIT_FOR=${WAIT_FOR:-"none-xyz"}; DEF=6
OUT=results/nd/m9_s141_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python); REQ=reports/data/nd_m9_first20.json; MODEL=Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3; P=$B/pin-hmxcap; L=$HOME/nd-m3-build/pin-hmxcap/pkg/llama.cpp; NPU=http://127.0.0.1:8080
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-12-03 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S141 driver start; waiting for: $WAIT_FOR"
grep -q "^## Amendments M9-S137 to M9-S141" reports/nd/m9_cause_prereg.md || { say "M9-S141 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[ $(date +%s) -lt $DEADLINE ] || { say "past the no-start time (2026-12-03 12:00): not run"; exit 0; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
want=$("${PY[@]}" -c "import sys; sys.path.insert(0,'.'); from bench.board import CANDIDATES; print(CANDIDATES['$MODEL'])" 2>/dev/null)
have=$(adb shell sha256sum /data/local/tmp/llm/$MODEL < /dev/null 2>/dev/null | awk '{print $1}')
[[ -n $want && $have == $want ]] || { say "the 8B is not on the board with the registered sha256 (Gagan's space step first); stop"; exit 0; }
[ -s $HOME/nd-m3-build/pin-hmxcap/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-v79.so ] || { say "pin-hmxcap (v79) not on this laptop; stop"; exit 1; }
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
bs=$(adb shell "cd $P 2>/dev/null && find . -type f | sort | xargs sha256sum" < /dev/null 2>/dev/null | tr -d '\r' | tr -s ' ')
[[ "$bs" == "$ls_" ]] || { say "pin-hmxcap on the board differs from the laptop's (push it by hand, sha-checked); stop"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
say "8B on the board (sha ok); pin-hmxcap equals the laptop's ($ver)"
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
# load test (no reading): one session, else two
SESS_ENV=""; SESS_ARGS=""
try_load() {   # $1 env, $2 args -> 0 if the lane starts and one agent prompt gives a non-garbage reply
  ND_LANE_ENV="$1" ND_LANE_ARGS="$2" "${PY[@]}" -m bench.board start npu $MODEL < /dev/null > $OUT/load.start.txt 2>&1 || return 1
  local i ok=0; for i in {1..150}; do curl -s -m 2 $NPU/health | grep -q ok && { ok=1; break; }; sleep 2; done
  [ $ok = 1 ] || { "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; return 1; }
  "${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench import nd_probs
req=json.load(open('$REQ'))['requests'][0]
r=nd_probs.call('$NPU', req) if hasattr(nd_probs,'call') else None
print(json.dumps(r)[:2000] if r else 'no call function')" > $OUT/load.reply.txt 2>&1
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/load.lane.log 2>&1; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1
  grep -q '"status": "ok"' $OUT/load.reply.txt && ! grep -q '@@@' $OUT/load.reply.txt; }
if try_load "" ""; then say "load test: one NPU session works"
elif try_load "GGML_HEXAGON_DEVICES=2" "--device HTP0,HTP1"; then SESS_ENV="GGML_HEXAGON_DEVICES=2"; SESS_ARGS="--device HTP0,HTP1"; say "load test: two NPU sessions"
else say "no reading: the 8B does not map (see load.*)"; exit 0; fi
last=$(( $(date +%s) - 600 ))
for spec in "D_a pin" "F_a cap" "F_b cap" "D_b pin"; do
  arm=${spec%% *}; v=${spec#* }
  [ -s $OUT/$arm.jsonl ] && { say "arm $arm: done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done
  if [[ $v == cap ]]; then print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl ${ver#commit } $P" > $OUT/$arm.jobs; envs="$SESS_ENV ND_HMX_NHVX=1"
  else print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl 99b95488c" > $OUT/$arm.jobs; envs="$SESS_ENV"; fi
  say "arm $arm ($v) env '${envs# }' args '$SESS_ARGS'"
  ND_LANE_ENV="${envs# }" ND_LANE_ARGS="$SESS_ARGS" REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1); [[ $hw == "hwinfo: threads $DEF" ]] || say "$arm: thread count not $DEF ($hw): arm not valid"
  [[ $v == cap ]] && { grep -q "nd hmxcap: HMX matmuls use 1" $OUT/$arm.lane.log && say "$arm: cap line ok" || say "$arm: cap line MISSING: arm not valid"; }
  say "$arm done: $("${PY[@]}" -c "import json,sys; sys.path.insert(0,'.'); from bench.nd_s135 import arm_stats; print(arm_stats([json.loads(l) for l in open('$OUT/$arm.jsonl')]))")"
done
"${PY[@]}" -m bench.nd_s141 read $OUT > $OUT/reading.json 2>&1
say "M9-S141 done: $(tr -d '\n' < $OUT/reading.json | cut -c1-400)"
