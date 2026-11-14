# Board run: H5 on the phone NPU (for whichever laptop has the SM8750)

Written 2026-11-14. Branch `fe-baseline`. Rules: `reports/reading_test_prereg.md`, **Amendment A5**.
**Run only after A5 shows a dated "Agreed" line from Shubham.**

**What it tests:** on TEP (Mac), the 4-bit Llama 3B's one-word check said "yes" to wrong cases 92% of the time against
60% for 8-bit. This repeats the same check on the NPU. **Time:** about 1.5 h (estimated from the SM8650's ~690 ms per call).

## Steps
```
git fetch origin fe-baseline && git merge FETCH_HEAD
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_reading_test.py     # expect all pass
export BOARD_SERIAL=1d9c8f40
adb -s $BOARD_SERIAL shell getprop ro.soc.model      # SM8750P
adb -s $BOARD_SERIAL shell pidof llama-server        # must print nothing
adb -s $BOARD_SERIAL shell ls /data/local/tmp/llm/ | grep Llama-3.2-3B    # both the Q4_0-pure-embq8 and Q8_0-pure files
nohup caffeinate -dimsu zsh results/run_h5_npu.sh > results/echo/h5_npu.out 2>&1 < /dev/null &
tail -f results/echo/RUNLOG_h5_npu.txt
```
- The script checks the chip, starts the NPU lane at 2 HVX threads (stops if the log doesn't show `threads 2, hvx 2`;
  the lane refuses a file whose sha256 doesn't match), cools before each step, and runs the 4-bit then the 8-bit arm:
  TEP (1,466 calls), then set H (1,354 calls).
- If an 8-bit file is missing on the board: push `~/fieldmind-build/gguf/Llama-3.2-3B-Instruct-Q8_0-pure.gguf` to
  `/data/local/tmp/llm/`, then compare `sha256sum` on the board with `d91f61ab…`.
- Resumable: run the same command again after a stop.
- On the SM8650 the same script labels the arms `npu8650_…`; the SM8750 is the primary chip.

## Hand back
```
git add -f results/echo/reading_per_case_npu*.jsonl results/echo/RUNLOG_h5_npu.txt results/echo/lane_h5_*.txt
git commit -m "H5 on the NPU (A5): runs, not scored"
```
Push and tell Shubham. **No score, rerun or drop after looking.** Scoring (Shubham's laptop):
```
env -u PYTHONPATH .venv/bin/python bench/reading_test.py score h5 reports/data/reading_requests_tep.json \
  results/echo/reading_per_case_npu8750_q4_0_tep.jsonl results/echo/reading_per_case_npu8750_q8_0_tep.jsonl \
  --arms npu8750_q4_0,npu8750_q8_0 --bootstrap 2000
```
