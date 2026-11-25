#!/bin/zsh
# Amendment M9-G1 (reports/nd/m9_cause_prereg.md; design and run G): does a second Genie process on the NPU raise Genie's variation when
# heat is held down? SM8750, M9-S121 arm C's engine and prompts (Genie 1B, cap-200 config, six 1,400-token prompts x 50 = 300 calls per
# process per arm), every call starts at cpu_max_c <= 80 C. Arms H1_a | H2_a | H2_b | H1_b (H1 one process, H2 two at once: the second
# gets the prompts rotated by 3, its own prompt file, starts 2 s later). Cool start before each arm: >= 10 min and <= 42.0 C.
# Deletes nothing; an arm whose files all have rows is skipped on restart (resume). Read: python -m bench.nd_g1 read results/nd/m9_g1_sm8750
#   nohup caffeinate -dimsu zsh results/nd/run_m9_g1.sh > results/nd/m9_g1_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40}; COOL_C=${COOL_C_SM8750:-42.0}; HOLD_C=80
OUT=results/nd/m9_g1_sm8750; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python)
GB=/data/local/tmp/genie_bundle; CFG=genie_config_nd_cap200_sm8750.json; G1400=reports/data/nd_stress_genie_1400.json; ROT=$OUT/prompts_rot3.json
GEN=(--serial $ANDROID_SERIAL --ld-path /data/local/tmp/qairt/lib/aarch64-android --adsp-path /data/local/tmp/qairt/lib/hexagon-v79/unsigned --config $CFG
     --hold-c $HOLD_C --temp-each-call --wall --reps 50)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
busy() { [[ -n "$(adb shell pidof llama-server genie-t2t-run bev-decide < /dev/null 2>/dev/null | tr -d '\r')" ]]; }
full() { local f; for f in "$@"; do [ -s $f ] && [ $(wc -l < $f) -ge 300 ] || return 1; done; }

say "M9-G1 driver start (SM8750)"
grep -q '^## Amendment M9-G1' reports/nd/m9_cause_prereg.md || { say "M9-G1 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $G1400 | cut -c1-16)" = 53128df5dbe61353 ] || { say "1,400 set differs; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
got=$(adb shell sha256sum $GB/$CFG < /dev/null | cut -c1-16); [ "$got" = 319fca35cefd07c1 ] || { say "$CFG sha $got != 319fca35cefd07c1; stop"; exit 1; }
for pair in 1:30af6945552a8121 2:9d81ad6765643e58 3:04c4e755c08e3c26; do
  n=${pair%%:*}; want=${pair##*:}
  got=$(adb shell sha256sum $GB/llama_v3_2_1b_instruct_w4a16_DEFAULT_W4A16_part_${n}_of_3.bin < /dev/null | cut -c1-16)
  [ "$got" = "$want" ] || { say "context binary $n sha $got != $want; stop"; exit 1; }
done
"${PY[@]}" -c "
import json; d=json.load(open('$G1400')); r=d['requests']; d['requests']=r[3:]+r[:3]; json.dump(d, open('$ROT','w'))"
say "prompt files: $(shasum -a 256 $G1400 | cut -c1-16) (p1), $(shasum -a 256 $ROT | cut -c1-16) (p2, rotated by 3)"
while busy; do say "a model process is running on the board; waiting"; sleep 60; done

last=$(( $(date +%s) - 600 ))
for arm in H1_a H2_a H2_b H1_b; do
  if [[ $arm == H1_* ]]; then fs=($OUT/$arm.jsonl); else fs=($OUT/${arm}_p1.jsonl $OUT/${arm}_p2.jsonl); fi
  full $fs && { say "arm $arm: done before, skipped"; continue; }
  for f in $fs; do [ -e $f ] && { mv $f ${f:r}.partial.$(date +%H%M).jsonl; say "arm $arm: incomplete ${f:t} renamed .partial"; }; done
  cool $last
  while busy; do say "a model process is running on the board; waiting"; sleep 60; done
  "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json 2>&1
  say "arm $arm start cpu_max_c=$(temp)"; t0=$(date +%s)
  if [[ $arm == H1_* ]]; then
    "${PY[@]}" -m bench.nd_genie run $G1400 --session $arm ${GEN[@]} --prompt-file _nd_genie_prompt_g1.txt --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
  else
    "${PY[@]}" -m bench.nd_genie run $G1400 --session ${arm}_p1 ${GEN[@]} --prompt-file _nd_genie_prompt_g1p1.txt --out $OUT/${arm}_p1.jsonl > $OUT/${arm}_p1.client.txt 2>&1 < /dev/null &
    p1=$!; sleep 2
    "${PY[@]}" -m bench.nd_genie run $ROT --session ${arm}_p2 ${GEN[@]} --prompt-file _nd_genie_prompt_g1p2.txt --out $OUT/${arm}_p2.jsonl > $OUT/${arm}_p2.client.txt 2>&1 < /dev/null &
    p2=$!
    wait $p1; r1=$?; wait $p2; r2=$?; rc="$r1/$r2"
  fi
  last=$(date +%s)
  "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json 2>&1
  say "arm $arm end rc=$rc after $(( (last - t0) / 60 )) min: $(for f in $fs; do "${PY[@]}" -c "
import json; from bench.nd_stress import analyse_session
rows=[json.loads(l) for l in open('$f')]; d=analyse_session(rows); d.pop('varying_ids', None)
st=[r['start_cpu_c'] for r in rows if r.get('start_cpu_c') is not None]
print('${f:t:r}', {k: d[k] for k in ('calls','varying','odd','failed','median_s')}, 'start cpu max', max(st) if st else None)"; done | tr '\n' ' ')"
done
"${PY[@]}" -m bench.nd_g1 read $OUT > $OUT/reading.json 2>&1
say "M9-G1 done: $(.venv/bin/python -c "import json; r=json.load(open('$OUT/reading.json')); print(r.get('validity'), r.get('one_process'), r.get('two_processes'), r.get('p_two_sided'), r.get('reading'))" 2>&1)"
