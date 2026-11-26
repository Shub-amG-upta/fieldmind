#!/bin/zsh
# M9-G3 under an adb watchdog (note 2): stop the driver at the first lost / unauthorized reading (polled every 10 s).
cd "${0:A:h}/../.."
zsh results/nd/run_m9_g3.sh >> results/nd/m9_g3_sm8650.out 2>&1 < /dev/null &
pid=$!
while kill -0 $pid 2>/dev/null; do
  st=$(adb -s ab8f6592 get-state 2>&1 | tr -d '\r\n')
  if [ "$st" != "device" ]; then
    echo "$(date '+%F %T') WATCHDOG: adb state '$st': stopping M9-G3" | tee -a results/nd/m9_g3_sm8650/run.log
    pkill -P $pid; kill $pid 2>/dev/null; pkill -f bench.nd_genie; exit 3
  fi
  sleep 10
done
wait $pid
