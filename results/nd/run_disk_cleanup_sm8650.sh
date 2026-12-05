#!/bin/zsh
# SM8650 data-partition cleanup (S, 26 Nov, M9-G3 note 2). Standing rule: back up to the pendrive, sha256 every file, only then delete on the board.
# Touches ONLY /data/local/tmp/llama (an unreferenced scratch folder: no script in bench/ or results/nd names it). The regenerable "cache" subfolder is not backed up.
set -u
SER=ab8f6592; SRC=/data/local/tmp/llama; PEN="/Volumes/NO NAME"; DST="$PEN/board_archive_20261126/llama"
[ -d "$PEN" ] || { echo "STOP: pendrive not mounted"; exit 1; }
adb -s $SER get-state >/dev/null 2>&1 || { echo "STOP: board not on adb"; exit 1; }
mkdir -p "$DST" || exit 1
n=0; bad=0
for f in $(adb -s $SER shell "cd $SRC && find . -type f ! -path './cache/*'" </dev/null | tr -d '\r'); do
  f=${f#./}; mkdir -p "$DST/$(dirname $f)"
  [ -f "$DST/$f" ] || adb -s $SER pull "$SRC/$f" "$DST/$f" >/dev/null 2>&1
  b=$(adb -s $SER shell "sha256sum '$SRC/$f'" </dev/null | tr -d '\r' | cut -d' ' -f1); l=$(shasum -a 256 "$DST/$f" | cut -d' ' -f1)
  n=$((n+1)); [ "$b" = "$l" ] || { echo "DIFF $f"; bad=$((bad+1)); }
done
echo "checked $n files, $bad differ"
if [ $n -gt 0 ] && [ $bad -eq 0 ]; then adb -s $SER shell "rm -r $SRC" </dev/null && echo "removed $SRC"; else echo "NOT deleting"; fi
adb -s $SER shell df -h /data </dev/null | tail -1
