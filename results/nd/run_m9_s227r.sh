#!/bin/zsh
# Amendment M9-S227r = M9-S227 rerun, fresh folder, thermal pause at block boundaries (reports/nd/m9_cause_prereg.md), SM8650, S: ndguard's canary policy in front of Google LiteRT on the Qualcomm NPU,
# two processes at once; remedy on a differing canary pair = stop the second NPU process. M9-S119's stack and files unchanged
# (LiteRT-LM Android 0.17.1 runner, QNN 2.50 libraries, Gemma 3 1B NPU model 85d2ea51...), M9-S117 VERY HARD prompts.
# Arms in order: R_a D_a G1_a G3_a F G3_b G1_b D_b R_b. Cool start before every arm (>= 10 min idle and cpu_max_c <= 35.1 C).
# Waits until M9-S228 (chain_s228 / run_m9_s228) has finished. Deletes nothing on the board except its own output files.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s227r.sh > results/nd/m9_s227r_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592; SOC=SM8650; COOL_C=35.1
export ND_S227_PAUSE_HI=88 ND_S227_PAUSE_LO=75   # M9-S227r: a process waits at a block boundary while cpu_max_c >= 88 until <= 75
LD=$HOME/nd-litert-npu
typeset -A SHA LSRC
SHA=(runner.jar cf23e870202200a352ade3a2c53258e93a800ad300df0ca530980f328b2bd678
     jni/liblitertlm_jni.so 44f900f3ea6c5224f3395c1548dfa7e825f4412ba3833f994c5c306831a57086
     dispatch/libLiteRtDispatch_Qualcomm.so 22e2d581555617c4a4dabc46ed74833829816e9cd13a0eea27dd4d2178049751
     qnn250/libQnnHtp.so 30e2981965e687d71626c91397867da81247c639e598f49fa5d139cbb21255d0
     qnn250/libQnnHtpPrepare.so 9290ee987dbc8f6924574dd23fff1f109f2f153889035af7b34e41acfdd7e0b8
     qnn250/libQnnSystem.so ca9e5429c77380e1c3f5a401f00288915ec2f6cc478979bafd57c665391d432f
     model.litertlm 85d2ea5199802f913818d53897b3a304bcf983abb993393e6b1749fbdb005552
     qnn250/libQnnHtpV75Skel.so 3e9774b74769915b4f54364f8fc25887b3439561a970dca57c9f4dc9612b38af
     qnn250/libQnnHtpV75Stub.so eca06fdf5bba9d9a291eae6d53ca46c7432e57be6c8e0565a628f2acc353b0a1)
OUT=results/nd/m9_s227r_sm8650; mkdir -p $OUT; LOG=$OUT/run.log
BD=/data/local/tmp/llm/nd_litert_npu
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') DRIVER $*" | tee -a $LOG; }
bsha() { adb shell sha256sum $1 < /dev/null 2>/dev/null | awk '{print $1}'; }
lsha() { shasum -a 256 $1 | cut -d' ' -f1; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
say "M9-S227r driver start ($SOC)"
grep -q '^## Amendment M9-S227r ' reports/nd/m9_cause_prereg.md || { say "M9-S227r not in the pre-registration; stop"; exit 1; }
[[ $(lsha reports/data/nd_s117_hard.json) == a543fed8a0476587828312ece272db4caf519a3ca80fa1188680129dd3ee4c8c ]] || { say "prompts differ; stop"; exit 1; }
[[ -z "$(git status --porcelain tools/ndguard bench/nd_s227.py bench/nd_s227_run.py results/nd/run_m9_s227r.sh)" ]] || { say "ndguard / S227 code has uncommitted changes; stop"; exit 1; }
echo "$(git log -1 --format=%H -- tools/ndguard bench/nd_s227_run.py) clean" > $OUT/ndguard_commit.txt; say "code commit $(cat $OUT/ndguard_commit.txt)"
say "waiting for M9-S228 to finish (chain_s228 / run_m9_s228)"
while pgrep -f "chain_s228.sh|run_m9_s228.sh" > /dev/null; do sleep 120; done
say "M9-S228 finished"
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc, not $SOC; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-perplexity genie-t2t-run app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 30; done
for k in ${(k)SHA}; do [[ $(bsha $BD/$k) == $SHA[$k] ]] || { say "board $BD/$k sha256 differs from M9-S119's; stop (nothing pushed)"; exit 1; }; done
say "board files equal M9-S119's sha256s"
if [ ! -s $OUT/stage/done ]; then
  rm -rf $OUT/stage; mkdir -p $OUT/stage/blocks $OUT/stage/prompts
  .venv/bin/python - $OUT/stage $BD/s227 <<'EOF'
import json, sys
st, bd = sys.argv[1], sys.argv[2]
req = json.load(open("reports/data/nd_s117_hard.json"))["requests"]
ids = [str(r["id"]) for r in req]
for r in req:
    open(f"{st}/prompts/p{r['id']}.txt", "w").write(r["prompt"])
line = lambda i, rep: f"{i}\t{rep}\t{bd}/prompts/p{i}.txt"
rot = ids[10:] + ids[:10]                          # process 2: list rotated by 10, as M9-S119
for b in range(10):                                # 10 blocks of 20 per process (rep = block)
    open(f"{st}/blocks/c1_{b:02d}", "w").write("".join(line(i, b) + "\n" for i in ids))
    open(f"{st}/blocks/c2_{b:02d}", "w").write("".join(line(i, b) + "\n" for i in rot))
open(f"{st}/canary_1.tsv", "w").write("".join(line("8", k) + "\n" for k in range(2)))
open(f"{st}/canary_3.tsv", "w").write("".join(line(i, k) + "\n" for i in ("8", "11", "19") for k in range(2)))
open(f"{st}/done", "w").write("ok\n")
EOF
  adb shell mkdir -p $BD/s227/prompts $BD/s227/blocks $BD/out < /dev/null
  adb push $OUT/stage/prompts/. $BD/s227/prompts/ < /dev/null > /dev/null
  adb push $OUT/stage/blocks/. $BD/s227/blocks/ < /dev/null > /dev/null
  adb push $OUT/stage/canary_1.tsv $OUT/stage/canary_3.tsv $BD/s227/ < /dev/null > /dev/null
  [[ $(adb shell ls $BD/s227/blocks < /dev/null | wc -l | tr -d ' ') == 20 ]] || { say "staging did not give 20 block files on the board; stop"; exit 1; }
  say "staged 20 block files and 2 canary files"
fi
last=$(( $(date +%s) - 600 ))
for ARM in R_a D_a G1_a G3_a F G3_b G1_b D_b R_b; do
  [ -s $OUT/$ARM.summary.json ] && { say "$ARM done before, skipped"; continue; }
  rm -f $OUT/${ARM}_1.jsonl $OUT/${ARM}_2.jsonl $OUT/$ARM.events.jsonl $OUT/$ARM.npu.tsv $OUT/${ARM}_canary.jsonl
  cool $last
  "${PY[@]}" -m bench.nd_s227_run $OUT $ARM
  last=$(date +%s)
done
"${PY[@]}" -m bench.nd_s227 read $OUT > $OUT/reading.out 2>&1
say "M9-S227r done: $(.venv/bin/python -c "import json; d=json.load(open('$OUT/reading.json')); print({k: d.get(k) for k in ('reading','R1_G1','R1_G3','R2','R3','R4','R5')})")"
