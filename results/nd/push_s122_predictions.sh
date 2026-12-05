#!/bin/zsh
# Push each M9-S122 SM8750 prediction (and its reference session R) as soon as "PREDICTION WRITTEN" appears, before that arm's test
# passes (as M9-S116). Only <arm>_pred.json and <arm>_R.jsonl are added: never a running test-pass file. $1 = driver pid.
cd "${0:A:h}/../.."
O=results/nd/m9_s122_sm8750; U=ssh://git@ssh.github.com:443/Gagan-453/field-mind.git; P=${1:?driver pid}; seen=" ${2:-} "
while kill -0 $P 2>/dev/null; do
  for arm in $(grep "PREDICTION WRITTEN" $O/run.log 2>/dev/null | sed -E 's/.* ([A-Za-z0-9]+) PREDICTION WRITTEN.*/\1/'); do
    [[ " $seen " == *" $arm "* ]] && continue
    git add $O/${arm}_pred.json $O/${arm}_R.jsonl && git commit -q -m "nd (G): M9-S122 SM8750 arm $arm prediction written BEFORE its test passes (pushed at once)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && git pull -q --no-rebase --no-edit $U nd-paper && git push -q $U nd-paper && echo "$(date '+%F %T') pushed $arm prediction $(git rev-parse --short HEAD)" >> $O/push.log
    seen="$seen $arm"
  done
  sleep 20
done
