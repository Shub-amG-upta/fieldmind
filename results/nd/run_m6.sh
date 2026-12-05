#!/bin/zsh
# m6 (reports/nd/m6_decisions_prereg.md): 3 runs of the saved runs' configuration on 18 new dev episodes, after the
# v75 test-backend-ops job is off the board. Board pinned by ANDROID_SERIAL.
set -u
cd "${0:A:h}/../.."
EP=(dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal)
while pgrep -f "test-backend-ops" >/dev/null || adb -s ab8f6592 shell 'ps -A' 2>/dev/null | grep -q test-backend-ops; do sleep 30; done
for r in 1 2 3; do
  echo "$(date '+%F %T') m6_new_r$r start" >> results/nd/m6.log
  env -u PYTHONPATH scripts/benchmark.sh m6_new_r$r ${EP[@]} --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain > results/nd/m6_new_r$r.out 2>&1
  echo "$(date '+%F %T') m6_new_r$r end rc=$?" >> results/nd/m6.log
done
echo "$(date '+%F %T') m6 done" >> results/nd/m6.log
