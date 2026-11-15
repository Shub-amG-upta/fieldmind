#!/bin/zsh
# Gate stage 1 (reports/gate_stage1_prereg.md): arms A (always) and C (gate) on the SM8650, paired per episode, plant by
# plant, then A2 (A again) on boiler + Cranfield. Waits for the SM8650 energy queue. Never deletes anything.
#   nohup caffeinate -dimsu zsh results/gate/run_stage1_sm8650.sh > results/gate/stage1.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592
LOG=results/gate/stage1_sm8650.log
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])' 2>/dev/null; }
cool() { local t0=$(date +%s) c; while true; do c=$(temp); [[ -n $c && $c != None ]] && awk "BEGIN{exit !($c <= 35.1)}" && break; [ $(( $(date +%s) - t0 )) -ge 900 ] && break; sleep 20; done; say "cool: $c C after $(( $(date +%s) - t0 )) s"; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-16 18:00:00' +%s)
typeset -A OV=(boiler configs/v3.yaml cf configs/v3.yaml,configs/cranfield.yaml tep configs/v3.yaml,configs/tep.yaml)
BOILER=(dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal)
CF=(cf_F1_1.2_air_line_blockage cf_F2_2.2_water_line_blockage cf_F3_3.2_top_separator_input_blockage cf_F4_4.2_open_direct_bypass cf_F5_5.1_slugging_conditions cf_F6_6.1_pressurization_of_the_2in_line)
TEP=(tep_board_F01_r1 tep_board_F02_r1 tep_board_F03_r1 tep_board_F04_r1 tep_board_F05_r1 tep_board_F06_r1 tep_board_F07_r1 tep_board_F08_r1 tep_board_F09_r1 tep_board_F10_r1 tep_board_F11_r1 tep_board_F12_r1 tep_board_F13_r1 tep_board_F14_r1 tep_board_F15_r1 tep_board_F16_r1 tep_board_F17_r1 tep_board_F18_r1 tep_board_F19_r1 tep_board_F20_r1 tep_board_N_r1 tep_board_N_r2)
say "gate stage 1 driver start; waiting for the SM8650 energy queue"
grep -q '^# Gate stage 1: the gate measured on the board' reports/gate_stage1_prereg.md || { say "pre-registration missing; stop"; exit 1; }
while pgrep -f "queue_energy_sm8650.sh|run_energy2_sm8650.sh|run_6c2_sm8650.sh|run_6c3_sm8650.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
arm() {   # arm plant episode
  local a=$1 p=$2 ep=$3 extra=()
  [ $(date +%s) -lt $DEADLINE ] || { say "deadline: $a $p $ep not run"; return 1; }
  [[ $a == C ]] && extra=(--bev unsure_only=on)
  local c=$(temp) t0=$(date +%s)                 # amendment 3: safety guard only above 90 C
  if [[ -n $c && $c != None ]] && awk "BEGIN{exit !($c > 90.0)}"; then
    while true; do c=$(temp); [[ -n $c && $c != None ]] && awk "BEGIN{exit !($c <= 70.0)}" && break
      [ $(( $(date +%s) - t0 )) -ge 900 ] && break; sleep 20; done
    say "guard: waited $(( $(date +%s) - t0 )) s, chip now $c C"
  fi
  say "start $a $p $ep, chip $(temp) C"        # amendment 2: no extra cooling (as the saved dev runs)
  "${PY[@]}" bench/benchmark.py gate1_${a}_$p $ep --plain --overlay ${OV[$p]} --merge-rule hybrid $extra >> $LOG 2>&1 < /dev/null
  say "$a $p $ep rc=$?"
}
for p in boiler cf tep; do
  case $p in boiler) eps=($BOILER);; cf) eps=($CF);; tep) eps=($TEP);; esac
  i=0; for ep in $eps; do i=$((i+1))           # amendment 3: order alternates per episode
    if (( i % 2 )); then arm A $p $ep || break 2; arm C $p $ep || break 2
    else arm C $p $ep || break 2; arm A $p $ep || break 2; fi; done
done
for p in boiler cf; do
  case $p in boiler) eps=($BOILER);; cf) eps=($CF);; esac
  for ep in $eps; do arm A2 $p $ep || break 2; done
done
say "gate stage 1 driver done"
