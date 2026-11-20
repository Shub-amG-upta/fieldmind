#!/bin/zsh
# Amendment M9-S101: LiteRT-LM on the NPU (Gemma 3 1B, SM8650 NPU model, QNN 2.34.0), two 300-call arms. Pushes its files to
# the new folder /data/local/tmp/llm/nd_litert_npu (sha256 checked), smoke call first (not counted), removes only its own
# model file at the end. Built on G's run_m9_s66.sh.
#   run by chain_sm8650_l.sh after M9-S84
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592; COOL_C=35.1
OUT=results/nd/m9_litert_npu_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
REQ=reports/data/nd_m9_first20.json; LD=$HOME/nd-litert-npu; BD=/data/local/tmp/llm/nd_litert_npu
MODEL=Gemma3-1B-IT_q4_ekv1280_sm8650.litertlm; BM=$BD/$MODEL
typeset -A SHA
SHA=(nd_litert_runner 37f0a9f8ef0fa91463a071d686a1f7a59cc8167e794f8834bf4fc759400f3274
     liblitert-lm.so d000b46697a43bfae6181f280240ddeff08ef25049902f42d54b35c519ec7764
     $MODEL 85d2ea5199802f913818d53897b3a304bcf983abb993393e6b1749fbdb005552)
ENVS="LD_LIBRARY_PATH=$BD/qnn:$BD/dispatch:$BD ADSP_LIBRARY_PATH=$BD/qnn ND_LITERT_DISPATCH_DIR=$BD/dispatch"
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
bsha() { adb shell sha256sum $1 < /dev/null 2>/dev/null | awk '{print $1}'; }
lsha() { shasum -a 256 $1 | cut -d' ' -f1; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
say "M9-S101 driver start"
grep -q '^## Amendment M9-S101' reports/nd/m9_cause_prereg.md || { say "M9-S101 not in the pre-registration; stop"; exit 1; }
for f in ${(k)SHA}; do [[ $(lsha $LD/$f) == $SHA[$f] ]] || { say "laptop $f sha256 differs; stop"; exit 1; }; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run nd_litert_runner < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt 1000 ] || { say "board free ${free} MB < 1000; stop"; exit 1; }
adb shell mkdir -p $BD/qnn $BD/dispatch $BD/prompts $BD/out < /dev/null
for f in ${(k)SHA}; do adb push $LD/$f $BD/$f < /dev/null > /dev/null; [[ $(bsha $BD/$f) == $SHA[$f] ]] || { say "$f sha256 differs after push; stop"; exit 1; }; done
for f in $LD/qnn/*.so $LD/dispatch/*.so; do sub=${${f:h}:t}; adb push $f $BD/$sub/ < /dev/null > /dev/null
  [[ $(bsha $BD/$sub/${f:t}) == $(lsha $f) ]] || { say "$sub/${f:t} sha256 differs after push; stop"; exit 1; }; done
adb shell chmod 755 $BD/nd_litert_runner < /dev/null
say "board files pushed, sha256 equal (free before ${free} MB)"
"${PY[@]}" -m bench.nd_litert calls $REQ $OUT/stage $BD --reps 15 | tee -a $LOG
adb push $OUT/stage/prompts/. $BD/prompts/ < /dev/null > /dev/null; adb push $OUT/stage/calls.tsv $BD/calls.tsv < /dev/null > /dev/null
# smoke: one call, not counted
adb shell "head -1 $BD/calls.tsv > $BD/smoke.tsv; rm -f $BD/out/smoke.jsonl; cd $BD && $ENVS ./nd_litert_runner $BM npu $BD/smoke.tsv $BD/out/smoke.jsonl 60 $BD/out" < /dev/null > $OUT/smoke.log 2>&1
adb pull $BD/out/smoke.jsonl $OUT/smoke.jsonl < /dev/null > /dev/null 2>&1
if ! grep -q '"status":"ok"' $OUT/smoke.jsonl 2>/dev/null || grep -q -i 'NPU accelerator could not be loaded' $OUT/smoke.log; then
  say "npu smoke failed (see smoke.log): stop before any counted call"; adb shell rm -f $BM < /dev/null; exit 1
fi
say "npu smoke ok: $(grep -o '"latency_ms":[0-9.]*' $OUT/smoke.jsonl)"
last=$(( $(date +%s) - 600 ))
for arm in N_a N_b; do
  [ -s $OUT/$arm.score.json ] && { say "arm $arm: already done, skipped"; continue; }
  cool $last
  "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json 2>/dev/null
  say "arm $arm start (npu, 300 calls) cpu_max_c=$(temp)"
  adb shell "rm -f $BD/out/$arm.jsonl; cd $BD && $ENVS ./nd_litert_runner $BM npu $BD/calls.tsv $BD/out/$arm.jsonl 60 $BD/out" < /dev/null > $OUT/$arm.runner.log 2>&1; rc=$?
  last=$(date +%s)
  "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json 2>/dev/null
  adb pull $BD/out/$arm.jsonl $OUT/$arm.jsonl < /dev/null > /dev/null 2>&1
  n=$(wc -l < $OUT/$arm.jsonl 2>/dev/null | tr -d ' ')
  grep -q 'backend=npu' $OUT/$arm.runner.log || say "arm $arm: WARNING runner log lacks backend=npu (invalid)"
  "${PY[@]}" -m bench.nd_litert score $OUT/$arm.jsonl > $OUT/$arm.score.json 2>&1
  say "arm $arm end rc=$rc rows=$n: $(.venv/bin/python -c "import json; d=json.load(open('$OUT/$arm.score.json')); print({k:d.get(k) for k in ('calls','odd','prompts_varying','prompts_text_varying','failed','median_gen_s')})") cpu_max_c=$(temp)"
done
adb shell rm -f $BM < /dev/null; say "removed only $BM (copy on the laptop) for M9-S97's free-space check"
say "M9-S101 done"
