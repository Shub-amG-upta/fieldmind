#!/bin/zsh
# Amendment M9-S203v2: M9-S203 with a playing agent and long replies (bench/nd_s203v2.py): one solved train example game per task type,
# "Think: ... / Act: ..." replies up to 96 tokens, tokens + top-2 log-probs logged. Step 0: dev check on 3 TRAIN games (one default run,
# not counted): accepted if median distinct commands per game >= 5 and >= 80 % of replies parse to an admissible command; else
# "not run: prompt fails the dev check" (also if < 90 % of calls return top-2 log-probs) (no prompt revision here: a revision is a new amendment). Then 8 runs D C C D D C C D.
# Otherwise as M9-S203:
# (D = pinned package, default 4 threads; C = pin-hmxcap with ND_HMX_NHVX=1), one server start per run, >= 10 min and cpu_max_c <= 35.1 C
# before every run (as M9-S193). Harness bench/nd_s203.py under ~/alfworld-venv312 (Python 3.12; TextWorld fails on 3.13). Deletes nothing.
# M9-S203b (8 Elite): the same with chip sm8750 (6 threads, cool 42.0 C, pin-hmxcap v79).
# M9-S203v2g / S203v2h (8B, S203V2_8B=1; with S203V2_SET=balanced: M9-S203v2i / S203v2j): the same with Llama 3.1 8B Q4_0, pushed
# from EIGHTB_SRC (sha-checked, as M9-S198) if it is not on the board; output m9_s203v2_8b[_bal]_<chip>.
#   [S203V2_1B=1 | S203V2_8B=1] [S203V2_SET=balanced] [WAIT_FOR=<pattern>] nohup caffeinate -dimsu zsh results/nd/run_m9_s203v2.sh [sm8650|sm8750] > results/nd/m9_s203v2_<chip>.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592 COOL_C=35.1; SOC=SM8650; DEF=4; RID=M9-S203v2; HEAD='^## Amendment M9-S203v2' ;;
  sm8750) export ANDROID_SERIAL=1d9c8f40 COOL_C=42.0; SOC=SM8750; DEF=6; RID=M9-S203v2b; HEAD='^## Amendment M9-S203v2' ;;
  *) echo "usage: run_m9_s203v2.sh [sm8650|sm8750]"; exit 2 ;;
esac
export ND_DATE_STRING="26 Jul 2024" ALFWORLD_DATA=${ALFWORLD_DATA:-$HOME/alfworld-data}
WAIT_FOR=${WAIT_FOR:-"none-xyz-s203v2"}; DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-12-01 20:00:00' +%s)
OUT=results/nd/m9_s203v2_$CHIP; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); AW=(env -u PYTHONPATH $HOME/alfworld-venv312/bin/python)
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; CAP=/data/local/tmp/llm/nd_m3/pin-hmxcap
if [[ ${S203V2_1B:-0} == 1 ]]; then   # M9-S203v2c (SM8650) / S203v2d (SM8750): the same with Llama 3.2 1B Q4_0 (e98128a5...)
  MODEL=Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf; [[ $CHIP == sm8650 ]] && RID=M9-S203v2c || RID=M9-S203v2d
  OUT=results/nd/m9_s203v2_1b_$CHIP; mkdir -p $OUT; LOG=$OUT/run.log
fi
BASE=results/nd/m9_s203v2_$CHIP; TAG=""
if [[ ${S203V2_8B:-0} == 1 ]]; then   # M9-S203v2g (SM8650) / S203v2h (SM8750): the same with Llama 3.1 8B Q4_0 (CANDIDATES sha)
  [[ ${S203V2_1B:-0} == 1 ]] && { echo "S203V2_1B and S203V2_8B together: not registered"; exit 2; }
  MODEL=Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf; [[ $CHIP == sm8650 ]] && RID=M9-S203v2g || RID=M9-S203v2h; HEAD='^## Amendment M9-S203v2g'
  TAG=8b_; BASE=results/nd/m9_s203v2_8b_$CHIP; OUT=$BASE; mkdir -p $OUT; LOG=$OUT/run.log
  EIGHTB_SRC=${EIGHTB_SRC:-$HOME/fieldmind-build/gguf/$MODEL}
  DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-12-03 20:00:00' +%s)   # registered for g-j (runs ~1.5-2 h each*)
