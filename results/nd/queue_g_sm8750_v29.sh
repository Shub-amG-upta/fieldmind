#!/bin/zsh
# SM8750 queue v29 (G, 2026-11-26 20:5x laptop clock): M9-S191 after queue v28 (S187r, S185 r3) ends. M9-S191 run note 1.
#   1. wait for 'queue v28: done' in its log (v28 is not stopped: S191 goes after both of its runs, S's order);
#   2. stage pin-qorder (bin/llama-server + lib/*.so) at nd_m3/pin-qorder; every board sha256 must equal ~/nd-m3-build/pin-qorder/MANIFEST.sha256,
#      else stop. Deletes nothing (stops if the folder already holds a different file);
#   3. 600 s, then S's command unchanged.
#   nohup caffeinate -dimsu zsh results/nd/queue_g_sm8750_v29.sh > results/nd/queue_g_sm8750_v29.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
SHA=aa9d4b46d5b4d68d1788417850f56937ed556000; L=pin-qorder; SRC=~/nd-m3-build/$L/pkg/llama.cpp; MANI=~/nd-m3-build/$L/MANIFEST.sha256
DST=/data/local/tmp/llm/nd_m3/$L; V28=results/nd/queue_g_sm8750_v28
say() { echo "$(date '+%F %T') queue v29: $*"; }
say "start; waiting for 'queue v28: done'"
until grep -q 'queue v28: done' $V28.out; do sleep 60; done
sleep 30; pids=$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r'); [[ -z $pids ]] || { say "a model process is running on the board ($pids); stop"; exit 1; }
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
ver=$(adb shell "LD_LIBRARY_PATH=$DST/lib ADSP_LIBRARY_PATH=$DST/lib $DST/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
say "package staged at $DST: ${#files} files, board sha256 equal to the manifest; --version: $ver; free $(adb shell df -h /data < /dev/null | tail -1 | awk '{print $4}')"
[[ $ver == "commit aa9d4b46d"* ]] || { say "version is not aa9d4b46d; stop"; exit 1; }
sleep 600; say "M9-S191"
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_rewrite_screen --rewrite-sha $SHA --run-id M9-S191 --serial 1d9c8f40 --threads 6 --out results/nd/m9_s191_sm8750 --execute >> results/nd/m9_s191_sm8750.out 2>&1 < /dev/null
say "M9-S191 rc=$?: $(tail -1 results/nd/m9_s191_sm8750.out | cut -c1-200)"
say "done"
