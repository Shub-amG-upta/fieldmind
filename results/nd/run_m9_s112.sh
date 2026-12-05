#!/bin/zsh
# Amendment M9-S112 (S, hot perplexity; copy of M9-S108): default runs H1-H5 BACK TO BACK (no cooling between them), then HF (thread fix) at once, SM8650 3B.
# Original header (M9-S108): llama-perplexity (wikitext-2 test, -c 512, 100 chunks): NPU default (D) vs NPU thread fix (F) vs board CPU (C),
# order D_a F_a C F_b D_b per model. SM8750: 3B then 1B (after M9-S105). Phone (sm8550): 1B. Stock package; text pushed + sha256 checked.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s108.sh sm8750 > results/nd/m9_s108_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-}
case $CHIP in
  sm8750) export ANDROID_SERIAL=1d9c8f40; COOL_C=36.0; DEF=6; FIX=3; MODELS=(${=${ND_PPL_MODELS:-3B Phi 1B}}); WAIT_FOR="run_m9_s101.sh|run_m9_s103.sh|run_m9_s104.sh|run_m9_s105.sh" ;;
  sm8650) export ANDROID_SERIAL=ab8f6592; COOL_C=35.1; DEF=4; FIX=1; MODELS=(3B); WAIT_FOR="run_m9_s106.sh|run_m9_s108.sh" ;;  # M9-S112  # S cell (M9-S108 SM8650 addendum)
  sm8550) export ANDROID_SERIAL=8b898790; COOL_C=45.0; DEF=4; FIX=1; MODELS=(1B); WAIT_FOR="run_m9_s102.sh" ;;
  *) echo "usage: run_m9_s108.sh sm8750|sm8550|sm8650"; exit 2 ;;
esac
OUT=results/nd/m9_pplhot_$CHIP; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
PKG=/data/local/tmp/llm/llama.cpp; TXT=$HOME/nd-data/wikitext2/wikitext-2-raw/wiki.test.raw; BT=/data/local/tmp/llm/nd_data/wiki.test.raw
TSHA=173c87a53759e0201f33e0ccf978e510c2042d7f2cb78229d9a50d79b9e7dd08
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S112 driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S112' reports/nd/m9_cause_prereg.md || { say "M9-S112 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $TXT | cut -d' ' -f1)" = $TSHA ] || { say "text sha differs on the laptop; stop"; exit 1; }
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
  for run in H1 H2 H3 H4 H5 HF; do
    f=$OUT/${m}_$run
    [ -s $f.log ] && grep -q 'Final estimate' $f.log && { say "$m $run: done before, skipped"; continue; }
    if [[ $run == H1 ]]; then
      while true; do t=$(temp | cut -d' ' -f1); [[ $t != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($t <= $COOL_C)}" && break; say "cool cpu_max_c=$t waited=$(( $(date +%s) - last ))s"; sleep 30; done
    fi
    case $run in H[1-5]) E=""; O="--device HTP0 -ngl 99";; HF) E="GGML_HEXAGON_NHVX=$FIX"; O="--device HTP0 -ngl 99";; esac
    tb=$(temp); awk "BEGIN{exit !(${tb%% *} >= 95)}" && { say "$m $run: cpu ${tb%% *} C >= 95 before the run: safety stop"; exit 1; }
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
say "M9-S112 done ($CHIP)"