fi
SPLIT=valid_unseen; NG=20
if [[ ${S203V2_SET:-} == balanced ]]; then   # M9-S203v2e (SM8650) / S203v2f (SM8750): 24 games, 4 per task type (balanced_games)
  [[ ${S203V2_1B:-0} == 1 ]] && { echo "S203V2_1B with balanced: not registered"; exit 2; }
  if [[ -n $TAG ]]; then [[ $CHIP == sm8650 ]] && RID=M9-S203v2i || RID=M9-S203v2j
  else [[ $CHIP == sm8650 ]] && RID=M9-S203v2e || RID=M9-S203v2f; fi; SPLIT=balanced; NG=24
  OUT=results/nd/m9_s203v2_${TAG}bal_$CHIP; mkdir -p $OUT/dev; LOG=$OUT/run.log
  acc=$BASE/dev/accepted.txt   # same prompt and model: that model's main dev verdict on this chip decides
  [ -s $acc ] && cp $acc $OUT/dev/accepted.txt
fi
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
say "$RID driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q "$HEAD" reports/nd/m9_cause_prereg.md || { say "$RID not in the pre-registration; stop"; exit 1; }
n=$("${AW[@]}" -c "
import os,hashlib; from bench.nd_s203 import games
d='$ALFWORLD_DATA'; g=[os.path.relpath(x,d) for x in games(d)]
print(len(g), hashlib.sha256(chr(10).join(g).encode()).hexdigest())" 2>/dev/null)
[[ $n == "20 552e819276eb373c9f23286d73c0ce7c45147650b8d7cb7270d287cff3de7c2c" ]] || { say "not run: harness not ready or game list differs ($n)"; exit 0; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$SOC not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc; stop"; exit 1; }
[ "$(adb shell sha256sum $CAP/lib/libggml-hexagon.so < /dev/null | cut -c1-16)" = fec6e353f829c62f ] || { say "pin-hmxcap differs or missing; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done
if [[ $TAG == 8b_ ]]; then   # 8B on the board, as M9-S198's driver: push from the laptop copy only if sha = CANDIDATES; never deletes
  G=/data/local/tmp/llm; WANT=$("${PY[@]}" -c "from bench.board import CANDIDATES as C; print(C['$MODEL'])")
  if [[ "$(adb shell "sha256sum $G/$MODEL 2>/dev/null" < /dev/null | tr -d '\r' | cut -d' ' -f1)" != $WANT ]]; then
    [[ -s $EIGHTB_SRC && "$(shasum -a 256 $EIGHTB_SRC | cut -d' ' -f1)" == $WANT ]] || { say "not run yet: 8B not on the board and no laptop copy with sha $WANT (EIGHTB_SRC)"; exit 1; }
    need=$(( $(stat -f %z $EIGHTB_SRC) / 1048576 + 600 )); fr=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
    [ "$fr" -gt "$need" ] || { say "board free ${fr} MB < ${need} MB for the 8B; stop (nothing deleted)"; exit 1; }
    adb push $EIGHTB_SRC $G/ < /dev/null | tail -1 >> $LOG
    [[ "$(adb shell sha256sum $G/$MODEL < /dev/null | tr -d '\r' | cut -d' ' -f1)" == $WANT ]] || { say "8B: board sha256 mismatch after push; stop"; exit 1; }
    say "8B pushed and checked on the board"
  fi
fi
start_lane() {   # kind label -> server up and lane checked, or exit
  local kind=$1 label=$2 cap hw
  if [[ $kind == C ]]; then ND_LANE_ENV="ND_HMX_NHVX=1" "${PY[@]}" -m bench.board start npu $MODEL $CAP > $OUT/$label.start.txt 2>&1 < /dev/null
  else "${PY[@]}" -m bench.board start npu $MODEL > $OUT/$label.start.txt 2>&1 < /dev/null; fi || { say "run $label: start failed; stop"; exit 1; }
  "${PY[@]}" -m bench.board log npu > $OUT/$label.lane.log 2>&1 < /dev/null
  cap=$(grep -c "nd hmxcap: HMX matmuls use 1 HVX threads" $OUT/$label.lane.log); hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$label.lane.log | head -1)
  say "run $label start: $hw; cap line $cap; cpu_max_c=$c"
  [[ $hw == "hwinfo: threads $DEF" ]] && { [[ $kind == C && $cap -ge 1 ]] || [[ $kind == D && $cap == 0 ]]; } || { say "run $label: lane check failed; stop"; "${PY[@]}" -m bench.board stop > /dev/null; exit 1; }; }
cool() { while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; }
last=$(( $(date +%s) - 600 ))
mkdir -p $OUT/dev
if [ ! -s $OUT/dev/accepted.txt ]; then
  [[ $SPLIT == balanced ]] && { say "not run: M9-S203v2's dev check on this chip did not accept the prompt (or has not run)"; exit 0; }
  [ -s $OUT/dev/DEV.jsonl ] || { cool; start_lane D DEV
    "${AW[@]}" -m bench.nd_s203v2 run DEV $OUT/dev --split dev --data $ALFWORLD_DATA > $OUT/DEV.client.txt 2>&1 < /dev/null
    "${PY[@]}" -m bench.board stop > /dev/null 2>&1; last=$(date +%s); }
  dv=$("${AW[@]}" -c "
import json,sys
rs=[json.loads(l) for l in open('$OUT/dev/DEV.jsonl') if l.strip()]
acts=sorted(len({s['action'] for s in r['steps']}) for r in rs); st=[s for r in rs for s in r['steps']]
med=acts[len(acts)//2] if acts else 0; adm=sum(s['admissible'] for s in st)/max(len(st),1)
lp=sum(bool(s.get('tokens')) and len(s['tokens'][0].get('top') or [])==2 for s in st)/max(len(st),1)
okr=sum(s.get('status')=='ok' for s in st)/max(len(st),1)
print(len(rs), med, round(adm,3), round(lp,3), sum(r['won'] for r in rs), ('void' if okr<0.9 else 'accepted' if len(rs)==3 and med>=5 and adm>=0.8 and lp>=0.9 else 'rejected'), 'answered', round(okr,3))" 2>/dev/null)
  say "dev check (games, median distinct commands, admissible share, share with top-2 log-probs, wins, verdict): $dv"
  # run note (29 Nov, after S203v2g / h): a dev check with < 90 % of calls answered says nothing about the prompt; it is void, not "rejected"
  [[ $dv == *void* ]] && { say "not run: dev check void (fewer than 90 % of calls answered: server or USB failure)"; mv $OUT/dev/DEV.jsonl $OUT/dev/DEV.void_$(date +%H%M).jsonl; exit 0; }
  [[ $dv == *accepted* ]] || { say "not run: prompt fails the dev check"; exit 0; }
  echo "$dv" > $OUT/dev/accepted.txt
fi
i=0
for kind in D C C D D C C D; do
  i=$((i + 1))
  [[ $kind == D ]] && label=D$(echo "D C C D D C C D" | tr ' ' '\n' | head -$i | grep -c D) || label=C$(echo "D C C D D C C D" | tr ' ' '\n' | head -$i | grep -c C)
  [ -s $OUT/$label.jsonl ] && [ $(wc -l < $OUT/$label.jsonl) -ge $NG ] && { say "run $label: done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $label not run"; break; }
  cool; start_lane $kind $label
  "${AW[@]}" -m bench.nd_s203v2 run $label $OUT --split $SPLIT --data $ALFWORLD_DATA > $OUT/$label.client.txt 2>&1 < /dev/null; rc=$?
  "${PY[@]}" -m bench.board stop > /dev/null 2>&1; last=$(date +%s)
  say "run $label end rc=$rc: games $(wc -l < $OUT/$label.jsonl 2>/dev/null | tr -d ' '); cpu_max_c=$(temp)"
done
"${AW[@]}" -m bench.nd_s203v2 score $OUT --n-games $NG > $OUT/reading.json 2>&1
say "$RID done: $(grep '"reading"' $OUT/reading.json)"
