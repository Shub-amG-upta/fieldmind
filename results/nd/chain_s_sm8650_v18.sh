#!/bin/zsh
# SM8650 chain v18 (S, 26 Nov): the queue in order of importance (Shubham: "ok queue the runs according to importance"). Deletes nothing except what run_disk_cleanup_sm8650.sh deletes after a per-file sha256 check. No trap.
# 1 M9-S188 (running, started separately; waited for)  2 disk cleanup  3 M9-S189b if G's rewrite package is on the board  4 M9-G3 under an adb watchdog  5 M9-S189b again if the package arrived meanwhile  6 fillers S163, S164.
# A failing step never stops the chain (keep the board busy).
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_v18.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
PKG=/data/local/tmp/llm/nd_m3/rewrite-1f17b366a
s189b() {
  if [ -d results/nd/m9_s189b_sm8650 ]; then say "S189b: output dir exists, skipped"; return; fi
  if adb -s ab8f6592 shell "test -x $PKG/bin/llama-server" </dev/null 2>/dev/null; then
    say "M9-S189b start"
    env -u PYTHONPATH .venv/bin/python -B -m bench.nd_rewrite_screen --rewrite-sha 1f17b366a517663e89552b92fc48cb97699cc0ac --serial ab8f6592 --threads 4 --run-id M9-S189b --out results/nd/m9_s189b_sm8650 --execute >> results/nd/m9_s189b_sm8650.out 2>&1 < /dev/null; say "M9-S189b rc=$?"
  else say "M9-S189b: rewrite package not on the board yet, skipped"; fi
}
say "chain v18 start; waiting for M9-S188"
while pgrep -f "bench.nd_queue_followups gsm8k-tokens" > /dev/null; do sleep 30; done
say "M9-S188 ended"
say "disk cleanup"; zsh results/nd/run_disk_cleanup_sm8650.sh >> results/nd/m9_disk_cleanup_sm8650.out 2>&1 < /dev/null; say "cleanup rc=$?"
s189b
say "M9-G3 (watched)"; zsh results/nd/run_g3_watch.sh; say "M9-G3 rc=$?"
adb -s ab8f6592 wait-for-device 2>/dev/null; s189b
say "fillers"
WAIT_FOR=none-xyz zsh results/nd/run_m9_s163.sh >> results/nd/m9_s163_sm8650.out 2>&1 < /dev/null; say "M9-S163 rc=$?"
WAIT_FOR=none-xyz zsh results/nd/run_m9_s164.sh >> results/nd/m9_s164_sm8650.out 2>&1 < /dev/null; say "M9-S164 rc=$?"
say "chain v18 done"
