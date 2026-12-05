#!/bin/zsh
# SM8650 queue, cause-line first (S, 2026-11-23 18:55; Shubham: "focus only on finding the cause line, queue those at the top").
# Waits for the running M9-S158 driver, then runs one item at a time. Before each item: if pin-line has arrived (G's build record on
# origin/nd-paper + its tarball in ~/Downloads, tarball sha256 = the record's), M9-S165 runs next (once). Otherwise the next
# already-registered filler runs, so the board is never idle: M9-S164 (~1 h) -> M9-S163 (~2.5 h) -> M9-S156 (~5 h).
# Unpacks the tarball into ~/nd-m3-build/pin-line/ (pkg/ + MANIFEST.sha256); deletes nothing; no trap; each driver stops its own server.
#   nohup caffeinate -dimsu zsh results/nd/chain_s_sm8650_cause.sh > results/nd/chain_s_sm8650_cause.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_cause.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REC=results/nd/m9_s165_sm8650/build_record_from_origin.txt; DEST=$HOME/nd-m3-build/pin-line
s165_ready() {
  [ -e $DEST/pkg/llama.cpp/lib/libggml-htp-v75.so ] && [ -s $REC ] && return 0
  git fetch -q origin nd-paper 2>/dev/null
  git cat-file -e origin/nd-paper:results/nd/m9_s165_build.txt 2>/dev/null || return 1
  mkdir -p ${REC:h}; git show origin/nd-paper:results/nd/m9_s165_build.txt > $REC
  want=$(awk '/^# Tarball/{getline; print; exit}' $REC | tr -d ' \r')
  tb=$(ls -t $HOME/Downloads/pin-line-*-pkg.tar.gz 2>/dev/null | head -1)
  [ -n "$tb" ] || { say "pin-line build record is on origin, tarball not in ~/Downloads yet"; return 1; }
  got=$(shasum -a 256 "$tb" | cut -d' ' -f1)
  [[ -n $want && $got == $want ]] || { say "pin-line tarball sha256 $got != record $want; not used"; return 1; }
  mkdir -p $DEST && tar -xzf "$tb" -C $DEST && say "pin-line unpacked from ${tb:t} (sha256 $got = record)" && return 0
  return 1
}
say "chain start; waiting for the M9-S158 driver"
while pgrep -f "run_m9_s157.sh sm8650" > /dev/null; do sleep 60; done
FILL=(run_m9_s164.sh:m9_s164_sm8650.out run_m9_s163.sh:m9_s163_sm8650.out run_m9_s156.sh:m9_s156.out)
s165_done=0
while true; do
  if [ $s165_done -eq 0 ] && s165_ready; then
    say "M9-S165 starts (cause line first)"
    BT=$REC WAIT_FOR=none-xyz zsh results/nd/run_m9_s165.sh sm8650 >> results/nd/m9_s165_sm8650.out 2>&1 < /dev/null
    say "M9-S165 driver ended rc=$?"; s165_done=1; continue
  fi
  [ ${#FILL} -eq 0 ] && break
  item=${FILL[1]}; FILL=(${FILL[2,-1]})
  say "filler ${item%%:*} starts (pin-line not here yet)"
  WAIT_FOR=none-xyz zsh results/nd/${item%%:*} >> results/nd/${item#*:} 2>&1 < /dev/null
  say "filler ${item%%:*} ended rc=$?"
done
if [ $s165_done -eq 0 ]; then
  say "fillers done; waiting for pin-line (checks every 5 min, up to 24 h)"
  for i in {1..288}; do s165_ready && { BT=$REC WAIT_FOR=none-xyz zsh results/nd/run_m9_s165.sh sm8650 >> results/nd/m9_s165_sm8650.out 2>&1 < /dev/null; say "M9-S165 driver ended rc=$?"; break; }; sleep 300; done
fi
say "chain done"
