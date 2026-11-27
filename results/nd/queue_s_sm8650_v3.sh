#!/bin/zsh
# SM8650 queue v3 (S, 2026-11-28; replaces v2, which only waited; Shubham: "it is by importance right"): by importance, with S202a day 1
# moved early only because day 2 must come >= 12 h later (so the board never waits for it).
# Order: wait for M9-S201 -> M9-S195d (-> M9-S195e only if S195d reads "like the pin", as registered) -> M9-S202a day 1 (1.5 h)
#        -> M9-S203 (ALFWorld) -> M9-S200 -> M9-S194r (evicts the S200 Q4_K_M file first, backed up, so the F16 1B can be re-pushed)
#        -> M9-S202a day 2 (its driver waits >= 12 h after day 1) -> M9-S198a (only if an 8B laptop copy is present: evicts two backed-up files first).
# Evictions follow Shubham's standing rule (back up, sha-check board = laptop = CANDIDATES, then delete; re-push when needed).
# Each step's own driver keeps every registered check; this file only orders them. Never kills anything.
#   [EIGHTB_SRC=<path>] nohup caffeinate -dimsu zsh results/nd/queue_s_sm8650_v3.sh > results/nd/queue_s_sm8650_v3.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592
LOG=results/nd/queue_s_sm8650_v3.log; say() { echo "$(date '+%F %T') q3: $*" | tee -a $LOG; }
PY=(env -u PYTHONPATH .venv/bin/python); G=/data/local/tmp/llm; P=results/nd/packages; ROOT=~/nd-m3-build
evict() {   # name laptop_copy -> delete on the board only if board sha = laptop sha = CANDIDATES
  local n=$1 lap=$2 want bs ls_
  want=$("${PY[@]}" -c "import sys;from bench.board import CANDIDATES as C;print(C.get(sys.argv[1],''))" $n)
  bs=$(adb shell "sha256sum $G/$n 2>/dev/null" < /dev/null | tr -d '\r' | cut -d' ' -f1); ls_=$(shasum -a 256 $lap 2>/dev/null | cut -d' ' -f1)
  [[ -z $bs ]] && { say "$n not on the board; nothing to evict"; return 0; }
  if [[ -n $want && $bs == $want && $ls_ == $want ]]; then adb shell rm $G/$n < /dev/null; say "evicted $n (board = laptop = CANDIDATES ${want:0:16}; laptop copy $lap)"
  else say "not evicted $n (board ${bs:0:16} laptop ${ls_:0:16} cand ${want:0:16})"; fi; }
idle() { while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done; }
say "queue v3 start; waiting for M9-S201"
while pgrep -f "zsh results/nd/run_m9_s20[1]" > /dev/null; do sleep 60; done
say "M9-S201 driver ended: $(tail -1 results/nd/m9_s201_sm8650/m9.log)"

