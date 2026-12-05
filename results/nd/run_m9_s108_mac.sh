#!/bin/zsh
# M9-S108 note 2 (Mac cell): llama-perplexity, wikitext-2 test, -c 512, 100 chunks; 3B and 1B; Metal and Mac CPU, MT_a MC_a MC_b MT_b.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s108_mac.sh > results/nd/m9_s108_mac.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
OUT=results/nd/m9_ppl_mac; mkdir -p $OUT; LOG=$OUT/m9.log
BIN=$HOME/fieldmind-build/llama.cpp/build-host/bin/llama-perplexity
TXT=$HOME/nd-data/wikitext2/wikitext-2-raw/wiki.test.raw; TSHA=173c87a53759e0201f33e0ccf978e510c2042d7f2cb78229d9a50d79b9e7dd08
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S108 Mac cell driver start"
grep -q 'M9-S108 note 2, Mac cell' reports/nd/m9_cause_prereg.md || { say "Mac cell not registered; stop"; exit 1; }
[ "$(shasum -a 256 $TXT | cut -d' ' -f1)" = $TSHA ] || { say "text sha differs; stop"; exit 1; }
$BIN --version 2>&1 | grep -q 'commit 99b95488c' || { say "llama-perplexity not 99b95488c; stop"; exit 1; }
for m in 3B 1B; do
  case $m in 3B) MF=$HOME/fieldmind-build/gguf/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; MS=5aa3ece50ab33d09;;
             1B) MF=$HOME/fieldmind-build/gguf/Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf; MS=e98128a58563d115;; esac
  [ "$(shasum -a 256 $MF | cut -c1-16)" = $MS ] || { say "$m sha differs; stop"; exit 1; }
  for run in MT_a MC_a MC_b MT_b; do
    f=$OUT/${m}_$run; [ -s $f.log ] && grep -q 'Final estimate' $f.log && { say "$m $run: done before, skipped"; continue; }
    case $run in MT_*) O="-ngl 99";; MC_*) O="-ngl 0";; esac
    sleep 120; say "$m $run start ($O)"
    $BIN -m $MF -f $TXT -c 512 --chunks 100 ${=O} -fit off -lv 4 > $f.log 2>&1 < /dev/null
    say "$m $run done: $(grep -o 'Final estimate: PPL = [0-9.naninf]* +/- [0-9.]*' $f.log)"
  done
  for b in MT MC; do
    a=$(grep -o '\[[0-9]*\][0-9.naninf-]*' $OUT/${m}_${b}_a.log | tr -d '\n'); c=$(grep -o '\[[0-9]*\][0-9.naninf-]*' $OUT/${m}_${b}_b.log | tr -d '\n')
    [[ -n $a && $a == $c ]] && say "$m $b: a and b per-chunk sequences identical" || say "$m $b: a and b DIFFER"
  done
done
say "M9-S108 Mac cell done"
