#!/bin/zsh
# ST-1 note G3: Genie 1B (300 calls) and LiteRT CPU Gemma 3 1B (96 calls) on the SM8750 with ST-1's long texts.
#   nohup caffeinate -dimsu zsh results/nd/run_st1g_sm8750.sh > results/nd/st1g_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40; COOL_C=36.0
OUT=results/nd/st1_sm8750; mkdir -p $OUT; LOG=$OUT/st1g.log
PY=(env -u PYTHONPATH .venv/bin/python)
GREQ=reports/data/nd_stress_genie.json
CFG=genie_config_nd_cap60_sm8750.json
GEN=(--serial $ANDROID_SERIAL --config $CFG --ld-path /data/local/tmp/qairt/lib/aarch64-android --adsp-path /data/local/tmp/qairt/lib/hexagon-v79/unsigned)
BD=/data/local/tmp/llm/nd_litert; BM=/data/local/tmp/llm/model.litertlm
ENVS="LD_LIBRARY_PATH=$BD:/data/local/tmp/llm ADSP_LIBRARY_PATH=$BD:/data/local/tmp/llm"
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
bsha() { adb shell sha256sum $1 < /dev/null 2>/dev/null | cut -c1-16; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
say "ST-1 G3 driver start"
grep -q 'ST-1 note G3' reports/nd/m9_cause_prereg.md || { say "note G3 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $GREQ | cut -c1-16)" = a8297448c8e91335 ] || { say "Genie prompt file differs; stop"; exit 1; }
while pgrep -f "run_m9_s97.sh sm8750" > /dev/null; do sleep 60; done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
[[ $(bsha /data/local/tmp/genie_bundle/$CFG) == c219bd22fa06f029 && $(bsha $BM) == 1325ae366d31950f && $(bsha $BD/nd_litert_runner) == 04a6ffaf5256b8fb && $(bsha $BD/liblitert-lm.so) == d000b46697a43bfa ]] || { say "board files differ from the registered sha256; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run nd_litert_runner < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
last=$(( $(date +%s) - 600 ))
if [ ! -s $OUT/G.analysis.json ]; then
  cool $last; "${PY[@]}" -m bench.board temp > $OUT/G.before.json 2>&1
  say "arm G start (Genie 1B, reps 25) cpu_max_c=$(temp)"
  "${PY[@]}" -m bench.nd_genie run $GREQ --session G --reps 25 --out $OUT/G.jsonl $GEN > $OUT/G.client.txt 2>&1 < /dev/null; rc=$?
  last=$(date +%s); "${PY[@]}" -m bench.board temp > $OUT/G.after.json 2>&1
  "${PY[@]}" -m bench.nd_stress analyse $OUT/G.jsonl > $OUT/G.analysis.json 2>&1
  say "arm G end rc=$rc: $(.venv/bin/python -c "import json; d=list(json.load(open('$OUT/G.analysis.json')).values())[0]; d.pop('varying_ids',None); print(d)" 2>&1 | cut -c1-300) cpu_max_c=$(temp)"
fi
if [ ! -s $OUT/LR.score.json ]; then
  cool $last; "${PY[@]}" -m bench.board temp > $OUT/LR.before.json 2>&1
  "${PY[@]}" -m bench.nd_litert calls $GREQ $OUT/LR_stage $BD --reps 8 >> $LOG 2>&1
  adb shell "mkdir -p $BD/prompts_st1 $BD/out" < /dev/null; adb push $OUT/LR_stage/prompts/. $BD/prompts/ < /dev/null > /dev/null; adb push $OUT/LR_stage/calls.tsv $BD/calls_st1.tsv < /dev/null > /dev/null
  say "arm LR start (LiteRT CPU, Gemma 3 1B, 96 calls) cpu_max_c=$(temp)"
  adb shell "rm -f $BD/out/LR.jsonl; cd $BD && $ENVS ./nd_litert_runner $BM cpu $BD/calls_st1.tsv $BD/out/LR.jsonl 60 $BD/out" < /dev/null > $OUT/LR.runner.log 2>&1; rc=$?
  last=$(date +%s); "${PY[@]}" -m bench.board temp > $OUT/LR.after.json 2>&1
  adb pull $BD/out/LR.jsonl $OUT/LR.jsonl < /dev/null > /dev/null 2>&1
  n=$(wc -l < $OUT/LR.jsonl 2>/dev/null | tr -d ' ')
  if [[ $rc -eq 0 && ${n:-0} -eq 96 ]]; then "${PY[@]}" -m bench.nd_litert score $OUT/LR.jsonl > $OUT/LR.score.json; say "arm LR end: $(cut -c1-300 $OUT/LR.score.json)"
  else say "arm LR: runner rc=$rc, ${n:-0} rows: not run (context), nothing scored"; fi
fi
say "ST-1 G3 done"
