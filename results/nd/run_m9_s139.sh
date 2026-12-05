#!/bin/zsh
# Amendments M9-S139 (SM8650, S) and M9-S140 (SM8750, G) (reports/nd/m9_cause_prereg.md): a forward test of the per-token race hazard.
# pin-hmxsel package, Llama 3.2 3B, 24 prompts (M9-S38 token ids at 250 / 500 / 1,000 / 2,000 tokens). Arms in order: R (reference,
# ND_HMX_NHVX=1, 2 reps), K_a (default threads, each call starts at cpu_max_c <= 45.0 C, 5 reps), W_a and W_b (default threads,
# 60 ST-1 warm-up calls not counted, then 5 reps back to back, temperature before every call), K_b. One server per arm, cooling
# before every start. Scoring: bench.nd_s139 score with the frozen laws. Deletes nothing; no trap (each arm stops its server).
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s139.sh sm8650 > results/nd/m9_s139_sm8650.out 2>&1 < /dev/null &
#   (G) WAIT_FOR=<pattern> nohup caffeinate -dimsu zsh results/nd/run_m9_s139.sh sm8750 > results/nd/m9_s140_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
case $CHIP in
  sm8650) export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}; COOL=35.1; DEF=4; V=v75; LAW=v75; ID=M9-S139
          WAIT_FOR=${WAIT_FOR:-"run_m9_s135.sh|run_m9_s137.sh"}; OUT=results/nd/m9_s139_sm8650 ;;
  sm8750) export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40}; COOL=36.0; DEF=6; V=v79; LAW=v79; ID=M9-S140
          WAIT_FOR=${WAIT_FOR:-"none-xyz"}; OUT=results/nd/m9_s140_sm8750 ;;
  *) echo "usage: run_m9_s139.sh sm8650|sm8750"; exit 2 ;;
