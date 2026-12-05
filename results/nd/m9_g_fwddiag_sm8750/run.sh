#!/bin/zsh
# G diagnostic (2026-11-29 18:1x laptop clock), not an experiment, no model calls: why does the laptop's adb forward tcp:8080 vanish
# ~14-17 min into SM8750 runs (S198c x2, S203v2h dev 1)? Starts the 8B lane (bench.board start npu), then every 5 s logs adb state, forward
# list, /health; on any change logs the line. 45 min, then saves board logcat (adbd / usb lines) and stops the lane.
cd "${0:A:h}/../../.."
export ANDROID_SERIAL=1d9c8f40; D=results/nd/m9_g_fwddiag_sm8750; PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $D/diag.log; }
adb logcat -c < /dev/null
"${PY[@]}" -m bench.board start npu Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf > $D/start.txt 2>&1 < /dev/null; say "lane start rc=$?"
prev=""; end=$(( $(date +%s) + 2700 ))
while [ $(date +%s) -lt $end ]; do
  st=$(adb get-state 2>&1 | tr -d '\r'); fw=$(adb forward --list 2>&1 | tr '\n' ';'); h=$(curl -s -m 2 http://127.0.0.1:8080/health | tr -d '\n' | cut -c1-30)
  cur="state=$st fw=$fw health=${h:-none}"; [[ $cur != $prev ]] && say "$cur"; prev=$cur; sleep 5
done
adb logcat -d < /dev/null 2>/dev/null | grep -iE 'adbd|usb|ffs|forward' | tail -300 > $D/logcat_adbd_usb.txt
"${PY[@]}" -m bench.board stop > /dev/null 2>&1; say "done; logcat lines $(wc -l < $D/logcat_adbd_usb.txt)"
