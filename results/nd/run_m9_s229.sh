#!/bin/zsh
# Amendment M9-S229 (reports/nd/m9_cause_prereg.md), SM8650, S: decoding hyperparameters. Does the NPU race persist at temperature 0.3,
# 1.2, and 0.8 without top-k / top-p / min-p truncation (seed 42 on every call), and does the released Fix A hold there?
# Arms D_a C_a C_b D_b: D = pinned 99b95488c default (4 HVX threads); C = released fix kit pin-fixkit (6da564e17), ND_HMX_NHVX=1.
# Requests reports/data/nd_s229_requests.json (20 agent prompts x 3 settings, per-request "sampling"), 5 reps, date pinned.
# Mechanics of run_m9_s113.sh (bench/nd_queue.sh, cooling <= 35.1 C and >= 10 min). Pushes nothing: pin-fixkit must already be on the
# board and equal tools/ndguard/fixkit/MANIFEST.sha256 by sha256, else stop. Deletes nothing. Waits for M9-S227r and the S228 chain.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s229.sh > results/nd/m9_s229_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 COOL_C=35.1 ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
unset ND_SAMPLING
OUT=results/nd/m9_s229_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_s229_requests.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3; P=$B/pin-fixkit; KITC=6da564e17
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-12-02 22:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S229 driver start (SM8650)"
grep -q '^## Amendment M9-S229 ' reports/nd/m9_cause_prereg.md || { say "M9-S229 not in the pre-registration; stop"; exit 1; }
[[ $(shasum -a 256 $REQ | cut -d' ' -f1) == f07a1f210a1adf51* ]] || { say "requests differ from the registered file; stop"; exit 1; }
[[ -z "$(git status --porcelain bench/nd_probs.py bench/nd_s229.py bench/nd_queue.sh $REQ results/nd/run_m9_s229.sh)" ]] || { say "S229 code has uncommitted changes; stop"; exit 1; }
say "code commit $(git log -1 --format=%H -- bench/nd_probs.py bench/nd_s229.py results/nd/run_m9_s229.sh)"
say "waiting for M9-S227r and the M9-S228 chain"
while pgrep -f "run_m9_s227r.sh|chain_s228.sh|run_m9_s228.sh" > /dev/null; do sleep 120; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 30; done
want=$(tr -s ' ' < tools/ndguard/fixkit/MANIFEST.sha256 | sort)
pkg_ok() { local bs; bs=$(adb shell "cd $P 2>/dev/null && find . -type f | sort | xargs sha256sum" < /dev/null 2>/dev/null | tr -d '\r' | tr -s ' ' | sort); [[ "$bs" == "$want" ]]; }
pkg_ok || { say "pin-fixkit on the board differs from tools/ndguard/fixkit/MANIFEST.sha256 (or is missing); stop (nothing pushed)"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | tr -d '\r')
echo "$ver" | grep -q "$KITC" || { say "pin-fixkit version check failed; stop"; exit 1; }
say "pin-fixkit on the board equals the manifest ($(echo "$want" | wc -l | tr -d ' ') files); version has $KITC"
last=$(( $(date +%s) - 600 ))
for spec in "D_a pin" "C_a kit" "C_b kit" "D_b pin"; do
  arm=${spec%% *}; v=${spec#* }
  [ -s $OUT/$arm.done ] && { say "arm $arm: done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  if [[ $v == pin ]]; then print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl 99b95488c" > $OUT/$arm.jobs; envs=""
  else pkg_ok || { say "arm $arm: pin-fixkit differs from the manifest; stop"; exit 1; }
       print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $KITC $P" > $OUT/$arm.jobs; envs="ND_HMX_NHVX=1"; fi
  say "arm $arm build $v env '$envs'"
  ND_LANE_ENV="$envs" REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  echo ok > $OUT/$arm.done
  say "$arm done: $(grep -o 'hwinfo: threads [0-9]*' $OUT/$arm.lane.log | head -1); $(grep -c . $OUT/$arm.jsonl) rows; $("${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_s229 import varying
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
print('varying record', varying(rows), 'text', varying(rows,'text'))")"
done
"${PY[@]}" -m bench.nd_s229 read $OUT > $OUT/reading.out 2>&1
say "M9-S229 done: $(cat $OUT/reading.out | tr -d '\n')"
