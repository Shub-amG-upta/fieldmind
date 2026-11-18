#!/bin/zsh
# Amendment M9-S85 (1.2, v75): G's M9-S83 HMX-only HVX thread cap on the SM8650, cap 1 (ND_HMX_NHVX=1) vs pinned default
# (4) and pinned 1 thread, palindromic D_a C_a T_a T_b C_b D_b, 20 prompts x 5. Copy of G's run_m9_s83.sh with v75 values.
# Mode 'if-ready': if pin-hmxcap is not on the laptop when its turn comes, exit so M9-S84 runs (no idle board);
# mode 'wait': wait for the package (second place in the queue, after M9-S84).
# Pushes pin-hmxcap (sha256 + --version); deletes nothing. Stops without a call if the package is not on the laptop.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s83.sh sm8650|sm8750 > results/nd/m9_s83_<chip>.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=sm8650; MODE=${1:-wait}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592 COOL_C=35.1; DEF=4; V=v75
          WAIT_FOR="run_m9_s81.sh"; [[ $MODE == wait ]] && WAIT_FOR="run_m9_s81.sh|run_m9_s84.sh|run_m9_s85.sh if-ready" ;;
  sm8750) export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0; DEF=6; V=v79
          WAIT_FOR="run_m9_s82.sh" ;;   # after M9-S82
  *) echo "usage: run_m9_s83.sh sm8650|sm8750"; exit 2 ;;
esac
export ALLOW_ERRORS=1
OUT=results/nd/m9_hmxcap_$CHIP; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3; P=$B/pin-hmxcap; L=$HOME/nd-m3-build/pin-hmxcap/pkg/llama.cpp; LC=$(cat results/nd/m9_s85_build.txt 2>/dev/null | head -1 | cut -c1-9)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S85 driver start ($CHIP, mode $MODE); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S85' reports/nd/m9_cause_prereg.md || { say "M9-S85 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
if [[ $MODE == if-ready ]]; then [ -s $HOME/nd-m3-build/pin-hmxcap/MANIFEST.sha256 ] && [ -s results/nd/m9_s85_build.txt ] || { say "build not ready: M9-S84 runs first (no idle board)"; exit 0; }
else until [ -s $HOME/nd-m3-build/pin-hmxcap/MANIFEST.sha256 ] && [ -s results/nd/m9_s85_build.txt ]; do sleep 60; done; fi
LC=$(head -1 results/nd/m9_s85_build.txt | cut -c1-9)
[ -s $HOME/nd-m3-build/pin-hmxcap/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-$V.so ] || { say "not run: pin-hmxcap with the $V library is not on the laptop; queue moves on"; exit 0; }
(cd $L && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "pin-hmxcap fails its manifest; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt 500 ] || { say "board free ${free} MB < 500 MB; stop"; exit 1; }
adb shell mkdir -p $P/bin < /dev/null
adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$bs" == "$ls_" ]] || { say "pin-hmxcap push: sha256 mismatch; stop"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $ver == "commit $LC"* ]] || { say "pin-hmxcap version check failed ($ver); stop"; exit 1; }
say "pin-hmxcap pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver; board free before push ${free} MB"
last=$(( $(date +%s) - 600 ))
for spec in "D_a pin" "C_a ls" "T_a t3" "T_b t3" "C_b ls" "D_b pin"; do
  arm=${spec%% *}; v=${spec#* }
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done   # board midnight window
  if [[ $v == pin || $v == t3 ]]; then print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl 99b95488c" > $OUT/$arm.jobs
  else print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $LC $P" > $OUT/$arm.jobs; fi
  say "arm $arm build ${v}"
  envs=""; [[ $v == ls ]] && envs="ND_HMX_NHVX=1"; [[ $v == t3 ]] && envs="GGML_HEXAGON_NHVX=1"
  say "$arm env '$envs'"
  ND_LANE_ENV="$envs" REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1)
  [[ $hw == "hwinfo: threads $DEF" ]] || say "$arm: thread count not $DEF ($hw): arm not valid"
  if [[ $v == ls ]]; then grep -q "nd hmxcap" $OUT/$arm.lane.log && say "$arm: 'nd hmxcap' in the lane log" || say "$arm: 'nd hmxcap' MISSING from the lane log: arm not valid"; fi
  s=$("${PY[@]}" -c "
import json,sys,statistics; sys.path.insert(0,'.')
from bench.nd_probs import analyse
from bench.nd_tune import record_hash, odd_calls
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
by={}
for r in rows[2:]:
    if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
lat=[r['latency_ms'] for r in rows if r.get('latency_ms')]
print('share', list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'], 'varying', sum(len(v)>1 for v in by.values()), 'odd', odd_calls(rows)['odd'], 'failed', sum(r['status']!='ok' for r in rows), 'at', sum('@' in (r.get('reply') or '') for r in rows), 'median_s', round(statistics.median(lat)/1000,3) if lat else None)")
  say "$arm done: $hw; $s"
done
say "M9-S85 done"
