# Mac run: does FaultExplainer's evaluation leak change the answers? (Amendment A4, about 6–7 h)

Written 2026-11-15. Branch `fe-baseline` on origin. Rules: `reports/ext_faultexplainer_prereg.md`, **Amendment A4**,
fixed by commit before any call on these cases.

**What it tests:** FaultExplainer's published evaluation prompt contains the true fault number ("start your response with
Fault 6 …"). On its own 9 cases, the 3B picked the true fault first far more often with that text than without it.
This run repeats the comparison on **90 new cases** (Rieth TEP runs 2–11, built with FaultExplainer's own code) on two
models.

```
git fetch origin fe-baseline && git merge FETCH_HEAD
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_ext_faultexplainer_baseline.py     # expect all pass
shasum -a 256 reports/data/ext_faultexplainer_runs2_11.json      # must start 8933c0b6
caffeinate -dimsu zsh results/run_fe_runs_mac.sh
```
- Runs Llama 3B Q8 (`fe_m2_q8_0`), then Qwen 7B Q8 (`fe_m3_qwen25_7b_q8_0`): 270 calls each (3 forms, original order).
- Resumable: run the same command again after a stop.
- No FaultExplainer checkout is needed; the prompts are in the request file.

**Hand back:**
```
git add -f results/ext/fe_runs_*.jsonl results/ext/RUNLOG_fe_runs.txt
git commit -m "FaultExplainer A4: Mac runs (not scored)" && git push origin bc-runs
```
**No score, rerun or drop after looking.** Leave the server logs out.
