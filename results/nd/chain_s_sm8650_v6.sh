#!/bin/zsh
# SM8650 queue v6, most important first (S; Shubham: "if we can do mechanism lets do it"). M9-S174 (dmsyncht, needs pin-dmsync) first once
# its package lands; waits for the running M9-S167 driver (never starts it). Then, before each item, runs the first ready item not yet
# run: M9-S174 (dmsyncht; needs pin-dmsync) -> M9-S168 (size law) -> M9-S172 (margin law; pin-nopipe, already here) -> M9-S163 -> M9-S156
# (fillers). pin-dmsync is ready when G's record results/nd/m9_s174_build.txt is on origin and the tarball named there is in ~/Downloads
# with the record's sha256; it is then unpacked into ~/nd-m3-build/pin-dmsync/ (pkg/ + MANIFEST.sha256). Deletes nothing; no trap.
#   nohup caffeinate -dimsu zsh results/nd/chain_s_sm8650_v6.sh > results/nd/chain_s_sm8650_v6.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_v6.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REC=results/nd/m9_s174_sm8650/build_record_from_origin.txt; DEST=$HOME/nd-m3-build/pin-dmsync
dmsync_ready() {
  [ -e $DEST/pkg/llama.cpp/lib/libggml-htp-v75.so ] && [ -s $REC ] && return 0
  git fetch -q origin nd-paper 2>/dev/null
  git cat-file -e origin/nd-paper:results/nd/m9_s174_build.txt 2>/dev/null || return 1
  mkdir -p ${REC:h}; git show origin/nd-paper:results/nd/m9_s174_build.txt > $REC
  want=$(awk '/^# Tarball/{getline; print; exit}' $REC | tr -d ' \r')
  tb=$(ls -t $HOME/Downloads/pin-dmsync-*-pkg.tar.gz 2>/dev/null | head -1)
  [ -n "$tb" ] || { say "pin-dmsync record on origin, tarball not in ~/Downloads yet"; return 1; }
  got=$(shasum -a 256 "$tb" | cut -d' ' -f1)
  [[ -n $want && $got == $want ]] || { say "pin-dmsync tarball sha256 $got != record $want; not used"; return 1; }
  mkdir -p $DEST && tar -xzf "$tb" -C $DEST && say "pin-dmsync unpacked from ${tb:t} (sha256 = record)" && return 0
  return 1
}
s168_ready() { git cat-file -e HEAD:results/nd/m9_s168_models/predictions.json 2>/dev/null; }
always() { return 0; }
# name | driver | arg | out file | readiness check | needs record in BT
ITEMS=("M9-S174|run_m9_s174.sh|sm8650|m9_s174_sm8650.out|dmsync_ready|1"
       "M9-S168|run_m9_s168.sh|sm8650|m9_s168_sm8650.out|s168_ready|0"
       "M9-S172|run_m9_s172.sh|sm8650|m9_s172_sm8650.out|always|2"
       "M9-S163|run_m9_s163.sh||m9_s163_sm8650.out|always|0"
       "M9-S156|run_m9_s156.sh||m9_s156.out|always|0")
typeset -A DONE
say "chain v6 start; waiting for the running M9-S167 driver"
while pgrep -f "run_m9_s167.sh sm8650" > /dev/null; do sleep 60; done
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
    elif [ $bt = 2 ]; then BT=results/nd/m9_s171_sm8650/build_record_from_origin.txt WAIT_FOR=none-xyz zsh results/nd/$drv $arg >> results/nd/$out 2>&1 < /dev/null
    else WAIT_FOR=none-xyz zsh results/nd/$drv $arg >> results/nd/$out 2>&1 < /dev/null; fi
    say "$name ended rc=$?"; DONE[$name]=1; ran=1; break
  done
  [ $left -eq 0 ] && break
  [ $ran -eq 0 ] && sleep 300
done
say "chain v6 done (not run: $(for it in $ITEMS; do n=${it%%|*}; [ -z "${DONE[$n]:-}" ] && printf '%s ' $n; done))"
