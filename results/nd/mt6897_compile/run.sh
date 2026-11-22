#!/bin/bash
# Wait for Gemma licence access, then download, unzip, compile for MT6897. Logs to ~/nd-mtk/run.log.
W=$HOME/nd-mtk; LOG=$W/run.log; F=Gemma3-1B-IT_seq128_q8_ekv1280.task; R=litert-community/Gemma3-1B-IT
say() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
say "watcher start; waiting for licence access to $R"
until $HOME/field-mind/.venv/bin/python -I -c "
from huggingface_hub import hf_hub_url, get_hf_file_metadata as g; g(hf_hub_url('$R','$F'))" >/dev/null 2>&1; do sleep 30; done
say "access granted"
# Block sleep only from here on (download + compile), not while waiting, so lid-close lock and idle lock keep working.
[ "${INHIBITED:-}" = 1 ] || exec env INHIBITED=1 systemd-inhibit --what=sleep:idle --why="MT6897 compile" "$0"
say "downloading $F (sleep blocked until done)"
$HOME/field-mind/.venv/bin/hf download $R $F --local-dir $W/model >> "$LOG" 2>&1 || { say "download failed"; exit 1; }
say "downloaded: $(ls -l $W/model/$F | awk '{print $5}') bytes, sha256 $(sha256sum $W/model/$F | cut -c1-64)"
say "zip members:"; unzip -l $W/model/$F | tee -a "$LOG"
mkdir -p $W/model/x && unzip -o -q $W/model/$F -d $W/model/x
T=$(find $W/model/x -name '*.tflite' | head -1)
say "tflite files: $(find $W/model/x -name '*.tflite' | tr '\n' ' ')"
[ -n "$T" ] || { say "no .tflite in the .task; stop"; exit 1; }
say "compiling $T for MT6897"
cd $W/scripts && /usr/bin/time -v $W/venv/bin/python -I $W/scripts/compile.py "$T" $W/out/out_mt6897 >> "$LOG" 2>&1
say "compile exit $?"
say "outputs:"; find $W/out -type f -exec ls -l {} \; | tee -a "$LOG"
find $W/out -type f -exec sha256sum {} \; | tee -a "$LOG"
say "done"
