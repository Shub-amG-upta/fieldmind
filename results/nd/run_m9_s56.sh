#!/bin/zsh
# Amendment M9-S56 (#34): the 65 / 70 / 75 us waits on the SM8650 at 4 threads, 300-call arms, palindromic
# (W65_a W70_a W75_a W75_b W70_b W65_b). Runs only if M9-S55 read 1 (0 pooled odd calls at 100 us); checks that from
# M9-S55's rows. Pushes one build at a time from S's laptop (sha256 + --version against results/nd/m9_s56_builds.txt);
# deletes only the board folder it pushed (nd_m3/pin-swait65|70|75). Waits for every earlier SM8650 driver.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s56.sh > results/nd/m9_s56.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 COOL_C=35.1 ALLOW_ERRORS=1
OUT=results/nd/m9_sweep3_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; B=/data/local/tmp/llm/nd_m3
BUILDS=results/nd/m9_s56_builds.txt; S55=results/nd/m9_w100rate_sm8650
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S56 driver start; waiting for every earlier SM8650 driver"
grep -q '^## Amendment M9-S56' reports/nd/m9_cause_prereg.md || { say "M9-S56 not in the pre-registration; stop"; exit 1; }
while pgrep -f "run_m9_s4[4-9].sh|run_m9_s5[0-5].sh|run_probe_m9_s47.sh|run_m9_s57.sh|run_m9_s58.sh|run_m9_s62.sh|run_m9_s61.sh|run_m9_s63.sh|run_m9_s64.sh|run_m9_s65.sh|run_m9_s66.sh|run_m9_s67.sh|run_m9_s68.sh|run_m9_s69.sh|run_m9_s7[457].sh|run_m9_s80.sh|phi_push_then_s74" > /dev/null; do sleep 60; done
pooled=$("${PY[@]}" -c "
import json, sys; sys.path.insert(0, '.')
from bench.nd_tune import odd_calls
n = 0
for a in ('W100_a', 'W100_b'):
    rows = [json.loads(l) for l in open('$S55/' + a + '.jsonl')]
    assert len(rows) >= 300, a
    n += odd_calls(rows)['odd']
print(n)" 2>/dev/null)
[[ -n $pooled ]] || { say "not run: M9-S55's W100 rows are missing or incomplete"; exit 0; }
[[ $pooled == 0 ]] || { say "not run: M9-S55 did not read 1 ($pooled pooled odd calls at 100 us)"; exit 0; }
say "M9-S55 read 1 (0 pooled odd calls): M9-S56 runs"
[ -s $BUILDS ] || { say "not run: $BUILDS missing (G records the three builds' commits)"; exit 0; }
typeset -A C; while read -r w c; do [[ -n ${w:-} ]] && C[$w]=$c; done < $BUILDS
for w in 65 70 75; do [[ -n ${C[$w]:-} ]] || { say "not run: no commit for W$w in $BUILDS"; exit 0; }; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
cur=""
drop() {   # remove the sweep folder this driver pushed (always under nd_m3, never empty)
  local w=$1
  [[ $w == 65 || $w == 70 || $w == 75 ]] || return
  adb shell "rm -r /data/local/tmp/llm/nd_m3/pin-swait$w" < /dev/null
  say "deleted /data/local/tmp/llm/nd_m3/pin-swait$w (pushed by this driver)"
}
push() {   # push build w, dropping the previous one this driver pushed
  local w=$1 L=$HOME/nd-m3-build/pin-swait$1/pkg/llama.cpp P=$B/pin-swait$1
  [ -s $HOME/nd-m3-build/pin-swait$w/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-v75.so ] || { say "W$w package missing or not v75; stop"; exit 1; }
  (cd $L && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "W$w fails its manifest; stop"; exit 1; }
  if [[ -n $cur && $cur != $w ]]; then drop $cur; cur=""; fi
  local free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
  [ "$free" -ge 400 ] || { say "board free ${free} MB < 400 MB; stop"; exit 1; }
  adb shell mkdir -p $P/bin < /dev/null
  adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
  local bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
  local ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
  [[ "$bs" == "$ls_" ]] || { say "W$w push: sha256 mismatch; stop"; exit 1; }
  local ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
  [[ $ver == "commit ${C[$w]:0:9}"* ]] || { say "W$w version check failed ($ver, recorded ${C[$w]}); stop"; exit 1; }
  say "W$w pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver; board free before push ${free} MB"
  cur=$w
}
last=$(( $(date +%s) - 600 ))
for arm in W65_a W70_a W75_a W75_b W70_b W65_b; do
  w=${${arm%_*}#W}
  [ -s $OUT/$arm.jsonl ] && [ $(wc -l < $OUT/$arm.jsonl) -ge 300 ] && { say "arm $arm: done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  [[ $cur == $w ]] || push $w
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl ${C[$w]:0:9} $B/pin-swait$w" > $OUT/$arm.jobs
  REPS=15 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1)
  s=$("${PY[@]}" -c "
import json, sys; sys.path.insert(0, '.')
from bench.nd_tune import odd_calls
rows = [json.loads(l) for l in open('$OUT/$arm.jsonl')]
o = odd_calls(rows); e = sum(1 for x in o['odd_calls'] if x['call'] < 100)
print('odd', o['odd'], 'of', o['calls'], '(calls 1-100:', e, ', 101-300:', o['odd'] - e, ') failed', o['failed'])")
  say "$arm done: $hw; $s"
done
[[ -n $cur ]] && drop $cur
say "M9-S56 done"
