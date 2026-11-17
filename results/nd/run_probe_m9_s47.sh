#!/bin/zsh
# Amendment M9-S47 (#22): twin of M9-43 on the SM8650 (CTL, P4_a, P1, P4_b). Runs after M9-S51, before M9-S58 (order 17 Nov 15:50).
# Pushes pin-probe and pin-probectl from S's laptop (sha256 + --version checked); deletes only those two folders at the end.
# If the packages are not on the laptop within 2 h of its turn, it stops without any call.
#   nohup caffeinate -dimsu zsh results/nd/run_probe_m9_s47.sh > results/nd/m9_s47.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 COOL_C=35.1 ALLOW_ERRORS=1
OUT=results/nd/m9_probe_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3
typeset -A C=(pin-probe 5b0004f4b pin-probectl 797fa6e27)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say "M9-S47 driver start; waiting for every earlier SM8650 driver"
grep -q '^## Amendment M9-S47' reports/nd/m9_cause_prereg.md || { say "M9-S47 not in the pre-registration; stop"; exit 1; }
while pgrep -f "run_m9_s4[4-9].sh|run_m9_s5[0-5].sh|run_m9_s57.sh" > /dev/null; do sleep 60; done
T0=$(date +%s)
for n in pin-probectl pin-probe; do
  until [ -s ~/nd-m3-build/$n/MANIFEST.sha256 ] && [ -e ~/nd-m3-build/$n/pkg/llama.cpp/lib/libggml-htp-v75.so ]; do
    [ $(( $(date +%s) - T0 )) -lt 7200 ] || { say "not run: packages missing ($n not on the laptop after 2 h)"; exit 0; }; sleep 60; done
  (cd ~/nd-m3-build/$n/pkg/llama.cpp && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "$n fails its manifest; stop"; exit 1; }
done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
push() {
  local n=$1 L=~/nd-m3-build/$1/pkg/llama.cpp P=$B/$1
  local free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
  [ "$free" -gt 500 ] || { say "board free ${free} MB < 500 MB; stop (no deletions in M9-43)"; exit 1; }
  adb shell mkdir -p $P/bin < /dev/null
  adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
  local bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
  local ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
  [[ "$bs" == "$ls_" ]] || { say "$n push: sha256 mismatch; stop"; exit 1; }
  local ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
  [[ $ver == "commit ${C[$n]}" ]] || { say "$n version check failed ($ver); stop"; exit 1; }
  say "$n pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver; board free before push ${free} MB"
}
push pin-probectl; push pin-probe
last=$(( $(date +%s) - 600 ))
for spec in "CTL pin-probectl 1 4" "P4_a pin-probe 5 4" "P1 pin-probe 5 1" "P4_b pin-probe 5 4"; do
  arm=${spec%% *}; rest=${spec#* }; pkg=${rest%% *}; rest=${rest#* }; reps=${rest%% *}; thr=${rest#* }
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  envs=""; [[ $thr == 4 ]] || envs="GGML_HEXAGON_NHVX=$thr"
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl ${C[$pkg]} $B/$pkg" > $OUT/$arm.jobs
  say "arm $arm pkg $pkg reps $reps env '$envs'"
  ND_LANE_ENV="$envs" REPS=$reps DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$arm.lane.log | head -1)
  tot=$(grep -o "nd-probe-total .*" $OUT/$arm.lane.log | tail -1)
  s=$(env -u PYTHONPATH .venv/bin/python -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_probs import analyse
from bench.nd_tune import record_hash
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
by={}
for r in rows[2:]:
    if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
print(list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'] if len(rows)>3 else 'n/a', 'varying', sum(len(v)>1 for v in by.values()), 'failed', sum(r['status']!='ok' for r in rows))")
  say "$arm done: $hw; ${tot:-NO nd-probe-total line}; share, prompts varying, failed: $s"
  if [[ $arm == CTL ]]; then
    ck=$(echo "$tot" | awk '{print $3}'); df=$(echo "$tot" | awk '{print $5}')
    [[ -n $ck && $ck -gt 0 && $ck == $df ]] || { say "CTL failed (checked ${ck:-?}, differing ${df:-?}): probe not valid; stop"; exit 1; }
    say "CTL passed: every checked chunk differs ($ck)"
  fi
done
for n in pin-probectl pin-probe; do adb shell "rm -r $B/$n" < /dev/null; say "deleted $B/$n (pushed by this driver)"; done
say "M9-S47 done"
