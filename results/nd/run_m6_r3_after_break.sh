#!/bin/zsh
# m6 run 3 after the human's board break (2026-11-12 ~16:50, lid closed, QIDK unplugged ~15 min).
# Replaces the last iteration of results/nd/run_m6.sh, whose loop was stopped during r2 so that r3 could not start or
# run across the break. Same command as run_m6.sh. Also restarts the echo runner (~/projects/fieldmind-bc) if it stopped
# with FAILED during the break (it resumes where it stopped).
#   1. wait for r2's benchmark (pid $R2PID) to exit; log it
#   2. wait until the board (ab8f6592) has been present and the Mac on AC for 120 s in a row
#   3. record whether the board rebooted (boot time from /proc/uptime vs the one recorded before the break, 30 s
#      slack). The human cannot leave the QIDK powered, so a reboot is expected: r3 then runs on the new boot under
#      amendment M1 of reports/nd/m6_decisions_prereg.md (r1 vs r2 primary; r3 separate, cross-boot)
#   4. run r3, logging start and end to results/nd/m6.log
set -u
cd "${0:A:h}/../.."
R2PID=${R2PID:-41456}
BOOT_BEFORE=${BOOT_BEFORE:-}          # unix seconds, set by the caller
SERIAL=ab8f6592
EP=(dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal)
LOG=results/nd/m6.log
log() { echo "$(date '+%F %T') $*" >> $LOG; }
ECHO_DIR=~/projects/fieldmind-bc
echo_restart() {   # restart the echo runner if it is not running and its last line says FAILED
  pgrep -f "echo_mac_runs.sh" >/dev/null && return
  grep -q "FAILED\|not healthy" <(tail -3 $ECHO_DIR/results/echo/RUNLOG.txt) || return
  log "echo runner had stopped ($(tail -1 $ECHO_DIR/results/echo/RUNLOG.txt)); restarting it (resumable)"
  (cd $ECHO_DIR && nohup caffeinate -dimsu zsh -c "$ECHO_CMD" >> results/echo/full_run.out 2>&1 < /dev/null &)
}
ECHO_CMD=${ECHO_CMD:-}

while kill -0 $R2PID 2>/dev/null; do sleep 10; done
log "m6_new_r2 benchmark exited (pid $R2PID); batch status: $(grep batch_end results/benchmarks/RUN_LOG.jsonl 2>/dev/null | grep m6_new_r2 | tail -1 | cut -c1-200)"

ok=0
while [ $ok -lt 12 ]; do
  if [ "$(adb -s $SERIAL get-state 2>/dev/null)" = device ] && pmset -g batt | grep -q "AC Power"; then
    ok=$((ok + 1))
  else
    ok=0
  fi
  [ -n "$ECHO_CMD" ] && pmset -g batt | grep -q "AC Power" && echo_restart
  sleep 10
done
up=$(adb -s $SERIAL shell cat /proc/uptime | cut -d' ' -f1 | cut -d. -f1)
boot=$(( $(date +%s) - up ))
log "board present and Mac on AC for 120 s; board uptime ${up} s, boot at $(date -r $boot '+%F %T') (before the break: $(date -r ${BOOT_BEFORE:-0} '+%F %T'))"
if [ -n "$BOOT_BEFORE" ] && [ $(( boot - BOOT_BEFORE )) -gt 30 -o $(( BOOT_BEFORE - boot )) -gt 30 ]; then
  log "BOARD REBOOTED during the break (human: the QIDK cannot stay powered). r3 runs on the NEW boot as amendment M1 of reports/nd/m6_decisions_prereg.md: primary analysis r1 vs r2 (same boot), r3 reported separately as cross-boot."
else
  log "same boot as r1 and r2: r3 as pre-registered"
fi
[ -n "$ECHO_CMD" ] && echo_restart
log "m6_new_r3 start"
env -u PYTHONPATH scripts/benchmark.sh m6_new_r3 ${EP[@]} --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain > results/nd/m6_new_r3.out 2>&1
log "m6_new_r3 end rc=$?"
log "m6 done"
