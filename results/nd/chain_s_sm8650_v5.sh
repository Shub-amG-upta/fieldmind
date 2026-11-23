#!/bin/zsh
# SM8650 queue v5, most important first (S; Shubham: "ok do it"). v4 with M9-S173 (synchronous loop, 300 warm calls) right after M9-S171,
# which is already running when v5 starts (its driver is the wait target; v5 never starts it). Before each item, runs the
# first item on this list that is ready and not yet run: M9-S171 (cause: synchronous loop / HVX release; needs pin-nopipe) -> M9-S167
# (heat, ~2 h) -> M9-S168 (size law; needs its committed predictions) -> M9-S172 (margin law, ~4 h; needs pin-nopipe) -> M9-S163 (filler)
# -> M9-S156 (filler). pin-nopipe is ready when G's record results/nd/m9_s171_build.txt is on origin and the tarball named there is in
# ~/Downloads with the record's sha256; it is then unpacked into ~/nd-m3-build/pin-nopipe/ (pkg/ + MANIFEST.sha256). Deletes nothing; no trap.
#   nohup caffeinate -dimsu zsh results/nd/chain_s_sm8650_v5.sh > results/nd/chain_s_sm8650_v5.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_v5.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REC=results/nd/m9_s171_sm8650/build_record_from_origin.txt; DEST=$HOME/nd-m3-build/pin-nopipe
nopipe_ready() {
  [ -e $DEST/pkg/llama.cpp/lib/libggml-htp-v75.so ] && [ -s $REC ] && return 0
  git fetch -q origin nd-paper 2>/dev/null
  git cat-file -e origin/nd-paper:results/nd/m9_s171_build.txt 2>/dev/null || return 1
  mkdir -p ${REC:h}; git show origin/nd-paper:results/nd/m9_s171_build.txt > $REC
  want=$(awk '/^# Tarball/{getline; print; exit}' $REC | tr -d ' \r')
  tb=$(ls -t $HOME/Downloads/pin-nopipe-*-pkg.tar.gz 2>/dev/null | head -1)
  [ -n "$tb" ] || { say "pin-nopipe record on origin, tarball not in ~/Downloads yet"; return 1; }
  got=$(shasum -a 256 "$tb" | cut -d' ' -f1)
  [[ -n $want && $got == $want ]] || { say "pin-nopipe tarball sha256 $got != record $want; not used"; return 1; }
  mkdir -p $DEST && tar -xzf "$tb" -C $DEST && say "pin-nopipe unpacked from ${tb:t} (sha256 = record)" && return 0
  return 1
}
s168_ready() { git cat-file -e HEAD:results/nd/m9_s168_models/predictions.json 2>/dev/null; }
always() { return 0; }
# name | driver | arg | out file | readiness check | needs record in BT
ITEMS=("M9-S173|run_m9_s173.sh|sm8650|m9_s173_sm8650.out|nopipe_ready|1"
       "M9-S167|run_m9_s167.sh|sm8650|m9_s167_sm8650.out|always|0"
       "M9-S168|run_m9_s168.sh|sm8650|m9_s168_sm8650.out|s168_ready|0"
       "M9-S172|run_m9_s172.sh|sm8650|m9_s172_sm8650.out|nopipe_ready|1"
       "M9-S163|run_m9_s163.sh||m9_s163_sm8650.out|always|0"
       "M9-S156|run_m9_s156.sh||m9_s156.out|always|0")
typeset -A DONE
say "chain v5 start; waiting for the running M9-S171 driver"
while pgrep -f "run_m9_s171.sh sm8650" > /dev/null; do sleep 60; done
deadline=$(( $(date +%s) + 36 * 3600 ))
while [ $(date +%s) -lt $deadline ]; do
  ran=0; left=0
  for it in $ITEMS; do
    IFS='|' read -r name drv arg out chk bt <<< "$it"
    [ -n "${DONE[$name]:-}" ] && continue
    left=$((left + 1))
    $chk || continue
    say "$name starts"
    if [ $bt = 1 ]; then BT=$REC WAIT_FOR=none-xyz zsh results/nd/$drv $arg >> results/nd/$out 2>&1 < /dev/null
    else WAIT_FOR=none-xyz zsh results/nd/$drv $arg >> results/nd/$out 2>&1 < /dev/null; fi
    say "$name ended rc=$?"; DONE[$name]=1; ran=1; break
  done
  [ $left -eq 0 ] && break
  [ $ran -eq 0 ] && sleep 300
done
say "chain v5 done (not run: $(for it in $ITEMS; do n=${it%%|*}; [ -z "${DONE[$n]:-}" ] && printf '%s ' $n; done))"
