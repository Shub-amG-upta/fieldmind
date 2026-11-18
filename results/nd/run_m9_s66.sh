#!/bin/zsh
# Amendment M9-S66 (#60): LiteRT-LM C API v0.19.1 on the CPU and the Adreno GPU, Gemma 3 1B q4, 20 agent prompts x 5 per
# arm: C_a (cpu), G_a (gpu), G_b, C_b. One board per call:
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s66.sh sm8650|sm8750 > results/nd/m9_s66_<chip>.out 2>&1 < /dev/null &
# Needs LITERT_DIR (default ~/nd-litert) holding the Android nd_litert_runner and liblitert-lm.so (sha256 below); pushes
# those two files (22 MB) to /data/local/tmp/llm/nd_litert and the prompts; pushes the model only if MODEL_SRC is set
# and the board lacks it. Deletes nothing. Waits for the drivers queued before it on that board, by exact name.
set -u
cd "${0:A:h}/../.."
CHIP=${1:?usage: run_m9_s66.sh sm8650|sm8750}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592 COOL_C=35.1
          WAIT_FOR="run_probe_m9_s47.sh|run_m9_s61.sh|run_m9_s58.sh|run_m9_s63.sh|run_m9_s67.sh|run_m9_s64.sh|run_m9_s65.sh|run_m9_s69.sh|run_m9_s68.sh|run_m9_s56.sh" ;;   # S 18 Nov 11:42: last on the SM8650; start it only after s68 has passed its own wait (s68 lists s66)
  sm8750) export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0
          WAIT_FOR="run_m9_s61.sh|run_m9_s63.sh|run_m9_s67.sh|run_m9_s64.sh|run_m9_s69.sh|run_m9_s65.sh|run_m9_s68.sh" ;;   # after M9-S68 since the 06:05 link failure
  *) echo "usage: run_m9_s66.sh sm8650|sm8750"; exit 2 ;;
