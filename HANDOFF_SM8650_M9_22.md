# Handoff for Shubham: the SM8650 runs (M9-22, then the M9-13 resume)

From Gagan, 2026-11-14. Branch `nd-paper`.

**What it is:**
- **M9-22,** the wait test on the SM8650 (v75): about 2 h.
- **Then the 7 pending M9-13 arms** (current llama.cpp master on v75): about 1 h 45 min.

Both are already pre-registered in `reports/nd/m9_cause_prereg.md` (M9-22, M9-13). **Don't change any setting.**

## 1. Why (in short)
- **On the SM8750 we found the cause of run-to-run variation:** the HVX threads that copy the HMX matrix unit's output
  start reading before HMX has finished storing it.
- **The evidence:** a 100 µs wait before that copy gives 100% bit-identical results in 2 of 2 arms, 0 reply pairs
  differing, and no "@" garbage. Splitting the copy differently changes nothing (0.2%); the pinned build gives 2.2%.
  Report: `reports/nd/m9_wait_row_sm8750.md`.
- **M9-22 asks whether the same holds on the older chip (v75).** There, most of the variation came from fused attention,
  which the wait does not cover, so the arms run with fused attention on and off.

## 2. Get the code
```
git fetch origin nd-paper
git worktree add ../fieldmind-nd origin/nd-paper      # or check out nd-paper in a clean clone
cd ../fieldmind-nd
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # if this worktree has no .venv yet
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_nd_board_knobs.py    # expect 21 passed
```

## 3. Get the W build (commit f7a381369 = pinned 99b95488c plus a 1-line wait)
**Option A, Gagan's package (recommended).** Gagan sends `pin-swait-f7a381369-pkg.tar.gz` (44 MB) by AirDrop or USB.
```
mkdir -p ~/nd-m3-build/pin-swait/pkg && cd ~/nd-m3-build/pin-swait/pkg
shasum -a 256 ~/Downloads/pin-swait-f7a381369-pkg.tar.gz
#   must print b2ea934df73f48ca1cfcfd943d6604b7d02bef31670fa8185d2ad90c80859812
tar -xzf ~/Downloads/pin-swait-f7a381369-pkg.tar.gz
cd llama.cpp && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | diff - <path to fieldmind-nd>/results/nd/m9_wait_sm8650/W_package_files.sha256 && echo "26 files OK"
```

**Option B, build it yourself** (Docker, about 25 min):
```
git clone https://github.com/ggml-org/llama.cpp ~/nd-m3-build/llama.cpp     # if not there
cd <fieldmind-nd> && git -C ~/nd-m3-build/llama.cpp fetch origin 99b95488cac0f00ce3f05af113a8c1e287753f87
mkdir -p ~/nd-m3-build/pin-swait && git clone -q ~/nd-m3-build/llama.cpp ~/nd-m3-build/pin-swait/src
git -C ~/nd-m3-build/pin-swait/src checkout -b w 99b95488cac0f00ce3f05af113a8c1e287753f87
git -C ~/nd-m3-build/pin-swait/src am <fieldmind-nd>/results/nd/m9_wait_row_sm8750/patch_W_f7a381369.diff
zsh bench/nd_build_m3.sh $(git -C ~/nd-m3-build/pin-swait/src rev-parse HEAD) pin-swait
```
Your commit hash will differ from f7a381369, because the author and time differ. **So use Option A,** or tell Gagan the new
hash: the driver checks `--version` against f7a381369.

## 4. Connect the SM8650 and check it
```
export ANDROID_SERIAL=ab8f6592
adb shell getprop ro.soc.model                     # must print SM8650
adb shell pidof llama-server || echo free          # must print free
adb shell df -k /data | tail -1                    # the driver needs about 230 MB free; it stops (never deletes) if not
adb shell ls /data/local/tmp/llm/nd_m3/            # master-adde94c must be there for M9-13
```
The pinned package (`/data/local/tmp/llm/llama.cpp`) and the Llama 3B file are already on the board. `bench.board`
checks the model's sha256 at every start.

## 5. Run (from the `fieldmind-nd` root, the laptop on its charger)
```
nohup caffeinate -dimsu zsh results/nd/run_m9_22.sh > results/nd/m9_22.out 2>&1 < /dev/null &
# when results/nd/m9_wait_sm8650/m9.log ends with "M9-22 done":
nohup caffeinate -dimsu zsh results/nd/run_m9_13_resume.sh > results/nd/m9_13_resume.out 2>&1 < /dev/null &
```
- **Logs:** `results/nd/m9_wait_sm8650/m9.log` and `results/nd/m9_master_sm8650/m9.log`.
- **Each arm** takes about 15 min (10 min cooling, 20 prompts × 5 calls).
- **Order:** M9-22 runs W, Bf, B0, Wf, Wf, B0, Bf, W. Then M9-13 runs the 7 arms not yet done (arm A at the default is
  already done and is skipped).
- **If a driver stops:** read the last lines of its `m9.log`. Both drivers resume: rerunning one skips the arms already
  done. **Don't delete or edit any result file.**
- **Board files:** don't delete anything on the board without asking Gagan.

## 6. Hand back (no scoring, no reruns after looking)
```
git checkout -b sm8650-m9-22         # in fieldmind-nd
git add -f results/nd/m9_wait_sm8650/ results/nd/m9_master_sm8650/ results/nd/m9_22.out results/nd/m9_13_resume.out
git commit -m "SM8650: M9-22 wait test and M9-13 resume, raw results (not read)"
git push origin sm8650-m9-22
```
Then tell Gagan. The readings (the rules in M9-22 and M9-13) are applied on Gagan's side.

## 7. What each arm is
| arm | build | flags | what it tests |
|---|---|---|---|
| W | wait (f7a381369) | default (fused attention on) | does the wait remove v75's variation? |
| Wf | wait | `-fa off` | the matrix-multiply part alone, with the wait |
| B0 | pinned (99b95488c) | default | control |
| Bf | pinned | `-fa off` | control for Wf |

**The expected pattern, if v75 behaves like v79:** Wf repeatable, Bf not quite, and W still varying (fused attention is not
covered by the wait).
