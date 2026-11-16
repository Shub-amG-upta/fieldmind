#!/bin/zsh
# After the laptop shutdown (2026-11-16 ~21:20-22:00): restart the SM8650 chain and the #27 build, in order. Each driver
# resumes (skips finished arms / models) and waits for the one before it. From the nd-paper repo root:
#   zsh results/nd/resume_after_shutdown.sh
cd "${0:A:h}/../.."
[[ "$(adb -s ab8f6592 get-state 2>/dev/null)" == device ]] || { echo "SM8650 not connected; plug it in and rerun"; exit 1; }
L=results/nd/m9_sweep2_sm8650/m9.log
if ! grep -q "M9-S42 done" $L; then nohup caffeinate -dimsu zsh results/nd/run_m9_s42.sh >> results/nd/m9_s42.out 2>&1 < /dev/null & echo "M9-S42 resumed"; fi
sleep 2; nohup caffeinate -dimsu zsh results/nd/run_m9_s44.sh sm8650 >> results/nd/m9_s44_sm8650.out 2>&1 < /dev/null &
sleep 2; nohup caffeinate -dimsu zsh results/nd/run_m9_s45.sh sm8650 2 >> results/nd/m9_s45_sm8650.out 2>&1 < /dev/null &
grep -q "sweep build finished" results/nd/sweep_build.out || { nohup caffeinate -ims zsh bench/build_sweep_models.sh >> results/nd/sweep_build.out 2>&1 < /dev/null & echo "#27 build resumed"; }
sleep 3; pgrep -fl "run_m9_s4[245]|build_sweep_models" | grep -v caffeinate
sleep 2; nohup caffeinate -dimsu zsh results/nd/run_m9_s46.sh sm8650 >> results/nd/m9_s46_sm8650.out 2>&1 < /dev/null &
echo "M9-S46 (#27 sweep) queued after M9-S45b; models without a build record yet (Qwen2.5-3B) are skipped and run in a second pass"
