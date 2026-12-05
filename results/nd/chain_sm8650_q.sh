#!/bin/zsh
# chain_q (S, 21 Nov 04:56): after chain_p (M9-S106) ends, M9-S112 (hot perplexity) then M9-S113 (7.2 twin), both from the
# up-to-date worktree nd-run3. LiteRT NPU (M9-S101) is added in front by a later chain only if its build succeeds. No trap.
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain_q start: M9-S112, M9-S113 after chain_p (M9-S106)"
while pgrep -f "chain_sm8650_p.sh" > /dev/null; do sleep 60; done
say "start: run_m9_s112.sh sm8650 (nd-run3)"
(cd ../nd-run3 && zsh results/nd/run_m9_s112.sh sm8650 > results/nd/m9_s112.out 2>&1 < /dev/null); say "end ($?): run_m9_s112.sh"
say "start: run_m9_s113.sh sm8650 (nd-run3)"
(cd ../nd-run3 && zsh results/nd/run_m9_s113.sh sm8650 > results/nd/m9_s113.out 2>&1 < /dev/null); say "end ($?): run_m9_s113.sh"