esac
export ND_DATE_STRING="26 Jul 2024"   # not used by token-id prompts; set for the warm-up client's template path, as every 22 Nov run
mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python); MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; NPU=http://127.0.0.1:8080
PR=reports/data/nd_s139_prompts.json; LAWS=reports/data/nd_s139_laws.json; WU=reports/data/nd_stress_ids.json
B=/data/local/tmp/llm/nd_m3; P=$B/pin-hmxsel; L=$HOME/nd-m3-build/pin-hmxsel/pkg/llama.cpp; LC=$(head -1 results/nd/m9_s135_build.txt 2>/dev/null | cut -c1-9)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
lsha() { shasum -a 256 $1 | cut -d' ' -f1; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); [[ -n $c && $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}" && break; sleep 30; done; say "cooled to $c C"; }
healthy() { local i; for i in {1..150}; do curl -s -m 2 $NPU/health | grep -q ok && return 0; sleep 2; done; return 1; }
say "$ID driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q "^## Amendments M9-S137 to M9-S141" reports/nd/m9_cause_prereg.md || { say "$ID not in the pre-registration; stop"; exit 1; }
[[ $(lsha $PR) == 14774ceccdfd42d84bdc07ddbfdea77c9ff95725b5d1aa2c061cd8983b58f546 ]] || { say "$PR differs from the registered one; stop"; exit 1; }
[[ $(lsha $LAWS) == d35ccced61a699872c44009c379f1917d77eae7bb4b5ce2cbbdc3cc34b036f08 ]] || { say "$LAWS differs from the registered one; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[ -n "$LC" ] && [ -s $HOME/nd-m3-build/pin-hmxsel/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-$V.so ] || { say "not run: pin-hmxsel (with $V) is not on this laptop; queue moves on"; exit 0; }
(cd $L && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "pin-hmxsel fails its manifest; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
# the package on the board must equal the laptop's (pushed by M9-S135 / S136; pushed here only if missing or different)
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
bs=$(adb shell "cd $P 2>/dev/null && find . -type f | sort | xargs sha256sum" < /dev/null 2>/dev/null | tr -d '\r' | tr -s ' ')
if [[ "$bs" != "$ls_" ]]; then
  free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt 500 ] || { say "board free ${free} MB < 500 MB; stop"; exit 1; }
  adb shell mkdir -p $P/bin < /dev/null; adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
  bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
  [[ "$bs" == "$ls_" ]] || { say "pin-hmxsel push: sha256 mismatch; stop"; exit 1; }
fi
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $ver == "commit $LC"* ]] || { say "pin-hmxsel version check failed ($ver, want $LC); stop"; exit 1; }
say "pin-hmxsel on the board equals the laptop's by sha256; $ver"
last=$(( $(date +%s) - 600 ))
for spec in "R cap" "K_a hold" "W_a warm" "W_b warm" "K_b hold"; do
  arm=${spec%% *}; mode=${spec#* }
  [ -s $OUT/$arm.done ] && { say "arm $arm: done before, skipped"; continue; }
  h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done   # board midnight window
  cool $last; "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$arm.before.json 2>/dev/null
  envs=""; [[ $mode == cap ]] && envs="ND_HMX_NHVX=1"
  ND_LANE_ENV="$envs" "${PY[@]}" -m bench.board start npu $MODEL $P < /dev/null > $OUT/$arm.start.txt 2>&1 || { say "$arm: NPU start failed; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; exit 1; }
  healthy || { say "$arm: NPU lane not healthy; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; exit 1; }
  say "arm $arm ($mode, env '$envs') start, cpu $(temp) C"
  case $mode in
    cap)  "${PY[@]}" -m bench.nd_s139 run $PR --url $NPU --session $arm --reps 2 --out $OUT/$arm.jsonl < /dev/null > $OUT/$arm.client.txt 2>&1 ;;
    hold) "${PY[@]}" -m bench.nd_s139 run $PR --url $NPU --session $arm --reps 5 --out $OUT/$arm.jsonl --hold 45.0 < /dev/null > $OUT/$arm.client.txt 2>&1 ;;
    warm) "${PY[@]}" -m bench.nd_stress run $WU --url $NPU --session ${arm}_warmup --reps 5 --out $OUT/${arm}_warmup.jsonl --lane npu < /dev/null > $OUT/${arm}_warmup.client.txt 2>&1
          say "$arm: warm-up done ($(wc -l < $OUT/${arm}_warmup.jsonl | tr -d ' ') calls, not counted), cpu $(temp) C"
          "${PY[@]}" -m bench.nd_s139 run $PR --url $NPU --session $arm --reps 5 --out $OUT/$arm.jsonl < /dev/null > $OUT/$arm.client.txt 2>&1 ;;
  esac
  "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$arm.after.json 2>/dev/null
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$arm.lane.log 2>&1
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; last=$(date +%s)
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1); [[ $hw == "hwinfo: threads $DEF" ]] || say "$arm: thread count not $DEF ($hw): arm not valid"
  [[ $mode == cap ]] && { grep -q "nd hmxcap: HMX matmuls use 1" $OUT/$arm.lane.log && say "R: cap line in the lane log" || say "R: cap line MISSING: arm not valid"; }
  echo done > $OUT/$arm.done
  say "$arm done: $(wc -l < $OUT/$arm.jsonl | tr -d ' ') rows, ok $(grep -c '"status": "ok"' $OUT/$arm.jsonl), cpu after $(temp) C"
done
"${PY[@]}" -m bench.nd_s139 score $LAWS $LAW R=$OUT/R.jsonl K=$OUT/K_a.jsonl,$OUT/K_b.jsonl W=$OUT/W_a.jsonl,$OUT/W_b.jsonl > $OUT/score.json 2>&1
say "$ID done: $(.venv/bin/python -c "import json; d=json.load(open('$OUT/score.json')); print(d['laws'], 'P1', d['P1_falls_with_length'], 'P2', d['P2_warm_below_cool'])" 2>&1)"
