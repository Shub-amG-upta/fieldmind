# nd module 9, amendment M9-42 / the wait sweep between 30 and 100 µs, v79: report

## Status
DONE. Amendment M9-42 (`reports/nd/m9_cause_prereg.md`, committed 16:12 on 16 Nov, before any run).
- **When:** 2026-11-16, 16:12–18:58 laptop time. **Board:** SM8750 `1d9c8f40`, builds on 99b95488c, 6 HVX threads.
- **Reading: 3, "gradual or other".** No clean split in either pass: the number of prompts varying falls with the wait,
  and both passes have arms with 2–9 prompts varying (W80 8 / 8; B_W100 3). Expected 1 (a sharp threshold at 50 or
  60 µs): **not met.**

Synthetic prompts (M9-21's 20 agent prompts). Data: `results/nd/m9_sweep2_sm8750/`.

## Results
Llama 3.2 3B Q4_0, 20 prompts × 5 per arm, first 2 calls set aside. Every lane log reads `hwinfo: threads 6, hvx 6, hmx 1`
and the arm's build commit (12 / 12).

| wait | arm | prompts varying (of 20) | odd calls | bit-identical share | reply pairs differing | median call | chip °C |
|---|---|---|---|---|---|---|---|
| 30 µs | A_W30 † | 14 | 18 | 0.293 | 2 / 56 | 2.27 s | 34.6 → 84.6 |
| 40 µs | A_W40 | 17 | 36 | 0.165 | 8 / 200 | 2.40 s | 36.1 → 85.3 |
| 50 µs | A_W50 | 16 | 22 | 0.256 | 12 / 200 | 2.44 s | 36.5 → 84.6 |
| 60 µs | A_W60 | 10 | 14 | 0.513 | 0 / 200 | 2.48 s | 34.9 → 84.1 |
| 80 µs | A_W80 | 8 | 11 | 0.604 | 0 / 200 | 2.60 s | 34.6 → 84.5 |
| 100 µs | A_W100 | **0** | 0 | **1.000** | 0 / 200 | 2.75 s | 35.3 → 84.2 |
| 100 µs | B_W100 | **3** | 3 | 0.850 | 0 / 200 | 2.74 s | 33.8 → 83.8 |
| 80 µs | B_W80 | 8 | 8 | 0.595 | 4 / 200 | 2.57 s | 34.6 → 83.8 |
| 60 µs | B_W60 | 11 | 15 | 0.452 | 0 / 200 | 2.48 s | 34.2 → 84.2 |
| 50 µs | B_W50 | 15 | 19 | 0.323 | 8 / 200 | 2.43 s | 34.2 → 85.3 |
| 40 µs | B_W40 | 17 | 35 | 0.171 | 4 / 200 | 2.37 s | 34.2 → 84.2 |
| 30 µs | B_W30 | 17 | 40 | 0.151 | 16 / 200 | 2.35 s | 33.4 → 85.3 |

No failed calls and no "@" garbage in any arm.

† **A_W30 has 58 of 100 calls**, lost through G's error (a commit of the file while the arm ran, then a `pull --autostash`;
TASKS 16:19). All 20 prompts have at least 2 calls. Its class ("not repeatable", ≥ 10) cannot change with more calls,
because prompts varying can only grow; its share and odd calls are on 58 calls.

**Classes (registered: repeatable ≤ 1 prompt varying, not repeatable ≥ 10):**

| wait | 30 | 40 | 50 | 60 | 80 | 100 |
|---|---|---|---|---|---|---|
| pass A | not | not | not | not | **between (8)** | repeatable |
| pass B | not | not | not | not | **between (8)** | **between (3)** |

## Reading (as registered)
- **Not reading 1 or 2:** W80 falls between the classes in both passes, and B_W100 does too, so neither pass splits
  cleanly at one wait.
- **Reading 3, "gradual or other"**, described, not interpreted further: prompts varying, pass A / pass B:
  30 µs 14 / 17, 40 µs 17 / 17, 50 µs 16 / 15, 60 µs 10 / 11, 80 µs 8 / 8, 100 µs 0 / 3. The two passes agree within
  three prompts at every wait.
- **Expected:** 1, with w\* at 50 or 60. Not met.

## What it means, in plain words
1. **There is no single wait at which the fault switches off.** Between 30 and 50 µs nearly every prompt still varies;
   from 60 µs the count falls, and it reaches zero only at 100 µs, and then not in both passes.
2. **The two passes agree closely**, so the curve is a property of the setup, not noise between sessions.
3. **The 100 µs wait is not a guaranteed fix on this chip.** In pass B, 3 of 98 calls differed (3 prompts, one odd call
   each). M9-21's W100 B had 1 prompt varying, M9-25 had 0 of 108 "@" and M9-34 W arms were repeatable; across our runs
   the 100 µs wait leaves a low but nonzero rate. Fewer threads (3 on this chip) has shown no difference in 800+ calls
   per model (M9-39, M9-41).
4. **What this says about the mechanism (registered as "described, not interpreted"):** none is claimed. The registered
   note holds: a threshold would have bounded how long HMX output keeps changing; a gradual curve does not give that
   bound. M9-43 (the tile-level probe) looks at the wrong values directly.

## Post hoc, labelled
- **Cost of the wait:** median call rises from 2.35 s (W30 B) to 2.75 s (W100); 100 µs costs about 1.17× of W30,
  close to M9-34's 1.21× of the pinned build.
- **Odd calls fall with the wait** (pass B 40, 35, 19, 15, 8, 3); chosen after the fact, same picture as prompts varying.

## Verification
| step | result |
|---|---|
| ran it | 12 arms, 1,158 calls (42 lost in A_W30), 0 failed; all builds pushed by sha256 and `--version` |
| self-tests | `bench.nd_probs` and `bench.nd_tune` unchanged (`tests/test_nd_tune.py` 11 pass at `de1289f`) |
| independent re-derivation | prompts varying recounted by comparing the full JSON token records as strings (scratchpad script), not `record_hash`: 14, 17, 16, 10, 8, 0, 3, 8, 11, 15, 17, 17, identical to the driver's counts for all 12 arms (difference 0) |
| mutation check | not applicable (no new analysis code) |

## Disagreements recorded, not resolved
- **Expected a sharp threshold; got a gradual fall.** Recorded; not re-read.
- **W100: repeatable in pass A, 3 prompts varying in pass B.** M9-21 W100: 0 / 1. Both kept as measured.
- **W30 here (0.293 / 0.151) against M9-21's W30 (0.154 / 0.124):** A_W30 is on 58 calls; B is close to M9-21. Not explained.

## Blocked / needs a decision
- **For the paper:** the 100 µs wait should be described as reducing the variation to a low rate on the SM8750, not as
  removing it; the thread setting is the fix that held. G and S decide the wording.

## What I could not verify
- Whether the B_W100 odd calls come from the same race or something else (one call each; the probe may tell).
- The shape between 80 and 100 µs and above 100 µs (not run).
- Heat as a factor: every arm ends at 84–85 °C; per-call temperature was not analysed.
