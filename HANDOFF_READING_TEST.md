# Mac run: the reading test (for the Claude session on Gagan's 24 GB Mac)

Written 2026-11-14 on Shubham's laptop. Branch `fe-baseline`. Rules: `reports/reading_test_prereg.md`.
**The full run starts only after that file is agreed and dated under "Agreed".** The pilot can run before.

**What it tests:** whether the model's hidden signal comes from the evidence or from the code's belief line, and whether
judging each case alone (yes/no) beats the code's first answer. **Time:** one night, about 8–10 hours.

## 1. Get the code
```
cd ~/projects/fieldmind-bc
git fetch origin fe-baseline && git merge FETCH_HEAD
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_reading_test.py tests/test_echo_4bit.py   # expect all pass
```

## 2. Pilot (5 minutes, not scored)
```
LIMIT=2 OUT=/tmp/reading_pilot bench/reading_test_runs.sh pilot ~/fieldmind-build/gguf/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
```
`/tmp/reading_pilot` should hold `reading_list_pilot.jsonl` (6 rows) and `reading_per_case_pilot.jsonl` (7 rows),
all `"status": "ok"`.

## 3. Full run (after "Agreed")
```
G=~/fieldmind-build/gguf
caffeinate -dimsu bench/reading_test_runs.sh \
  m1_q4_0             $G/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf \
  m2_q8_0             $G/Llama-3.2-3B-Instruct-Q8_0-pure.gguf \
  m3_qwen25_7b_q8_0   $G/Qwen2.5-7B-Instruct-Q8_0-pure.gguf \
  m4_llama31_8b_q8_0  $G/Meta-Llama-3.1-8B-Instruct-Q8_0-pure.gguf \
  m7_qwen3_17b_q8_0   $G/Qwen3-1.7B-Q8_0-pure.gguf
```
- Use exactly these labels and the same files as the 4-bit run (`results/echo/RUNLOG_4bit.txt`).
- Restart with the same command if it stops; a failed step writes `FAILED` to `results/echo/RUNLOG_reading.txt`.
- The 3B arms go first.

## 4. Hand back
```
git add -f results/echo/reading_*.jsonl results/echo/RUNLOG_reading.txt
git commit -m "reading test: Mac runs (not scored)"
```
Push `bc-runs` and tell Shubham. Leave the server logs out. **Do not score, rerun or drop anything after looking.**

---

## 5. The same test on TEP and Cranfield (only after Amendment A1 is agreed)
The rules are in `reports/reading_test_prereg.md`, Amendment A1. These are two new request files, with the same
arms, labels and files as above:

| set | file | requests | what it is |
|---|---|---|---|
| TEP | `reports/data/reading_requests_tep.json` | 400 | **held out**: new dev run 13, never used before |
| Cranfield | `reports/data/reading_requests_cranfield.json` | 141 | **not held out**: set R's scored Cranfield prompts |

**Changes from set H:**
- **The script sends the `original` form too.** For set H those rows came from the 4-bit run; the new sets have
  none.
- **Outputs get the suffix:** `h_prior_<label>_tep.jsonl`, `reading_list_<label>_tep.jsonl`,
  `reading_per_case_<label>_tep.jsonl`, and the same with `_cranfield`.
- **The script refuses** another request file without `SUFFIX`.

**Pilot (not scored):**
```
LIMIT=2 REQ=reports/data/reading_requests_tep.json SUFFIX=_tep OUT=/tmp/reading_pilot2 \
  bench/reading_test_runs.sh pilot ~/fieldmind-build/gguf/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
```
Expect 2 rows in `h_prior_pilot_tep.jsonl`, 6 in `reading_list_pilot_tep.jsonl` and 7 in
`reading_per_case_pilot_tep.jsonl`, all `"status": "ok"`. For Cranfield (`_cranfield`), expect 2, 6 and 5.

