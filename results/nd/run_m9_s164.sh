#!/bin/zsh
# Amendment M9-S164 (11.18 redo, SM8650, S): hot perplexity. Copy of run_m9_s112.sh (M9-S164) with a generation heat phase before every H / HF
# run: the stock NPU lane serves ST-1's 12 prompts back to back until cpu_max_c >= 65.5 C (max 15 min), then the server stops and
# llama-perplexity starts at once. Runs C_a H_a HF_a H_b C_b (C cooled first). Deletes nothing; no trap.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s164.sh > results/nd/m9_s164_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=sm8650; export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}; COOL_C=35.1; DEF=4; FIX=1; MODELS=(3B)
WAIT_FOR=${WAIT_FOR:-"run_m9_s156.sh"}; HOT_C=65.5; HEAT_MAX_S=900
IDS=reports/data/nd_stress_ids.json; SMODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
OUT=results/nd/m9_s164_$CHIP; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
PKG=/data/local/tmp/llm/llama.cpp; TXT=$HOME/nd-data/wikitext2/wikitext-2-raw/wiki.test.raw; BT=/data/local/tmp/llm/nd_data/wiki.test.raw
TSHA=173c87a53759e0201f33e0ccf978e510c2042d7f2cb78229d9a50d79b9e7dd08
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S164 driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S164' reports/nd/m9_cause_prereg.md || { say "M9-S164 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $TXT | cut -d' ' -f1)" = $TSHA ] || { say "text sha differs on the laptop; stop"; exit 1; }
[ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "$IDS differs from the registered one (M9-S130 / S150); stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "device is $soc; stop"; exit 1; }
adb shell "LD_LIBRARY_PATH=$PKG/lib ADSP_LIBRARY_PATH=$PKG/lib $PKG/bin/llama-perplexity --version 2>&1" < /dev/null | grep -q 'commit 99b95488c' || { say "no llama-perplexity 99b95488c in $PKG; stop"; exit 1; }
if [[ "$(adb shell sha256sum $BT < /dev/null 2>/dev/null | cut -d' ' -f1)" != $TSHA ]]; then
  adb shell mkdir -p ${BT:h} < /dev/null; adb push $TXT $BT < /dev/null | tail -1 >> $LOG
  [[ "$(adb shell sha256sum $BT < /dev/null | cut -d' ' -f1)" == $TSHA ]] || { say "text sha differs on the board after push; stop"; exit 1; }
  say "text pushed, sha256 equal"
fi
while [[ -n "$(adb shell pidof llama-server llama-perplexity < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
last=$(( $(date +%s) - 600 ))
for m in $MODELS; do
  case $m in 3B) MF=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; MS=5aa3ece50ab33d09;; 1B) MF=Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf; MS=e98128a5;; Phi) MF=Phi-3.5-mini-instruct-Q4_0-pure-embq8.gguf; MS=952d95c215941c52;; Qwen3) MF=Qwen3-1.7B-Q4_0-pure-embq8.gguf; MS=4a4ebf10354822c4;; Gemma) MF=gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf; MS=3a229fece5683987;; esac
  [[ "$(adb shell sha256sum /data/local/tmp/llm/$MF < /dev/null | cut -c1-${#MS})" == $MS ]] || { say "$MF sha differs or missing; stop"; exit 1; }
  for run in C_a H_a HF_a H_b C_b; do
    f=$OUT/${m}_$run
    [ -s $f.log ] && grep -q 'Final estimate' $f.log && { say "$m $run: done before, skipped"; continue; }
    if [[ $run == C_* ]]; then
      while true; do t=$(temp | cut -d' ' -f1); [[ $t != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($t <= $COOL_C)}" && break; say "cool cpu_max_c=$t waited=$(( $(date +%s) - last ))s"; sleep 30; done
    else   # heat phase: generation on the stock NPU lane until HOT_C or HEAT_MAX_S, then stop the server
      t0=$(date +%s); k=0
      "${PY[@]}" -m bench.board start npu $SMODEL $PKG < /dev/null > $f.heat_start.txt 2>&1 && ! grep -q '"ready_after_s": null' $f.heat_start.txt || { "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; say "$run: heat server start failed; stop"; exit 1; }
      while true; do
        t=$(temp | cut -d' ' -f1)
        [[ $t != None ]] && awk "BEGIN{exit !($t >= 95)}" && { "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; say "$run heat: cpu $t C >= 95: safety stop"; exit 1; }
        [[ $t != None ]] && awk "BEGIN{exit !($t >= $HOT_C)}" && break
        [ $(( $(date +%s) - t0 )) -ge $HEAT_MAX_S ] && break
        "${PY[@]}" -m bench.nd_stress run $IDS --url http://127.0.0.1:8080 --session ${run}_heat$k --reps 1 --out $f.heat.jsonl --lane npu --stop-after-fails 3 < /dev/null >> $f.heat_client.txt 2>&1
        k=$((k + 1))
      done
      "${PY[@]}" -m bench.board log npu < /dev/null > $f.heat_lane.log 2>&1; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1
      for i in {1..30}; do [[ -z "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]] && break; sleep 2; done   # NPU session released
      say "$run heat phase: $k passes of 12, $(( $(date +%s) - t0 )) s, cpu $(temp)"
    fi
    case $run in C_*|H_*) E=""; O="--device HTP0 -ngl 99";; HF_*) E="GGML_HEXAGON_NHVX=$FIX"; O="--device HTP0 -ngl 99";; esac
    tb=$(temp); awk "BEGIN{exit !(${tb%% *} >= 95)}" && { say "$m $run: cpu ${tb%% *} C >= 95 before the run: safety stop"; exit 1; }
    echo "$tb" > $f.start_c
    say "$m $run start (env '$E', $O) temps $tb"
    adb shell "cd $PKG && LD_LIBRARY_PATH=$PKG/lib ADSP_LIBRARY_PATH=$PKG/lib $E ./bin/llama-perplexity -m /data/local/tmp/llm/$MF -f $BT -c 512 --chunks 100 $O -fit off -lv 4 2>&1" < /dev/null > $f.log 2>&1
    last=$(date +%s)
    s=$("${PY[@]}" -c "
import re
t=open('$f.log',errors='ignore').read()
fin=re.search(r'Final estimate: PPL = ([0-9.naninf]+)',t); ch=re.findall(r'\[(\d+)\]([0-9.]+|nan|inf|-nan)',t)
hw=re.search(r'hwinfo: threads (\d+)',t)
print('ppl',fin.group(1) if fin else None,'chunks',len(ch),'nonfinite',sum(v in ('nan','inf','-nan') for _,v in ch),'hwinfo',hw.group(1) if hw else None)")
    say "$m $run done: $s; temps after $(temp)"
  done
done
"${PY[@]}" -m bench.nd_s164 read $OUT > $OUT/reading.json 2>&1
say "M9-S164 done ($CHIP): $("${PY[@]}" -c "import json; r=json.load(open('$OUT/reading.json')); print(r.get('c_mean'), r.get('moved'), r.get('reading'))" 2>&1)"
