#!/bin/zsh
# SM8650 chain v16 (S, 25 Nov): chain v15 plus the Genie two-process twin M9-G3 after M9-S180 in retry pass 1 (Shubham: "queue the twin run according to importance"). The safety net behind chain v14.
# When v14 has ended, it makes TWO more passes over the drivers that can stop early (M9-S179, S180, S183, S156): before each pass an arm whose rows are
# incomplete (fewer than 100) is renamed *.partial.<time> so a driver cannot mistake it for done; a driver skips arms that are done and re-runs the rest.
# Then the registered fillers M9-S163 and S164 (they skip what is done). A failing driver never stops the chain. Deletes nothing. No trap.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_v16.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
heal() {   # rename incomplete arm files (< 100 rows) so a driver re-runs the arm
  .venv/bin/python - <<'PY'
import glob, os, time
t = int(time.time()); n = 0
for pat in ("results/nd/m9_s179_sm8650/*/*.jsonl", "results/nd/m9_s156_sm8650/*.A.jsonl", "results/nd/m9_s156_sm8650/*.B.jsonl"):
    for p in glob.glob(pat):
        if ".partial." in p or ".void_" in p or p.endswith(".client.txt") or ".temps." in p:
            continue
        rows = sum(1 for l in open(p) if l.strip())
        if rows < 100:
            os.rename(p, f"{p}.partial.{t}"); n += 1; print("renamed", p, rows)
print("healed", n)
PY
}
say "chain v16 start; waiting for chain v14"
while pgrep -f "zsh results/nd/chain_s_sm8650_v14.sh" > /dev/null; do sleep 30; done
say "chain v14 ended"
for pass in 1 2; do
  say "retry pass $pass: heal"; heal 2>&1 | tee -a $LOG
  say "pass $pass: M9-S179"; WAIT_FOR=none-xyz zsh results/nd/run_m9_s179.sh sm8650 >> results/nd/m9_s179_sm8650.out 2>&1 < /dev/null; say "M9-S179 rc=$?"
  say "pass $pass: M9-S180"; zsh results/nd/run_m9_s180.sh >> results/nd/m9_s180.out 2>&1 < /dev/null; say "M9-S180 rc=$?"
  if [ $pass -eq 1 ]; then say "pass 1: M9-G3 (Genie two processes, twin)"; zsh results/nd/run_m9_g3.sh >> results/nd/m9_g3_sm8650.out 2>&1 < /dev/null; say "M9-G3 rc=$?"; fi
  say "pass $pass: M9-S183"; zsh results/nd/run_m9_s183.sh sm8650 >> results/nd/m9_s183_sm8650.out 2>&1 < /dev/null; say "M9-S183 rc=$?"
  say "pass $pass: M9-S156"; WAIT_FOR=none-xyz zsh results/nd/run_m9_s156.sh >> results/nd/m9_s156.out 2>&1 < /dev/null; say "M9-S156 rc=$?"
done
say "fillers"
WAIT_FOR=none-xyz zsh results/nd/run_m9_s163.sh >> results/nd/m9_s163_sm8650.out 2>&1 < /dev/null; say "M9-S163 rc=$?"
WAIT_FOR=none-xyz zsh results/nd/run_m9_s164.sh >> results/nd/m9_s164_sm8650.out 2>&1 < /dev/null; say "M9-S164 rc=$?"
say "chain v16 done"
