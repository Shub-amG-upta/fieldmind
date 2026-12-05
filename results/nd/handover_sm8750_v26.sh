#!/bin/zsh
# SM8750 handover v26 (G, 2026-11-26 06:2x laptop clock). Gagan (05:0x): "build it and push it" (S189). The handoff ranks S189 above the
# fillers, and the package was ready only after S160 had started (06:04), so S160 finishes and S189 takes the next boundary:
#   1. wait for 'M9-S160 rc=' in the v25 log, stop handover v25 in its 600 s sleep before S161;
#   2. stage the rewrite package (bin/llama-server + lib/*.so) at nd_m3/rewrite-1f17b366a; every file's board sha256 must equal
#      ~/nd-m3-build/rewrite-1f17b366a/MANIFEST.sha256, else stop. Deletes nothing (stops if the folder already holds a different file);
#   3. 600 s, then python -m bench.nd_rewrite_screen ... --execute (S's runner, unchanged; it checks the committed run note);
#   4. 600 s, M9-S161.
#   nohup caffeinate -dimsu zsh results/nd/handover_sm8750_v26.sh > results/nd/handover_sm8750_v26.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz COOL_C_SM8750=42.0)
SHA=1f17b366a517663e89552b92fc48cb97699cc0ac; L=rewrite-${SHA[1,9]}; SRC=~/nd-m3-build/$L/pkg/llama.cpp; MANI=~/nd-m3-build/$L/MANIFEST.sha256
DST=/data/local/tmp/llm/nd_m3/$L; V25=results/nd/handover_sm8750_v25
say() { echo "$(date '+%F %T') handover v26: $*"; }
say "start; waiting for 'M9-S160 rc=' in the v25 log"
until grep -q 'M9-S160 rc=' $V25.out; do sleep 30; done
say "v25: $(grep 'M9-S160 rc=' $V25.out | tail -1)"
for p in ${(f)"$(pgrep -f "${V25:t}.sh")"}; do pkill -P $p sleep 2>/dev/null; kill $p 2>/dev/null; done
sleep 5; [[ -z "$(pgrep -f "${V25:t}.sh")" ]] || { say "v25 still running; stop"; exit 1; }
say "v25 stopped before S161"; echo "$(date '+%F %T') handover v25: stopped by handover v26 before M9-S161" >> $V25.out
pids=$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r'); [[ -z $pids ]] || { say "a model process is running on the board ($pids); stop"; exit 1; }
files=(./bin/llama-server ${(f)"$(cd $SRC && ls ./lib/*.so)"})
for f in $files; do
  want=$(grep "  $f\$" $MANI | cut -d' ' -f1); [[ -n $want ]] || { say "$f not in the manifest; stop"; exit 1; }
  [[ "$(shasum -a 256 $SRC/$f | cut -d' ' -f1)" == $want ]] || { say "$f: laptop copy differs from the manifest; stop"; exit 1; }
  b=$(adb shell "sha256sum $DST/${f#./} 2>/dev/null" < /dev/null | tr -d '\r' | cut -d' ' -f1)
  [[ $b == $want ]] && continue
  [[ -n $b ]] && { say "$DST/${f#./} exists with a different sha256; stop (nothing deleted)"; exit 1; }
  adb shell mkdir -p $DST/${${f#./}:h} < /dev/null; adb push $SRC/$f $DST/${f#./} < /dev/null > /dev/null || { say "push $f failed; stop"; exit 1; }
  adb shell chmod 755 $DST/${f#./} < /dev/null
  b=$(adb shell sha256sum $DST/${f#./} < /dev/null | tr -d '\r' | cut -d' ' -f1)
  [[ $b == $want ]] || { say "$f: board sha256 $b differs after push; stop"; exit 1; }
done
say "package staged at $DST: ${#files} files, board sha256 equal to the manifest; free $(adb shell df -h /data < /dev/null | tail -1 | awk '{print $4}')"
sleep 600; say "M9-S189"
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_rewrite_screen --rewrite-sha $SHA --out results/nd/m9_s189_sm8750 --execute >> results/nd/m9_s189_sm8750.out 2>&1 < /dev/null
say "M9-S189 rc=$?: $(tail -1 results/nd/m9_s189_sm8750.out)"
sleep 600; say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null; say "M9-S161 rc=$?"
say "done"
