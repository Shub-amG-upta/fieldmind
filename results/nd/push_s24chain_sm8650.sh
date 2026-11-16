#!/bin/zsh
# M9-S49 SM8650: push pin-s24chain (bin/test-backend-ops + lib/*.so) in the gap after M9-S45b pass LB, check every file by
# sha256 against results/nd/pin-s24chain.sha256 on the board, then start run_m9_s49.sh sm8650 (it waits for S46 and S48).
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592
PKG=$HOME/nd-m3-build/pin-s24chain/pkg/llama.cpp; P=/data/local/tmp/llm/nd_m3/pin-s24chain; SUMS=results/nd/pin-s24chain.sha256
LOG=results/nd/m9_chain_sm8650/push.log; mkdir -p ${LOG:h}
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "waiting for M9-S45b pass LB to end"
until grep -q "LB end" results/nd/length_sm8650_t2/run.log 2>/dev/null; do sleep 15; done
say "LB ended; pushing"
adb shell mkdir -p $P/bin $P/lib < /dev/null
files=(bin/test-backend-ops ${(f)"$(cd $PKG && ls lib/*.so)"})
for f in $files; do adb push $PKG/$f $P/$f < /dev/null > /dev/null || { say "push $f failed; stop"; exit 1; }; done
adb shell chmod 755 $P/bin/test-backend-ops < /dev/null
bad=0
for f in $files; do
  b=$(adb shell sha256sum $P/$f < /dev/null | cut -d' ' -f1); l=$(awk -v f="$f" '$2==f || $2=="./"f {print $1}' $SUMS)
  [[ -n $b && $b == $l ]] || { say "MISMATCH $f board '$b' list '$l'"; bad=1; }
done
[ $bad -eq 0 ] || { say "sha256 mismatch; stop (driver not started)"; exit 1; }
say "pushed ${#files} files, all equal by sha256; board free $(adb shell df -h /data < /dev/null | tail -1 | awk '{print $4}')"
nohup caffeinate -dimsu zsh results/nd/run_m9_s49.sh sm8650 > results/nd/m9_s49_sm8650.out 2>&1 < /dev/null &
say "run_m9_s49.sh sm8650 started (pid $!)"