**Full run (TEP first, then Cranfield):**
```
G=~/fieldmind-build/gguf
ARMS=(m1_q4_0 $G/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf  m2_q8_0 $G/Llama-3.2-3B-Instruct-Q8_0-pure.gguf
      m3_qwen25_7b_q8_0 $G/Qwen2.5-7B-Instruct-Q8_0-pure.gguf  m4_llama31_8b_q8_0 $G/Meta-Llama-3.1-8B-Instruct-Q8_0-pure.gguf
      m7_qwen3_17b_q8_0 $G/Qwen3-1.7B-Q8_0-pure.gguf)
REQ=reports/data/reading_requests_tep.json SUFFIX=_tep caffeinate -dimsu bench/reading_test_runs.sh $ARMS
REQ=reports/data/reading_requests_cranfield.json SUFFIX=_cranfield caffeinate -dimsu bench/reading_test_runs.sh $ARMS
```

**Calls per arm:**

| set | original | list | per-case |
|---|---|---|---|
| TEP | 400 | 1,200 | 1,466 |
| Cranfield | 141 | 423 | 304 |
| set H, for comparison | – | 1,200 | 1,354 |

**Time (estimated from set H's night, not timed):** TEP about 10–12 h, Cranfield about 3 h.

**Hand back:**
```
git add -f results/echo/h_prior_*_tep.jsonl results/echo/h_prior_*_cranfield.jsonl \
           results/echo/reading_*_tep.jsonl results/echo/reading_*_cranfield.jsonl results/echo/RUNLOG_reading.txt
git commit -m "reading test, TEP and Cranfield: Mac runs (not scored)"
```
Same rule: **no score, rerun or drop after looking.**

---

## 6. The conclusion test (only after `reports/conclusion_test_prereg.md` is agreed; about 1 h)
**What it tests:** whether the 3B's one-word check reads trend facts better when each RATE fact is written as a
conclusion. The request file is `reports/data/conclusion_requests_boiler.json`: 819 boiler requests from new dev
episodes, held out from set R and set H.

**What runs:**
- one-word checks only, in two forms: `per_case` (as before) and `conclusion`;
- the two 3B arms only;
- no list form and no original form.

**Get the code:** branch `conclusion-test` (from `fe-baseline`).
```
git fetch mine conclusion-test && git merge FETCH_HEAD
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_conclusion_rules.py tests/test_conclusion_set.py tests/test_reading_test.py
```

**Pilot (not scored):**
```
LIMIT=2 REQ=reports/data/conclusion_requests_boiler.json SUFFIX=_conc TESTS="per_case conclusion" OUT=/tmp/conc_pilot \
  bench/reading_test_runs.sh pilot ~/fieldmind-build/gguf/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
```
Expect `reading_per_case_pilot_conc.jsonl` and `reading_conclusion_pilot_conc.jsonl` in `/tmp/conc_pilot`, 6 rows
each, all `"status": "ok"`.

**Full run:**
```
G=~/fieldmind-build/gguf
REQ=reports/data/conclusion_requests_boiler.json SUFFIX=_conc TESTS="per_case conclusion" caffeinate -dimsu \
  bench/reading_test_runs.sh m1_q4_0 $G/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf \
                             m2_q8_0 $G/Llama-3.2-3B-Instruct-Q8_0-pure.gguf
```
- **Calls:** 2,727 per form, so 5,454 per arm.
- **Time (estimated, not timed):** set H's per-case step ran at about 0.3 s a call (6.9 and 7.5 min for 1,354 calls),
  so about 30 min per arm.
- **Use the same two files as the reading test.**

**Hand back:**
```
git add -f results/echo/reading_per_case_*_conc.jsonl results/echo/reading_conclusion_*_conc.jsonl results/echo/RUNLOG_reading.txt
git commit -m "conclusion test: Mac runs (not scored)"
```
Same rule: **no score, rerun or drop after looking.** Leave the server logs out.

---

## 7. H5 on two more models (only after Amendment A6 is agreed; about 1.5 h)
**What it tests:** whether 4-bit makes the one-word check say "yes" to wrong cases more often for Qwen 7B and Llama 8B,
as it does for Llama 3B. The rules are in `reports/reading_test_prereg.md`, Amendment A6.

**What runs:** one-word checks only (`per_case`), at 4-bit, for 2 models × 3 sets. The 8-bit side already exists.

**Get the code:**
```
git fetch origin fe-baseline && git merge FETCH_HEAD
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_reading_test.py     # expect all pass
G=~/fieldmind-build/gguf
shasum -a 256 $G/Qwen2.5-7B-Instruct-Q4_0-pure-embq8.gguf $G/Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf
# must print 723c8cf957d64cfae588ff0065fc5ead83b58d65f61d7fbe4b496f4fb6831c1e and cc8f3ba748a7722fb10bf7ef952c61c031a284d9317cec215ed1a6ba595ee4a6
```

**Run (TEP first, then set H, then Cranfield):**
```
G=~/fieldmind-build/gguf
ARMS=(m3_qwen25_7b_q4_0 $G/Qwen2.5-7B-Instruct-Q4_0-pure-embq8.gguf  m4_llama31_8b_q4_0 $G/Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf)
REQ=reports/data/reading_requests_tep.json SUFFIX=_tep TESTS=per_case caffeinate -dimsu bench/reading_test_runs.sh $ARMS
TESTS=per_case caffeinate -dimsu bench/reading_test_runs.sh $ARMS
REQ=reports/data/reading_requests_cranfield.json SUFFIX=_cranfield TESTS=per_case caffeinate -dimsu bench/reading_test_runs.sh $ARMS
```
- Use exactly these labels. Expect per arm: 1,466 rows (`_tep`), 1,354 (set H, no suffix), 304 (`_cranfield`), all
  `"status": "ok"`.

**Hand back:**
```
git add -f results/echo/reading_per_case_m3_qwen25_7b_q4_0*.jsonl results/echo/reading_per_case_m4_llama31_8b_q4_0*.jsonl results/echo/RUNLOG_reading.txt
git commit -m "H5 on two more models (A6): Mac runs, not scored"
```
Push and tell Shubham. **No score, rerun or drop after looking.** Scoring (Shubham's laptop), per model:
```
env -u PYTHONPATH .venv/bin/python bench/reading_test.py score h5 reports/data/reading_requests_tep.json \
  results/echo/reading_per_case_m3_qwen25_7b_q4_0_tep.jsonl results/echo/reading_per_case_m3_qwen25_7b_q8_0_tep.jsonl \
  --arms m3_qwen25_7b_q4_0,m3_qwen25_7b_q8_0 --bootstrap 2000
```

---

## 8. Amendment A9: the yes/no grammar with capital letters (about 2 h; fixed by commit, run now)
**Why:** the old grammar allowed only lowercase `yes` / `no`, which the model almost never wants (it answers "No").
`per_case_ci` also allows "Yes" / "No". **Same prompts, same files, only the grammar differs.**

```
git fetch origin fe-baseline && git merge FETCH_HEAD
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_reading_test.py     # expect 28 passed
G=~/fieldmind-build/gguf
L3=(m1_q4_0 $G/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf  m2_q8_0 $G/Llama-3.2-3B-Instruct-Q8_0-pure.gguf)
# step 1 (primary, about 20 min): Llama 3B on TEP
REQ=reports/data/reading_requests_tep.json SUFFIX=_tep TESTS=per_case_ci caffeinate -dimsu bench/reading_test_runs.sh $L3
# step 2 (about 20 min): Llama 3B on set H
TESTS=per_case_ci caffeinate -dimsu bench/reading_test_runs.sh $L3
# step 3 (about 90 min): Qwen 7B and Llama 8B on TEP
REQ=reports/data/reading_requests_tep.json SUFFIX=_tep TESTS=per_case_ci caffeinate -dimsu bench/reading_test_runs.sh \
  m3_qwen25_7b_q4_0 $G/Qwen2.5-7B-Instruct-Q4_0-pure-embq8.gguf  m3_qwen25_7b_q8_0 $G/Qwen2.5-7B-Instruct-Q8_0-pure.gguf \
  m4_llama31_8b_q4_0 $G/Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf  m4_llama31_8b_q8_0 $G/Meta-Llama-3.1-8B-Instruct-Q8_0-pure.gguf
```
Expect files `results/echo/reading_per_case_ci_<label>_tep.jsonl` (1,466 rows) and `reading_per_case_ci_<label>.jsonl`
(1,354 rows), all `"status": "ok"`.

**Hand back after each step** (so it can be scored as it lands):
```
git add -f results/echo/reading_per_case_ci_*.jsonl results/echo/RUNLOG_reading.txt
git commit -m "A9 per_case_ci: Mac runs, step <n> (not scored)" && git push origin bc-runs
```
**No score, rerun or drop after looking.**
