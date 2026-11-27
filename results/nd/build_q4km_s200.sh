#!/bin/zsh
# M9-S200 file (b): Llama-3.2-3B-Instruct-Q4_K_M-from-q4.gguf from the registered 3B Q4_0 (5aa3ece5..., the board copy; the laptop's
# copy is dace5753... and is not used). Waits for M9-S193 to end (no 2 GB pull beside its model calls), pulls and sha-checks the file,
# waits until Docker is not running (no quantize beside the S195 builds), then runs the pinned host llama-quantize at low priority.
#   nohup zsh results/nd/build_q4km_s200.sh > results/nd/build_q4km_s200.log 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592
D=$HOME/fieldmind-build/gguf/s200; mkdir -p $D
SRC=$D/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; OUT=$D/Llama-3.2-3B-Instruct-Q4_K_M-from-q4.gguf
Q=$HOME/fieldmind-build/llama.cpp/build-host/bin/llama-quantize; WANT=5aa3ece50ab33d09a7181888a75f8755f924c662dc99626e7f45440adfeadcdb
say() { echo "$(date '+%F %T') $*"; }
say "waiting for M9-S193 to end"
until grep -q "M9-S193 done\|; stop" results/nd/m9_s193_agent_sm8650/m9.log 2>/dev/null || ! pgrep -f "zsh results/nd/run_m9_s19[3]" > /dev/null; do sleep 60; done
if [[ "$(shasum -a 256 $SRC 2>/dev/null | cut -d' ' -f1)" != $WANT ]]; then
  adb pull /data/local/tmp/llm/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf $SRC < /dev/null | tail -1
  [[ "$(shasum -a 256 $SRC | cut -d' ' -f1)" == $WANT ]] || { say "pulled 3B sha differs from $WANT; stop"; exit 1; }
fi
say "3B Q4_0 on the laptop, sha256 equal to the registered file"
say "waiting until Docker is not running"
while true; do   # past the build stage (a staging or chain-end line) and Docker not answering
  grep -qE "staged|no package|chain done" results/nd/chain_s195_sm8650.log 2>/dev/null && ! docker info > /dev/null 2>&1 && break
  sleep 120
done
[[ "$(cd $HOME/fieldmind-build/llama.cpp && git rev-parse --short=9 HEAD)" == 99b95488c ]] || { say "host llama.cpp is not 99b95488c; stop"; exit 1; }
say "quantize start"
nice -n 19 $Q --allow-requantize $SRC $OUT Q4_K_M > $D/quantize.log 2>&1 || { say "quantize failed (see $D/quantize.log)"; exit 1; }
say "done: $(shasum -a 256 $OUT | cut -d' ' -f1) $(stat -f %z $OUT) bytes"
