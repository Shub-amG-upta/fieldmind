#!/bin/zsh
# Amendment M9-S42: wait sweep 30-100 us on the SM8650 (v75), twin of M9-42 (W30 W40 W50 W60 W80 W100, palindromic,
# 12 arms). Gagan's run_m9_42.sh with the SM8650 serial, cooling, v75 library check and local package folder.
# Keeps at most one sweep build (W30-W80) on the board; deletes only the sweep folder it pushed itself,
# nd_m3/pin-swait<w>, before the next push (never pin-swait, W100, nor anything that was on the board before).
# Every push checked by sha256 and --version. Waits for M9-S39 (run_tune300.sh).
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s42.sh > results/nd/m9_s42.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 COOL_C=35.1 ALLOW_ERRORS=1
OUT=results/nd/m9_sweep2_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3
PKGS=/Users/shubhamgupta/Desktop/field-mind/device/nd_pkgs/m9_42   # Gagan's v75 packages, verified 17:40
typeset -A C=(30 a0ed4b466 40 c37f665a5 50 9a8ee2dc4 60 2cdd57685 80 77c7f07ee 100 f7a381369)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-17 12:00:00' +%s)
say "M9-S42 driver start; waiting for M9-S39"
grep -q '^## Amendment M9-S42' reports/nd/m9_cause_prereg.md || { say "M9-S42 not in the pre-registration; stop"; exit 1; }
while pgrep -f "results/nd/run_tune300.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
v100=$(adb shell "LD_LIBRARY_PATH=$B/pin-swait/lib ADSP_LIBRARY_PATH=$B/pin-swait/lib $B/pin-swait/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $v100 == "commit f7a381369" ]] || { say "W100 package on the board is not f7a381369 ($v100); stop"; exit 1; }
cur=""
push() {   # push sweep build w, deleting the previous sweep build first
  local w=$1 L=$PKGS/pin-swait$1/pkg/llama.cpp P=$B/pin-swait$1
  [ -s $PKGS/pin-swait$w/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-v75.so ] || { say "W$w package missing or not v75; stop"; exit 1; }
  if [[ -n $cur && $cur != $w ]]; then adb shell "rm -r $B/pin-swait$cur" < /dev/null; say "deleted $B/pin-swait$cur (our sweep build)"; cur=""; fi
  local free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
  [ "$free" -ge 230 ] || { say "board free ${free} MB < 230 MB; stop"; exit 1; }
  adb shell mkdir -p $P/bin < /dev/null
  adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
  local bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
  local ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
  [[ "$bs" == "$ls_" ]] || { say "W$w push: sha256 mismatch; stop"; exit 1; }
  local ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
  [[ $ver == "commit ${C[$w]}" ]] || { say "W$w version check failed ($ver); stop"; exit 1; }
  say "W$w pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver; board free before push ${free} MB"
  cur=$w
}
last=$(( $(date +%s) - 600 )); i=0
for w in 30 40 50 60 80 100 100 80 60 50 40 30; do
  i=$((i+1)); p=A; [ $i -gt 6 ] && p=B; arm=${p}_W$w
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  if [[ $w == 100 ]]; then pkg=$B/pin-swait; else [[ $cur == $w ]] || push $w; pkg=$B/pin-swait$w; fi
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl ${C[$w]} $pkg" > $OUT/$arm.jobs
  say "arm $arm build ${C[$w]} pkg $pkg"
  DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$arm.lane.log | head -1); bh=$(grep -m1 -o "build [0-9]* ([0-9a-f]*)" $OUT/$arm.lane.log)
  s=$(env -u PYTHONPATH .venv/bin/python -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_probs import analyse
from bench.nd_tune import record_hash
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
by={}
for r in rows[2:]:
    if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
print(list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'], 'varying', sum(len(v)>1 for v in by.values()), 'failed', sum(r['status']!='ok' for r in rows))")
  say "$arm done: $hw; $bh; share, prompts varying, failed: $s"
done
[[ -n $cur ]] && { adb shell "rm -r $B/pin-swait$cur" < /dev/null; say "deleted $B/pin-swait$cur (our sweep build)"; }
say "M9-S42 done"
