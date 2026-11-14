#!/bin/zsh
# Amendment M9-27: Q (no overlap of the HVX output copy with the next HMX job) and P20 (poll, 20 ms timeout), with the
# pinned control, on the SM8750. Waits for both builds and for M9-24; frees board space only by deleting our own finished
# build folders (pin-sreadback M9-23, pin-syncht M9-16, pin-sout M9-17; standing OK); pushes bin/llama-server and lib/
# (sha256 and --version checked); arms Q_a, P20_a, B0_a, Q_b, P20_b at the default 6 HVX threads.
# Runs after M9-25 and M9-26 (queued behind them; they were not moved).
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_overlap_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
typeset -A C=(sq 2df84d18b sp20 08c2af20b)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-15 14:00:00' +%s)
relaunch() { :; }   # queued after M9-25 and M9-26 (the human did not move them); nothing to relaunch
say "M9-27 driver start; waiting for the Q and P20 builds, M9-25 and M9-26"
for b in sq sp20; do until [ -s ~/nd-m3-build/pin-$b/MANIFEST.sha256 ] && [ -e ~/nd-m3-build/pin-$b/pkg/llama.cpp/lib/libggml-htp-v79.so ]; do sleep 30; done; done
while pgrep -f "results/nd/run_m9_2[45].sh" > /dev/null || pgrep -f "results/nd/run_6b_sm8750.sh" > /dev/null; do sleep 60; done   # after M9-25 and M9-26
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; relaunch; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
for d in pin-sreadback pin-syncht pin-sout; do
  if adb shell "[ -d /data/local/tmp/llm/nd_m3/$d ]" < /dev/null; then
    adb shell "rm -r /data/local/tmp/llm/nd_m3/$d" < /dev/null; say "deleted $d (our own finished build; standing OK)"
  fi
done
need=0; for b in sq sp20; do L=~/nd-m3-build/pin-$b/pkg/llama.cpp; need=$(( need + $(du -sk $L/lib $L/bin/llama-server | awk '{s+=$1} END {print int(s/1024)}') )); done; need=$((need+50))
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
say "board free ${free} MB, need about ${need} MB"
[ "$free" -gt "$need" ] || { say "not enough board space; stop"; relaunch; exit 1; }
for b in sq sp20; do
  L=~/nd-m3-build/pin-$b/pkg/llama.cpp; P=/data/local/tmp/llm/nd_m3/pin-$b
  adb shell mkdir -p $P/bin < /dev/null
  adb push $L/lib $P/ < /dev/null | tail -1 | tee -a $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 | tee -a $LOG
  bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
  ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
  [[ "$bs" == "$ls_" ]] || { say "$b push: sha256 mismatch; stop"; relaunch; exit 1; }
  ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
  say "$b pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver"
  [[ $ver == "commit ${C[$b]}" ]] || { say "$b version check failed; stop"; relaunch; exit 1; }
done
last=$(date +%s)
for arm in Q_a P20_a B0_a Q_b P20_b; do
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  case $arm in Q_*) b=sq;; P20_*) b=sp20;; B0_*) b="";; esac
  if [[ -z $b ]]; then build=99b95488c; pkg=""; else build=${C[$b]}; pkg=/data/local/tmp/llm/nd_m3/pin-$b; fi
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $build $pkg" > $OUT/$arm.jobs
  say "arm $arm build $build pkg '${pkg:-pinned}'"
  DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; relaunch; exit 1; }
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$arm.lane.log | head -1)
  bh=$(grep -m1 -o "build [0-9]* ([0-9a-f]*)" $OUT/$arm.lane.log)
  s=$(env -u PYTHONPATH .venv/bin/python -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_probs import analyse
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
print(list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'])")
  say "$arm done: $hw; $bh; primary share $s"
done
say "M9-27 done"
relaunch
