#!/bin/zsh
# G diagnostic part 2 (2026-11-29 18:4x), not an experiment, not counted: part 1 (45 min idle 8B lane) never lost the forward. Same
# 8B lane at default build, nd_stress load (ST-1 prompts, 300 calls) while every 5 s logging adb state, forward list, /health, cpu temp.
cd "${0:A:h}/../../.."
export ANDROID_SERIAL=1d9c8f40; D=results/nd/m9_g_fwddiag_sm8750; PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $D/load.log; }
adb logcat -c < /dev/null
"${PY[@]}" -m bench.board start npu Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf > $D/load.start.txt 2>&1 < /dev/null; say "lane start rc=$?"
"${PY[@]}" -m bench.nd_stress run reports/data/nd_stress_ids.json --url http://127.0.0.1:8080 --session DIAG --reps 25 --out $D/load.jsonl --lane npu > $D/load.client.txt 2>&1 < /dev/null &
cl=$!; prev=""
while kill -0 $cl 2>/dev/null; do
  st=$(adb get-state 2>&1 | tr -d '\r'); fw=$(adb forward --list 2>&1 | grep -c 'tcp:8080 tcp:8080'); h=$(curl -s -m 2 http://127.0.0.1:8080/health | tr -d '\n' | cut -c1-20)
  cur="state=$st fwd8080=$fw health=${h:-none}"; [[ $cur != $prev ]] && say "$cur; forwards: $(adb forward --list 2>&1 | tr '\n' ';'); temp: $("${PY[@]}" -m bench.board temp 2>/dev/null | tr -d '\n ' | grep -o '"cpu_max_c":[0-9.]*')"; prev=$cur
  if [[ $fw == 0 ]]; then adb logcat -d < /dev/null 2>/dev/null | tail -400 > $D/load.logcat_at_loss.txt; fi
  sleep 5
done
say "client ended: $(tail -1 $D/load.client.txt | cut -c1-200)"
adb logcat -d < /dev/null 2>/dev/null | grep -iE 'adbd|usb|ffs' | tail -300 > $D/load.logcat_adbd_usb.txt
"${PY[@]}" -m bench.board stop > /dev/null 2>&1; say "done"
