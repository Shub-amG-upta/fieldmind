#!/bin/zsh
# For G's laptop (Shubham, 2026-11-17, while G sleeps): after M9-S49 ends on the SM8750, remove ONLY
# /data/local/tmp/llm/nd_m3/pin-s24chain from the board, so M9-S53's largest models fit. Before deleting, prove the
# laptop still holds a complete copy (so it can be pushed again): either the unpacked package matches all 134 lines of
# results/nd/pin-s24chain.sha256, or the tarball matches its sha256. If neither, nothing is deleted.
#   nohup caffeinate -ims zsh results/nd/free_s24chain_sm8750.sh > results/nd/free_s24chain_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
B=/data/local/tmp/llm/nd_m3/pin-s24chain; SUMS=results/nd/pin-s24chain.sha256
PKG=${PKG:-$HOME/nd-m3-build/pin-s24chain/pkg/llama.cpp}
TAR=${TAR:-$HOME/nd-m3-build/share_s24/pin-s24chain-e5b5ecbc0-pkg.tar.gz}
TAR_SHA=cfa8a4204fbf975c3196f146ce1f393c76b72e0196443efb83f69454603bc858
LOG=results/nd/free_s24chain_sm8750.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "waiting for M9-S49 (sm8750) to end"
until ! pgrep -f "run_m9_s49.sh" > /dev/null && grep -q "M9-S49 done (sm8750)" results/nd/m9_chain_sm8750/m9.log 2>/dev/null; do sleep 60; done
while [[ -n "$(adb shell pidof test-backend-ops < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; nothing deleted"; exit 1; }
backup=""
if [ -d $PKG ]; then
  n=$(cd $PKG && shasum -a 256 -c "$OLDPWD/$SUMS" 2>/dev/null | grep -c ': OK$'); total=$(wc -l < $SUMS | tr -d ' ')
  [ "$n" -eq "$total" ] && backup="unpacked package $PKG ($n / $total files equal by sha256)"
fi
if [ -z "$backup" ] && [ -s $TAR ] && [[ $(shasum -a 256 $TAR | cut -d' ' -f1) == $TAR_SHA ]]; then backup="tarball $TAR (sha256 equal)"; fi
[ -n "$backup" ] || { say "no verified laptop copy of pin-s24chain found (PKG=$PKG, TAR=$TAR); nothing deleted"; exit 1; }
say "laptop copy verified: $backup"
adb shell "[ -d $B ]" < /dev/null || { say "$B is not on the board (already removed); nothing to do"; exit 0; }
adb shell "rm -r $B" < /dev/null
adb shell "[ -d $B ]" < /dev/null && { say "$B still present after rm; check by hand"; exit 1; }
say "removed $B (G's push); board free now $(adb shell df -h /data < /dev/null | tail -1 | awk '{print $4}'). To restore: push the package back to $B and check sha256 against $SUMS"
