#!/bin/zsh
# #31 (G): pin, read back and restore the SM8750's CPU clocks. Needs root on the board (`su 0`).
#   zsh results/nd/pin_clocks.sh show                  print governor, min, max, cur of both policies (read-only)
#   zsh results/nd/pin_clocks.sh save <file>           save governor/min/max of both policies to <file> (laptop)
#   zsh results/nd/pin_clocks.sh pin <f0> <f6>         set min = max = f0 (policy0, CPUs 0-5) and f6 (policy6, CPUs 6-7);
#                                                      exit 1 unless both read back equal
#   zsh results/nd/pin_clocks.sh restore <file>        write the saved min/max/governor back; exit 1 unless read back equal
# The NPU (cDSP) clock is not exposed to Linux on this board (no devfreq node; checked 2026-11-17), so it is not pinned.
set -u
export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40}
C=/sys/devices/system/cpu/cpufreq
sh_root() { adb shell "su 0 sh -c '$1'" < /dev/null | tr -d '\r'; }
show() { sh_root "for p in 0 6; do echo policy\$p \$(cat $C/policy\$p/scaling_governor) \$(cat $C/policy\$p/scaling_min_freq) \$(cat $C/policy\$p/scaling_max_freq) \$(cat $C/policy\$p/scaling_cur_freq); done"; }
avail() { sh_root "cat $C/policy$1/scaling_available_frequencies" | tr ' ' '\n' | grep -qx "$2"; }
setp() {   # policy freq_min freq_max: widen first, then narrow, so no write is refused for min > max
  local lo=$(sh_root "cat $C/policy$1/cpuinfo_min_freq") hi=$(sh_root "cat $C/policy$1/cpuinfo_max_freq")
  sh_root "echo $lo > $C/policy$1/scaling_min_freq; echo $hi > $C/policy$1/scaling_max_freq; echo $3 > $C/policy$1/scaling_max_freq; echo $2 > $C/policy$1/scaling_min_freq"
}
case ${1:-} in
  show) show;;
  save) show | awk '{print $1, $2, $3, $4}' > $2; cat $2;;
  pin)
    avail 0 $2 && avail 6 $3 || { echo "pin: $2 / $3 not in the available frequencies"; exit 1; }
    setp 0 $2 $2; setp 6 $3 $3
    s=$(show); echo "$s"
    echo "$s" | awk -v a=$2 -v b=$3 '($1=="policy0" && $3==a && $4==a) {x++} ($1=="policy6" && $3==b && $4==b) {y++} END {exit !(x==1 && y==1)}' \
      || { echo "pin: read-back does not match"; exit 1; };;
  restore)
    [ -s $2 ] || { echo "restore: no saved file $2"; exit 1; }
    while read p gov mn mx; do sh_root "echo $gov > $C/$p/scaling_governor"; setp ${p#policy} $mn $mx; done < $2
    s=$(show); echo "$s"
    [[ "$(echo "$s" | awk '{print $1, $2, $3, $4}')" == "$(cat $2)" ]] || { echo "restore: read-back does not match the saved values"; exit 1; };;
  *) echo "usage: pin_clocks.sh show | save <file> | pin <f0> <f6> | restore <file>"; exit 2;;
esac