esac
OUT=results/nd/m9_litert_$CHIP; mkdir -p $OUT; LOG=$OUT/m9.log
REQ=reports/data/nd_m9_first20.json
LD=${LITERT_DIR:-$HOME/nd-litert}; BD=/data/local/tmp/llm/nd_litert; BM=/data/local/tmp/llm/model.litertlm
SHA_RUN=04a6ffaf5256b8fb254f166cf7802a550b83844b30747ab8ae95a87a40619558   # bench/nd_litert_build.sh (stub link; see there), NDK r29 API 31, image c012b817; reproducible
SHA_LIB=d000b46697a43bfae6181f280240ddeff08ef25049902f42d54b35c519ec7764
SHA_MOD=1325ae366d31950f137c9c357b9fa89448b176d76998180c08ceaca78bba98be
ENVS="LD_LIBRARY_PATH=$BD:/data/local/tmp/llm ADSP_LIBRARY_PATH=$BD:/data/local/tmp/llm"
GPU_LIBS=${GPU_LIBS:-}   # note 3: a folder of v0.19.1 accelerator libraries, pushed to $BD/gpu and put first
[[ -n $GPU_LIBS ]] && ENVS="LD_LIBRARY_PATH=$BD/gpu:$BD:/data/local/tmp/llm ADSP_LIBRARY_PATH=$BD/gpu:$BD:/data/local/tmp/llm"
PY=(env -u PYTHONPATH .venv/bin/python)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
bsha() { adb shell sha256sum $1 < /dev/null 2>/dev/null | awk '{print $1}'; }
cool() {
  while true; do
    c=$("${PY[@]}" -m bench.board temp 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])')
    now=$(date +%s)
    echo "$(date '+%F %T') cool cpu_max_c=$c waited=$((now-$1))s" >> $LOG
    if [[ $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}"; then return; fi
    sleep 30
  done
}
say "M9-S66 driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S66' reports/nd/m9_cause_prereg.md || { say "M9-S66 not in the pre-registration; stop"; exit 1; }
for f in nd_litert_runner liblitert-lm.so; do [ -s $LD/$f ] || { say "$LD/$f missing; stop"; exit 1; }; done
[[ $(shasum -a 256 $LD/nd_litert_runner | cut -d' ' -f1) == $SHA_RUN ]] || { say "runner sha256 differs from the registered one; stop"; exit 1; }
[[ $(shasum -a 256 $LD/liblitert-lm.so | cut -d' ' -f1) == $SHA_LIB ]] || { say "library sha256 differs; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run nd_litert_runner < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done
# files on the board, each checked by sha256 after the push
if [[ $(bsha $BM) != $SHA_MOD ]]; then
  [[ -n ${MODEL_SRC:-} ]] || { say "board model sha256 differs or missing; set MODEL_SRC to push it; stop"; exit 1; }
  adb push $MODEL_SRC $BM < /dev/null > /dev/null && [[ $(bsha $BM) == $SHA_MOD ]] || { say "model push failed; stop"; exit 1; }
fi
adb shell mkdir -p $BD/prompts $BD/out < /dev/null
for f in nd_litert_runner liblitert-lm.so; do adb push $LD/$f $BD/$f < /dev/null > /dev/null; done
adb shell chmod 755 $BD/nd_litert_runner < /dev/null
if [[ -n $GPU_LIBS ]]; then
  adb shell mkdir -p $BD/gpu < /dev/null
  for f in $GPU_LIBS/*.so; do adb push $f $BD/gpu/ < /dev/null > /dev/null
    [[ $(bsha $BD/gpu/${f:t}) == $(shasum -a 256 $f | cut -d' ' -f1) ]] || { say "gpu lib ${f:t} sha256 differs after push; stop"; exit 1; }; done
  say "gpu libs from $GPU_LIBS pushed to $BD/gpu (sha256 equal)"
fi
[[ $(bsha $BD/nd_litert_runner) == $SHA_RUN && $(bsha $BD/liblitert-lm.so) == $SHA_LIB ]] || { say "board sha256 of runner or library differs after push; stop"; exit 1; }
"${PY[@]}" -m bench.nd_litert calls $REQ $OUT/stage $BD --reps 5 | tee -a $LOG
adb push $OUT/stage/prompts/. $BD/prompts/ < /dev/null > /dev/null; adb push $OUT/stage/calls.tsv $BD/calls.tsv < /dev/null > /dev/null
say "board files: model $SHA_MOD, runner $SHA_RUN, library $SHA_LIB"
# smoke: one call on the gpu backend, or nothing is counted (skipped with CPU_ONLY=1, note 2 of the registration)
if [[ -z ${CPU_ONLY:-} ]]; then
adb shell "head -1 $BD/calls.tsv > $BD/smoke.tsv; rm -f $BD/out/smoke.jsonl; cd $BD && $ENVS ./nd_litert_runner $BM gpu $BD/smoke.tsv $BD/out/smoke.jsonl 60 $BD/out" < /dev/null > $OUT/smoke.log 2>&1
adb pull $BD/out/smoke.jsonl $OUT/smoke.jsonl < /dev/null > /dev/null 2>&1
grep -q '"status":"ok"' $OUT/smoke.jsonl 2>/dev/null || { say "gpu backend did not start (see smoke.log); stop before any counted call"; exit 1; }
say "gpu smoke ok: $(grep -o '"latency_ms":[0-9.]*' $OUT/smoke.jsonl)"
fi
last=$(( $(date +%s) - 600 ))
ARMS=("C_a cpu" "G_a gpu" "G_b gpu" "C_b cpu"); [[ -n ${CPU_ONLY:-} ]] && ARMS=("C_a cpu" "C_b cpu"); [[ -n ${GPU_ONLY:-} ]] && ARMS=("G_a gpu" "G_b gpu")
for spec in "${ARMS[@]}"; do
  arm=${spec%% *}; be=${spec#* }
  [ -s $OUT/$arm.score.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  cool $last
  "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json 2>/dev/null
  say "arm $arm backend $be"
  adb shell "rm -f $BD/out/$arm.jsonl; cd $BD && $ENVS ./nd_litert_runner $BM $be $BD/calls.tsv $BD/out/$arm.jsonl 60 $BD/out" < /dev/null > $OUT/$arm.runner.log 2>&1; rc=$?
  last=$(date +%s)
  "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json 2>/dev/null
  adb pull $BD/out/$arm.jsonl $OUT/$arm.jsonl < /dev/null > /dev/null 2>&1
  n=$(wc -l < $OUT/$arm.jsonl 2>/dev/null | tr -d ' ')
  [[ $rc -eq 0 && $n -eq 100 ]] || { say "arm $arm: runner rc=$rc, $n rows; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_litert score $OUT/$arm.jsonl > $OUT/$arm.score.json
  s=$(.venv/bin/python -c "import json; d=json.load(open('$OUT/$arm.score.json')); print('calls',d['calls'],'odd',d['odd'],'prompts varying',d['prompts_varying'],'text varying',d['prompts_text_varying'],'failed',d['failed'],'unscored',d['calls_without_score'],'median gen s',d['median_gen_s'])")
  say "$arm done ($be): $s"
done
say "M9-S66 done ($CHIP)"
