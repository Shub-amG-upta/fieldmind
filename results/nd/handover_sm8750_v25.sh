#!/bin/zsh
# SM8750 handover v25 (G, 2026-11-26 02:5x laptop clock). TASKS row 6b (Shubham, 26 Nov 01:25): S185 r2 after S178 r2 and its restore,
# ahead of S184. It arrived after queue v24 had started S184 (02:20), so S184 is left to finish. At S184's end this script:
#   1. stops queue v24 in its 600 s sleep before S160 (S's run_m9_s185_retry.sh refuses while a chain_g_sm8750 supervisor runs);
#   2. restores the three files evicted for S178 r2 (manifest results/nd/m9_board_evict_2026-11-25_sm8750.txt): adb push from the
#      laptop copy, sha256 on the board equal to the manifest, or stop. Deletes nothing;
#   3. 600 s, then results/nd/run_m9_s185_retry.sh --execute (S's script, unchanged);
#   4. 600 s, M9-S160; 600 s, M9-S161 (as v24 had them).
# This file's name must not contain the supervisor pattern the retry script checks for.
#   nohup caffeinate -dimsu zsh results/nd/handover_sm8750_v25.sh > results/nd/handover_sm8750_v25.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz COOL_C_SM8750=42.0)
Q=results/nd/chain_g_sm8750_queue_v24; MAN=results/nd/m9_board_evict_2026-11-25_sm8750.txt; G=/data/local/tmp/llm
say() { echo "$(date '+%F %T') handover v25: $*"; }
say "start; waiting for 'M9-S184 rc=' in the v24 log"
until grep -q 'M9-S184 rc=' $Q.out; do sleep 30; done
say "v24: $(grep 'M9-S184 rc=' $Q.out | tail -1)"
for p in ${(f)"$(pgrep -f "${Q:t}.sh")"}; do pkill -P $p sleep 2>/dev/null; kill $p 2>/dev/null; done
sleep 5; [[ -z "$(pgrep -f "${Q:t}.sh")" ]] || { say "v24 still running; stop"; exit 1; }
say "v24 stopped before S160"; echo "$(date '+%F %T') queue v24: stopped by handover v25 before M9-S160" >> $Q.out
pids=$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r'); [[ -z $pids ]] || { say "a model process is running on the board ($pids); stop"; exit 1; }
ok=1
for line in ${(f)"$(sed -n '3,5p' $MAN)"}; do
  f=${line%% *}; rest=${line#* }; sz=${rest%% *}; rest=${rest#* }; sha=${rest%% *}; src=${rest#* }
  if [[ "$(adb shell "sha256sum $f 2>/dev/null" < /dev/null | tr -d '\r' | cut -d' ' -f1)" == $sha ]]; then say "${f:t} already on the board, sha256 equal"; continue; fi
  [[ "$(shasum -a 256 $src | cut -d' ' -f1)" == $sha ]] || { say "${f:t}: laptop copy sha256 differs; stop"; ok=0; break; }
  fr=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); need=$(( sz / 1048576 + 600 ))
  [ "$fr" -gt "$need" ] || { say "board free ${fr} MB < ${need} MB for ${f:t}; stop"; ok=0; break; }
  adb push "$src" $f < /dev/null | tail -1
  b=$(adb shell sha256sum $f < /dev/null | tr -d '\r' | cut -d' ' -f1)
  [[ $b == $sha ]] || { say "${f:t}: board sha256 $b differs after push; stop"; ok=0; break; }
  say "${f:t} restored, board sha256 equal ($sha)"
  echo "$(date '+%F %T') (laptop) restored $f, board sha256 $b equal to the manifest (handover v25)" >> $MAN
done
(( ok )) || exit 1
say "board free $(adb shell df -h /data < /dev/null | tail -1 | awk '{print $4}')"
sleep 600; say "M9-S185 r2"; zsh results/nd/run_m9_s185_retry.sh --execute >> results/nd/m9_s185_r2_sm8750.out 2>&1 < /dev/null; say "M9-S185 r2 rc=$?"
sleep 600; say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null; say "M9-S160 rc=$?"
sleep 600; say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null; say "M9-S161 rc=$?"
say "done"