screen() {   # run_id label sha -> stages G's package (sha + manifest + board sha + --version) and screens it
  local rid=$1 label=$2 sha=$3 d=$ROOT/$2/g DST=$G/nd_m3/$2
  [[ "$(shasum -a 256 $P/$label.tar.gz | cut -d' ' -f1)" == "$(awk '{print $1}' $P/$label.tar.gz.sha256)" ]] || { say "$rid: tarball sha differs; not run"; return 1; }
  [ -d $d ] || { mkdir -p $d && tar -xzf $P/$label.tar.gz -C $d; }
  local SRC=$d/pkg/llama.cpp MANI=$PWD/$P/$label.MANIFEST.sha256
  (cd $SRC && shasum -a 256 -c $MANI --quiet) || { say "$rid: package differs from its manifest; not run"; return 1; }
  idle; local files=(./bin/llama-server ${(f)"$(cd $SRC && ls ./lib/*.so)"}) bad=0 f want b ver
  for f in $files; do
    want=$(grep "  $f\$" $MANI | cut -d' ' -f1)
    adb shell mkdir -p $DST/${${f#./}:h} < /dev/null; adb push $SRC/$f $DST/${f#./} < /dev/null > /dev/null; adb shell chmod 755 $DST/${f#./} < /dev/null
    b=$(adb shell sha256sum $DST/${f#./} < /dev/null | tr -d '\r' | cut -d' ' -f1); [[ -n $want && $b == $want ]] || { bad=1; say "$rid: $f board sha differs"; }
  done
  ver=$(adb shell "LD_LIBRARY_PATH=$DST/lib ADSP_LIBRARY_PATH=$DST/lib $DST/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
  say "$rid: staged ${#files} files at $DST (bad=$bad); --version $ver"
  [[ $bad == 0 && $ver == "commit ${sha:0:9}"* ]] || { say "$rid: staging check failed; not run"; return 1; }
  sleep 600
  "${PY[@]}" -B -m bench.nd_rewrite_screen --rewrite-sha $sha --run-id $rid --serial ab8f6592 --threads 4 \
    --out results/nd/${(L)rid//-/_}_sm8650 --execute > results/nd/${(L)rid//-/_}_sm8650.out 2>&1
  say "$rid: $(tail -1 results/nd/${(L)rid//-/_}_sm8650.out)"; }
screen M9-S195d pr-99f2676e6 99f2676e6c99e089a1c3387d940b4daa1e377861
if grep -q "like the pin" results/nd/m9_s195d_sm8650.out 2>/dev/null; then screen M9-S195e pr-bf459be30 bf459be305bb9270154334f8d292854e01331e63
else say "M9-S195e not run: S195d did not read \"like the pin\" (registered condition)"; fi

idle; say "M9-S202a day 1"; WAIT_FOR=none-xyz-s202 zsh results/nd/run_m9_s202.sh sm8650 day1 > results/nd/m9_s202_sm8650_day1.out 2>&1 < /dev/null; say "M9-S202a day1 rc=$?: $(tail -1 results/nd/m9_s202_sm8650_day1.out)"

idle; say "M9-S203"; WAIT_FOR=none-xyz-s203 zsh results/nd/run_m9_s203.sh sm8650 > results/nd/m9_s203_sm8650.out 2>&1 < /dev/null; say "M9-S203 rc=$?: $(tail -1 results/nd/m9_s203_sm8650.out)"

idle
say "M9-S200"; WAIT_FOR=none-xyz-s200 zsh results/nd/run_m9_s200_sm8650.sh > results/nd/m9_s200_sm8650.out 2>&1 < /dev/null; say "M9-S200 rc=$?: $(tail -1 results/nd/m9_s200_sm8650/run.log)"

idle; evict Llama-3.2-3B-Instruct-Q4_K_M-from-q4.gguf $HOME/fieldmind-build/gguf/s200/Llama-3.2-3B-Instruct-Q4_K_M-from-q4.gguf
say "M9-S194r"; zsh results/nd/run_m9_s194r_sm8650.sh > results/nd/m9_s194r_sm8650.out 2>&1 < /dev/null; say "M9-S194r rc=$?: $(tail -1 results/nd/m9_s194r_sm8650/m9.log)"

idle; say "M9-S202a day 2 (driver waits >= 12 h after day 1)"; WAIT_FOR=none-xyz-s202 zsh results/nd/run_m9_s202.sh sm8650 day2 > results/nd/m9_s202_sm8650_day2.out 2>&1 < /dev/null; say "M9-S202a day2 rc=$?: $(tail -1 results/nd/m9_s202_sm8650_day2.out)"

EIGHTB_SRC=${EIGHTB_SRC:-$HOME/fieldmind-build/gguf/Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf}
if [[ -s $EIGHTB_SRC ]]; then
  idle
  evict Llama-3.2-3B-Instruct-Q8_0-pure.gguf $HOME/Downloads/Llama-3.2-3B-Instruct-Q8_0-pure.gguf
  evict gemma-3-1b-it-qat-F16.gguf $HOME/fieldmind-build/gguf/gemma-3-1b-it-qat-F16.gguf
  say "M9-S198a"; WAIT_FOR=none-xyz-s198 EIGHTB_SRC=$EIGHTB_SRC zsh results/nd/run_m9_s198.sh sm8650 > results/nd/m9_s198_sm8650.out 2>&1 < /dev/null; say "M9-S198a rc=$?: $(tail -1 results/nd/m9_s198_sm8650.out)"
else say "M9-S198a skipped: no 8B laptop copy at $EIGHTB_SRC (it runs after this queue once the file is here)"; fi

say "queue v3 done"
