#!/bin/zsh
# Every 30 min (Shubham, 2026-11-17: "keep pulling and pushing updates and data to Gagan each half an hour"):
# pull origin/nd-paper into the board worktree, copy S's in-progress raw data from the run checkout (copies only; the
# running drivers' files are never touched), commit "unscored, in progress" if anything changed, push. Never deletes.
B=/Users/shubhamgupta/Desktop/field-mind/.worktrees/board; N=/Users/shubhamgupta/Desktop/field-mind/.worktrees/nd-paper
LOG=$N/results/nd/sync_30min.log
DIRS=(m9_modelsweep_sm8650 m9_hmxswitch_sm8650 m9_chain_sm8650 m9_waitlong_sm8650 m9_gsm8k_sm8650 m9_genielen_sm8650 m9_w100rate_sm8650 m9_probe_sm8650 m9_sweep3_sm8650 m9_onethread_long_sm8650 m9_distinct_sm8650 m9_phase_sm8650 m9_evalcb_sm8650 m9_diag_sm8650 m9_gpucpu_sm8650 m9_mmlu_sm8650 m9_layersync_sm8650 m9_safeguard_sm8650 m9_layercopy_sm8650 m9_phi_sm8650 m9_layerhash_sm8650 m9_req100_sm8650 m9_phi2048_sm8650 m9_layerwait_sm8650)
say() { echo "$(date '+%F %T') $*" >> $LOG; }
while true; do
  cd $B
  before=$(git rev-parse HEAD)
  git fetch -q origin 2>>$LOG
  new=$(git log --format='%h %an: %s' $before..origin/nd-paper --author=Gagan 2>/dev/null | cut -c1-200)
  if ! git merge --ff-only -q origin/nd-paper 2>>$LOG; then
    git rebase -q origin/nd-paper 2>>$LOG || { git rebase --abort 2>/dev/null; say "SYNC PROBLEM: could not rebase on origin; skipped this round"; sleep 1800; continue; }
  fi
  [ -n "$new" ] && echo "$new" | while read -r l; do say "NEW FROM G: $l"; done
  for d in $DIRS; do [ -d $N/results/nd/$d ] && { mkdir -p results/nd/$d; rsync -a $N/results/nd/$d/ results/nd/$d/; }; done
  git add --sparse results/nd/${^DIRS} 2>>$LOG   # --sparse: the board checkout is sparse; plain add silently skipped new folders (fixed 17 Nov 09:50)
  if ! git diff --cached --quiet; then
    git commit -q -m "nd (S): auto-sync, raw data in progress, unscored ($(git diff --cached --name-only | cut -d/ -f3 | sort -u | tr '\n' ' '))

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && { git push -q origin HEAD:nd-paper 2>>$LOG && say "pushed $(git log --oneline -1 | cut -c1-60)" || say "SYNC PROBLEM: push failed"; }
  else
    say "nothing new of ours to push"
  fi
  sleep 1800
done
