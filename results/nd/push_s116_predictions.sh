#!/bin/zsh
# Push each M9-S116 prediction (and its reference session R) to origin as soon as "PREDICTION WRITTEN" appears, before that
# arm's test passes (S's instruction). Only <arm>_pred.json and <arm>_R.jsonl are added: never a running test-pass file.
cd "${0:A:h}/../.."
O=results/nd/m9_s116_sm8750; U=ssh://git@ssh.github.com:443/Gagan-453/field-mind.git; P=${1:?driver pid}; seen=" ${2:-} "   # $2 = arms already pushed (e.g. "D")
while kill -0 $P 2>/dev/null; do
  for arm in $(grep "PREDICTION WRITTEN" $O/run.log 2>/dev/null | sed -E 's/.* ([A-Za-z0-9]+) PREDICTION WRITTEN.*/\1/'); do
    [[ " $seen " == *" $arm "* ]] && continue
    git add $O/${arm}_pred.json $O/${arm}_R.jsonl && git commit -q -m "nd (G): M9-S116 SM8750 arm $arm prediction written BEFORE its test passes (pushed at once, as S asked)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && git pull -q --no-rebase --no-edit $U nd-paper && git push -q $U nd-paper && echo "$(date '+%F %T') pushed $arm prediction $(git rev-parse --short HEAD)" >> $O/push.log
    seen="$seen $arm"
  done
  sleep 20
done
