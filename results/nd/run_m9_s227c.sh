#!/bin/zsh
# Amendment M9-S227c (reports/nd/m9_cause_prereg.md; SM8750): M9-S227b again with the reference rule fixed, plus M9-S232's W arms
# (P8's trigger alone: a watcher for a second process on /dev/fastrpc-cdsp, remedy = one call at a time). M9-S227b's checks and gate.
# A watcher probe runs once before any arm (V6). Arms in order: R_a D_a G1_a W_a F W_b G1_b D_b R_b; cool start before every arm.
# An arm with an adb USB read failure is set aside (moved, not deleted) and run again from zero, 3 tries. Finished arms are skipped.
# Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s227b.sh > results/nd/m9_s227b_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40; COOL_C=42.0
OUT=results/nd/m9_s227c_sm8750; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python)
GB=/data/local/tmp/genie_bundle; CFG=genie_config_nd_cap200_sm8750.json; G1400=reports/data/nd_genie_distinct_1400_r.json
say() { echo "$(date '+%F %T') DRIVER $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
busy() { [[ -n "$(adb shell pidof llama-server genie-t2t-run geniex-bench app_process bev-decide < /dev/null 2>/dev/null | tr -d '\r')" ]]; }
CODE=(tools/ndguard bench/nd_s227.py bench/nd_s227b.py bench/nd_s227b_run.py bench/nd_s227c.py bench/nd_s227c_run.py bench/nd_genie_pair.py bench/nd_genie.py)
say "M9-S227c driver start (SM8750)"
grep -q '^## Amendment M9-S227c ' reports/nd/m9_cause_prereg.md || { say "M9-S227c not in the pre-registration; stop"; exit 1; }
[[ -z "$(git status --porcelain $CODE)" ]] || { say "ndguard / S227c code has uncommitted changes; stop"; exit 1; }
echo "$(git log -1 --format=%H -- $CODE) clean" > $OUT/ndguard_commit.txt; say "code commit $(cat $OUT/ndguard_commit.txt)"
[ "$(shasum -a 256 $G1400 | cut -c1-16)" = 7e77906cff224954 ] || { say "prompt set differs; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
got=$(adb shell sha256sum $GB/$CFG < /dev/null | cut -c1-16); [ "$got" = 319fca35cefd07c1 ] || { say "$CFG sha $got != 319fca35cefd07c1; stop"; exit 1; }
for pair in 1:30af6945552a8121 2:9d81ad6765643e58 3:04c4e755c08e3c26; do
  n=${pair%%:*}; want=${pair##*:}
  got=$(adb shell sha256sum $GB/llama_v3_2_1b_instruct_w4a16_DEFAULT_W4A16_part_${n}_of_3.bin < /dev/null | cut -c1-16)
  [ "$got" = "$want" ] || { say "context binary $n sha $got != $want; stop"; exit 1; }
done
adb shell cat $GB/$CFG < /dev/null > $OUT/genie_config.json
grep -q 'QnnHtp' $OUT/genie_config.json || { say "the Genie config does not name the QnnHtp backend; stop"; exit 1; }
while busy; do say "a model process is running on the board; waiting"; sleep 60; done
say "board files equal M9-S213r's sha256s; config backend QnnHtp"
if [ ! -s $OUT/probe.json ]; then
  cool $(( $(date +%s) - 600 )); while busy; do say "a model process is running on the board; waiting"; sleep 60; done
  "${PY[@]}" -m bench.nd_s227c_run $OUT probe < /dev/null; rc=$?
  say "watcher probe: $(cat $OUT/probe.json 2>/dev/null) rc $rc"
  [ $rc -eq 0 ] || { say "V6: the watcher probe failed; stop before any arm"; exit 1; }
fi
last=$(( $(date +%s) - 600 ))
for ARM in R_a D_a G1_a W_a F W_b G1_b D_b R_b; do
  [ -s $OUT/$ARM.summary.json ] && { say "$ARM done before, skipped"; continue; }
  for t in 1 2 3; do
    old=($OUT/${ARM}_*.jsonl(N) $OUT/$ARM.cut.json(N))
    if (( ${#old} )); then d=$OUT/dropped/${ARM}_$(date +%H%M%S); mkdir -p $d; mv $old $d/; say "$ARM: unfinished earlier attempt set aside in $d"; fi
    cool $last; while busy; do say "a model process is running on the board; waiting"; sleep 60; done
    "${PY[@]}" -m bench.nd_s227c_run $OUT $ARM < /dev/null; rc=$?; last=$(date +%s)
    [ $rc -eq 0 ] && break
    say "$ARM try $t: rc $rc (3 = cut by a USB read failure)"
  done
  [ -s $OUT/$ARM.summary.json ] || { say "$ARM not finished after 3 tries; stop (rerun to continue)"; exit 1; }
done
"${PY[@]}" -m bench.nd_s227c read $OUT > $OUT/reading.out 2>&1
say "M9-S227c done: $(.venv/bin/python -c "import json; d=json.load(open('$OUT/reading.json')); print(d.get('reading'))")"
