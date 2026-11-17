#!/bin/zsh
# Amendment M9-S59 (#46): the newest llama.cpp master on the SM8750 (G runs). Arms D_a T3_a T3_b D_b N6 UB4 UB5, 100 calls
# each. Needs results/nd/m9_s59_build.txt (one line: the full commit G built) and the package at
# ~/nd-m3-build/master-<short>/pkg/llama.cpp. Pushes it to nd_m3/master-<short> (sha256 + --version checked); deletes
# nothing. Waits for M9-48, M9-49 and M9-50.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s59.sh > results/nd/m9_s59.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_newmaster_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S59 driver start; waiting for M9-48, M9-49, M9-50"
grep -q '^## Amendment M9-S59' reports/nd/m9_cause_prereg.md || { say "M9-S59 not in the pre-registration; stop"; exit 1; }
while pgrep -f "run_m9_4[89].sh|run_m9_50.sh|rerun_run_m9_48.sh" > /dev/null; do sleep 60; done
[ -s results/nd/m9_s59_build.txt ] || { say "not run: results/nd/m9_s59_build.txt missing (G records the built commit)"; exit 0; }
FULL=$(head -1 results/nd/m9_s59_build.txt | tr -d ' \n'); SHORT=${FULL:0:9}
LPKG=$HOME/nd-m3-build/master-$SHORT/pkg/llama.cpp; PKG=/data/local/tmp/llm/nd_m3/master-$SHORT
[ -d $LPKG ] || { say "not run: package $LPKG not found"; exit 0; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -ge 500 ] || { say "board free ${free} MB < 500 MB; stop"; exit 1; }
adb shell mkdir -p $PKG/bin < /dev/null
adb push $LPKG/lib $PKG/ < /dev/null | tail -1 >> $LOG; adb push $LPKG/bin/llama-server $PKG/bin/ < /dev/null | tail -1 >> $LOG
b=$(adb shell "cd $PKG && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
l=$(cd $LPKG && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$b" == "$l" ]] || { say "master push: sha256 mismatch; stop"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$PKG/lib ADSP_LIBRARY_PATH=$PKG/lib $PKG/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $ver == "commit $SHORT"* ]] || { say "version check failed ($ver, recorded $FULL); stop"; exit 1; }
say "master $FULL pushed: $(echo "$l" | wc -l | tr -d ' ') files equal by sha256; $ver"
last=$(( $(date +%s) - 600 ))
for spec in "D_a - -" "T3_a 3 -" "T3_b 3 -" "D_b - -" "N6 6 -" "UB4 - 4" "UB5 - 5"; do   # N6: addendum 17 Nov 16:34
  arm=${spec%% *}; rest=${spec#* }; nt=${rest%% *}; ub=${rest#* }
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  envs=""; [[ $nt == - ]] || envs="GGML_HEXAGON_NHVX=$nt"; args=""; [[ $ub == - ]] || args="-ub $ub"
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $SHORT $PKG" > $OUT/$arm.jobs
  say "arm $arm env '$envs' args '$args'"
  ND_LANE_ENV="$envs" ND_LANE_ARGS="$args" REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw="$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*" $OUT/$arm.lane.log | head -1); $(grep -o "n_ubatch *= *[0-9]*" $OUT/$arm.lane.log | head -1)"
  s=$("${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_probs import analyse
from bench.nd_tune import record_hash
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
by={}
for r in rows[2:]:
    if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
print(list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'], 'varying', sum(len(v)>1 for v in by.values()), 'failed', sum(r['status']!='ok' for r in rows))")
  say "$arm done: $hw; share, prompts varying, failed: $s"
  if [[ $arm == N6 ]]; then n6=$(grep -oE "hvx [0-9]+" $OUT/N6.lane.log | head -1); [[ -n $n6 ]] || n6=$(grep -oE "hwinfo: threads [0-9]+" $OUT/N6.lane.log | head -1 | grep -oE "[0-9]+$" | sed "s/^/hvx /")
    [[ $n6 == "hvx 6" ]] && say "N6 valid: 6 HVX threads in the lane log" || say "N6 not valid (env not honoured): lane log shows '$n6'"; fi
done
say "M9-S59 done"
