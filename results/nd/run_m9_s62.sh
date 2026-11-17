#!/bin/zsh
# Amendment M9-S62 (#48): SM8650 twin of M9-51 (which HMX-matmul phase holds the race). Default 4 threads, one phase
# single-threaded per build: DQ1, AC1, OC1 (G's builds), against the pinned build (D). Palindromic:
# D DQ1 AC1 OC1 OC1 AC1 DQ1 D, 20 prompts x 5 per arm. Pushes the three packages (sha256 + --version); deletes nothing.
# Runs after M9-S47, before M9-S58 and M9-S56 (order 17 Nov 18:13).
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s62.sh > results/nd/m9_s62.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 COOL_C=35.1 ALLOW_ERRORS=1
OUT=results/nd/m9_phase_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3
typeset -A C=(dq1 0f8ae57e5 ac1 d0c7f9309 oc1 a02c5839c)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
WAIT_FOR="run_m9_s4[4-9].sh|run_m9_s5[0-5].sh|run_m9_s57.sh|run_probe_m9_s47.sh"
say "M9-S62 driver start; waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S62' reports/nd/m9_cause_prereg.md || { say "M9-S62 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
push() {
  local n=pin-$1 L=~/nd-m3-build/pin-$1/pkg/llama.cpp P=$B/pin-$1
  [ -s ~/nd-m3-build/$n/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-v75.so ] || { say "$n missing or not v75; stop"; exit 1; }
  (cd $L && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "$n fails its manifest; stop"; exit 1; }
  local free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
  [ "$free" -gt 500 ] || { say "board free ${free} MB < 500 MB; stop (no deletions)"; exit 1; }
  adb shell mkdir -p $P/bin < /dev/null
  adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
  local bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
  local ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
  [[ "$bs" == "$ls_" ]] || { say "$n push: sha256 mismatch; stop"; exit 1; }
  local ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
  [[ $ver == "commit ${C[$1]}" ]] || { say "$n version check failed ($ver); stop"; exit 1; }
  say "$n pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver; board free before push ${free} MB"
}
push dq1; push ac1; push oc1
last=$(( $(date +%s) - 600 ))
for spec in "D_a pin" "DQ1_a dq1" "AC1_a ac1" "OC1_a oc1" "OC1_b oc1" "AC1_b ac1" "DQ1_b dq1" "D_b pin"; do
  arm=${spec%% *}; v=${spec#* }
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  if [[ $v == pin ]]; then print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl 99b95488c" > $OUT/$arm.jobs
  else print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl ${C[$v]} $B/pin-$v" > $OUT/$arm.jobs; fi
  say "arm $arm build ${C[$v]:-99b95488c}"
  REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1); bh=$(grep -m1 -o "build [0-9]* ([0-9a-f]*)" $OUT/$arm.lane.log)
  [[ $hw == "hwinfo: threads 4" ]] || say "$arm: thread count not 4 ($hw): reported, arm not valid"
  s=$(env -u PYTHONPATH .venv/bin/python -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_probs import analyse
from bench.nd_tune import record_hash, odd_calls
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
by={}
for r in rows[2:]:
    if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
print('share', list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'], 'varying', sum(len(v)>1 for v in by.values()), 'odd', odd_calls(rows)['odd'], 'failed', sum(r['status']!='ok' for r in rows), 'at', sum('@' in (r.get('reply') or '') for r in rows))")
  say "$arm done: $hw; $bh; $s"
done
say "M9-S62 done"
