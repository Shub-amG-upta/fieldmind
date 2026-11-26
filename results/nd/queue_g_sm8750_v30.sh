#!/bin/zsh
# SM8750 queue v30 (G, 2026-11-27 04:3x laptop clock), S's order (TASKS 03:02): S191 (done) -> M9-S187s -> M9-S192e -> ST-1r.
#   1. M9-S187s, S's command unchanged (M9-S187s run note 1);
#   2. wait for the pin-qunlock build (MANIFEST in ~/nd-m3-build/pin-qunlock) AND the committed line 'M9-S192 build commit: <sha>';
#   3. stage pin-qunlock (bin/llama-server + lib/*.so) at nd_m3/pin-qunlock; needs board free > 500 MB; every board sha256 must equal the
#      manifest, else stop. Deletes nothing (stops if the folder already holds a different file); --version must show commit d1089f97d;
#   4. 600 s, then M9-S192e, S's command unchanged. ST-1r is not in this queue (its driver is to be checked first).
#   nohup caffeinate -dimsu zsh results/nd/queue_g_sm8750_v30.sh > results/nd/queue_g_sm8750_v30.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
SHA=d1089f97d0e2400b205f115af880093404f6cc1e; L=pin-qunlock; SRC=~/nd-m3-build/$L/pkg/llama.cpp; MANI=~/nd-m3-build/$L/MANIFEST.sha256
DST=/data/local/tmp/llm/nd_m3/$L
say() { echo "$(date '+%F %T') queue v30: $*"; }
say "start"
pids=$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r'); [[ -z $pids ]] || { say "a model process is running on the board ($pids); stop"; exit 1; }
say "M9-S187s"
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_queue_followups matched-context --run-id M9-S187s --serial 1d9c8f40 --out results/nd/m9_s187s_sm8750 --gen3-result results/nd/m9s186_sm8650/summary.json --execute >> results/nd/m9_s187s_sm8750.out 2>&1 < /dev/null
say "M9-S187s rc=$?: $(tail -1 results/nd/m9_s187s_sm8750.out | cut -c1-200)"
sleep 600
say "waiting for the pin-qunlock build and its committed run note"
until [[ -s $MANI ]] && git show origin/nd-paper:reports/nd/m9_cause_prereg.md 2>/dev/null | grep -q "^M9-S192 build commit: $SHA"; do sleep 60; git fetch -q 2>/dev/null; done
pids=$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r'); [[ -z $pids ]] || { say "a model process is running on the board ($pids); stop"; exit 1; }
fr=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); (( fr > 500 )) || { say "board free ${fr} MB <= 500 MB; stop"; exit 1; }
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
[[ $ver == "commit d1089f97d"* ]] || { say "version is not d1089f97d; stop"; exit 1; }
sleep 600; say "M9-S192e"
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_rewrite_screen --rewrite-sha $SHA --run-id M9-S192e --serial 1d9c8f40 --threads 6 --out results/nd/m9_s192e_sm8750 --execute >> results/nd/m9_s192e_sm8750.out 2>&1 < /dev/null
say "M9-S192e rc=$?: $(tail -1 results/nd/m9_s192e_sm8750.out | cut -c1-200)"
say "done"
