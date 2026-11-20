#!/bin/zsh
# Amendment M9-S61 (#49): first diverging layer, llama-eval-callback stock vs patched (sync per layer). Arms P_a S PS P_b,
# 10 prompts x 5 runs each, a fresh process per run. Pushes the patched package and the prompt files (sha256 checked);
# deletes nothing. SM8650: after M9-S47 (order note 17 Nov 18:20); SM8750: after G's drivers listed below.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s61.sh sm8650 > results/nd/m9_s61.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592; COOL=35.1; DEF=4; SAFE=1; V=v75
          WAIT_FOR="run_m9_s4[4-9].sh|run_m9_s5[0-5].sh|run_m9_s57.sh|run_m9_s62.sh|run_probe_m9_s47.sh" ;;
  sm8750) export ANDROID_SERIAL=1d9c8f40; COOL=36.0; DEF=6; SAFE=3; V=v79
          WAIT_FOR="run_m9_49.sh|run_m9_50.sh|run_m9_s59.sh|run_m9_51.sh" ;;
  *) echo "usage: run_m9_s61.sh sm8650|sm8750"; exit 2 ;;
esac
OUT=results/nd/m9_evalcb_$CHIP; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
PROMPTS=reports/data/nd_evalcb_prompts.json; MODEL=/data/local/tmp/llm/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
PIN=/data/local/tmp/llm/llama.cpp; PATCH=/data/local/tmp/llm/nd_m3/pin-s49cb; PD=/data/local/tmp/llm/nd_evalcb
LPKG=$HOME/nd-m3-build/pin-s49cb/pkg/llama.cpp; PCOMMIT=b95c91b20
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}" && break; sleep 30; done; say "cooled to $c C"; }
say "M9-S61 driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S61' reports/nd/m9_cause_prereg.md || { say "M9-S61 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[ -s $HOME/nd-m3-build/pin-s49cb/MANIFEST.sha256 ] && [ -e $LPKG/lib/libggml-htp-$V.so ] && [ -e $LPKG/bin/llama-eval-callback ] || { say "not run: package missing (pin-s49cb with $V lib); queue moves on"; exit 0; }
(cd $LPKG && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "pin-s49cb fails its manifest; stop"; exit 1; }
[ -s $PROMPTS ] || { say "not run: $PROMPTS missing"; exit 0; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
# patched package: lib + the one binary
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt 500 ] || { say "board free ${free} MB < 500 MB; stop"; exit 1; }
adb shell mkdir -p $PATCH/bin $PD < /dev/null
adb push $LPKG/lib $PATCH/ < /dev/null | tail -1 >> $LOG; adb push $LPKG/bin/llama-eval-callback $PATCH/bin/ < /dev/null | tail -1 >> $LOG
bs=$(adb shell "cd $PATCH && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
ls_=$(cd $LPKG && { find ./lib -type f; echo ./bin/llama-eval-callback; } | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$bs" == "$ls_" ]] || { say "pin-s49cb push: sha256 mismatch; stop"; exit 1; }
pv=$(adb shell "LD_LIBRARY_PATH=$PATCH/lib ADSP_LIBRARY_PATH=$PATCH/lib $PATCH/bin/llama-eval-callback --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $pv == "commit $PCOMMIT"* ]] || { say "patched version check failed ($pv); stop"; exit 1; }
sv=$(adb shell "LD_LIBRARY_PATH=$PIN/lib ADSP_LIBRARY_PATH=$PIN/lib $PIN/bin/llama-eval-callback --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $sv == "commit 99b95488c"* ]] || { say "stock version check failed ($sv); stop"; exit 1; }
say "packages: patched $pv ($(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256), stock $sv"
# prompt files
TMP=$(mktemp -d); "${PY[@]}" -c "
import json,sys; d=json.load(open('$PROMPTS'))
for p in d['prompts']: open('$TMP/p%d.txt' % p['id'],'w').write(p['text'])"
adb push $TMP/. $PD/ < /dev/null | tail -1 >> $LOG
pb=$(adb shell "cd $PD && sha256sum p*.txt" < /dev/null | tr -d '\r' | sort | tr -s ' '); pl=$(cd $TMP && shasum -a 256 p*.txt | sort | tr -s ' ')
[[ "$pb" == "$pl" ]] || { say "prompt files: sha256 mismatch; stop"; exit 1; }
typeset -A NT; while read -r i n; do NT[$i]=$n; done < <("${PY[@]}" -c "
import json; [print(p['id'], p['n_tokens_with_bos']) for p in json.load(open('$PROMPTS'))['prompts']]")
say "10 prompt files pushed, sha256 equal"
last=$(( $(date +%s) - 600 ))
for spec in "P_a $PATCH $DEF" "S $PIN $DEF" "PS $PATCH $SAFE" "P_b $PATCH $DEF"; do
  arm=${spec%% *}; rest=${spec#* }; pkg=${rest%% *}; nt=${rest#* }
  [ -s $OUT/$arm.done ] && { say "arm $arm: done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  cool $last; t0=$(date +%s); bad=0; failed=0
  envs="LD_LIBRARY_PATH=$pkg/lib ADSP_LIBRARY_PATH=$pkg/lib"; [[ $nt == $DEF ]] || envs="$envs GGML_HEXAGON_NHVX=$nt"
  say "arm $arm start: $pkg, threads $nt, temp $(temp)"
  for rep in 0 1 2 3 4; do for i in 0 1 2 3 4 5 6 7 8 9; do
    f=$OUT/${arm}_p${i}_r${rep}.log
    adb shell "$envs timeout 900 $pkg/bin/llama-eval-callback -m $MODEL -f $PD/p$i.txt --device HTP0 -ngl 99 -c 4096 -fit off -lv 4 2>&1" < /dev/null > $f
    hw=$(grep -m1 -o "hwinfo: threads [0-9]*" $f); off=$(grep -m1 -o "offloaded [0-9]*/[0-9]* layers" $f)
    nin=$(grep -m1 -o "number of input tokens = [0-9]*" $f | grep -o "[0-9]*$")
    grep -q "result_output" $f || { failed=$((failed+1)); }
    [[ $hw == "hwinfo: threads $nt" && $off == "offloaded 29/29 layers" && $nin == ${NT[$i]} ]] || { bad=$((bad+1)); say "$arm p$i r$rep: validity ($hw; $off; tokens $nin vs ${NT[$i]})"; }
  done; done
  last=$(date +%s); print "bad=$bad failed=$failed seconds=$((last-t0))" > $OUT/$arm.done
  say "$arm done: 50 runs, invalid $bad, failed $failed, $(( (last-t0)/60 )) min, temp $(temp)"
done
"${PY[@]}" -m bench.nd_evalcb analyse $OUT --s61 > $OUT/result.json 2>&1
say "M9-S61 done: $("${PY[@]}" -c "import json; print(json.load(open('$OUT/result.json'))['s61'])" 2>/dev/null)"
