#!/bin/zsh
# Amendment M9-S225 (S, SM8650): M9-S209b unchanged except the model: Llama 3.2 1B Q4_0 (e98128a5..., 16 layers + output = 17), which varies on the pinned build on this chip (M9-G5e: 427 of 596).
# GGML_HEXAGON_NHVX=1; M9-S59's design on four arms D_a N1_a N1_b D_b, 100 calls each (nd_m9_first20.json x 5), the 3B.
# Package already staged at nd_m3/master-9a278b02b (results/nd/stage_master_9a278b02b.out); re-checked here. Deletes and pushes nothing.
# Preflight (not counted): one server start at the default, lane log parsed by bench.nd_s209 lane; any missing line -> stop.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s225.sh > results/nd/m9_s225.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 COOL_C=35.1 ALLOW_ERRORS=1
OUT=results/nd/m9_s225_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf
FULL=9a278b02b83d476d7c9758c8c91e32392f896e66; SHORT=${FULL[1,9]}; PKG=/data/local/tmp/llm/nd_m3/master-$SHORT
MANI=results/nd/packages/master-$SHORT.MANIFEST.sha256
SAFE_C=90.0
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S225 driver start"
grep -q '^## Amendment M9-S225 ' reports/nd/m9_cause_prereg.md || { say "M9-S225 not in the pre-registration; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
[[ "$(adb shell sha256sum /data/local/tmp/llm/$MODEL < /dev/null | cut -c1-16)" == e98128a58563d115 ]] || { say "model sha differs; stop"; exit 1; }
for f in ./bin/llama-server ./lib/libggml-hexagon.so ./lib/libggml-htp-v75.so ./lib/libllama-server-impl.so ./lib/libllama.so ./lib/libggml-base.so; do
  want=$(grep "  $f\$" $MANI | cut -d' ' -f1)
  [[ "$(adb shell sha256sum $PKG/${f#./} < /dev/null | tr -d '\r' | cut -d' ' -f1)" == $want ]] || { say "$PKG/${f#./}: sha256 differs from the manifest; stop"; exit 1; }
done
adb shell "LD_LIBRARY_PATH=$PKG/lib ADSP_LIBRARY_PATH=$PKG/lib $PKG/bin/llama-server --version 2>&1" < /dev/null | grep -q "commit $SHORT" || { say "$PKG: not commit $SHORT; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
# preflight: one start at the default, no call
if [ ! -s $OUT/preflight.ok ]; then
  "${PY[@]}" -m bench.board start npu $MODEL $PKG > $OUT/preflight.start.txt 2>&1; rc=$?
  "${PY[@]}" -m bench.board log npu > $OUT/preflight.lane.log 2>&1; "${PY[@]}" -m bench.board stop > /dev/null 2>&1
  { [ $rc -eq 0 ] && ! grep -q '"ready_after_s": null' $OUT/preflight.start.txt; } || { say "preflight: start failed or never healthy (rc $rc); stop"; exit 1; }
  pf=$("${PY[@]}" -m bench.nd_s209 lane $OUT/preflight.lane.log 17); prc=$?
  say "preflight lane lines: $pf"
  [ $prc -eq 0 ] || { say "preflight: a lane-log line the scorer reads is missing or wrong; stop (fix the parse and record it before any counted call)"; exit 1; }
  echo "$pf" > $OUT/preflight.ok
fi
last=$(date +%s)
for spec in "D_a -" "N1_a 1" "N1_b 1" "D_b -"; do
  arm=${spec%% *}; nt=${spec#* }
  [ -s $OUT/$arm.jsonl ] && [ $(wc -l < $OUT/$arm.jsonl) -ge 100 ] && { say "arm $arm: done before, skipped"; continue; }
  envs=""; [[ $nt == - ]] || envs="GGML_HEXAGON_NHVX=$nt"
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $SHORT $PKG" > $OUT/$arm.jobs
  say "arm $arm env '$envs'"
  ND_LANE_ENV="$envs" REPS=5 LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  t=$(temp); say "$arm done: rows $(wc -l < $OUT/$arm.jsonl | tr -d ' '); lane $("${PY[@]}" -m bench.nd_s209 lane $OUT/$arm.lane.log 17); chip after $t"
  c=${t%% *}; [[ $c != None ]] && awk "BEGIN{exit !($c >= $SAFE_C)}" && { say "safety: chip $c C after $arm; stop"; break; }
done
"${PY[@]}" -m bench.nd_s209 read $OUT 17 > $OUT/reading.json 2>&1
say "M9-S225 done: $(grep '"reading"' $OUT/reading.json)"
