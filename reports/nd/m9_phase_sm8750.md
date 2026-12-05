# nd module 9, amendment M9-51 (#48) / which phase of the HMX matmul holds the race? v79: report

## Status
DONE. Amendment M9-51 (`reports/nd/m9_cause_prereg.md`, fixed about 16:44 on 17 Nov, before any run; Shubham's yes
16:34 to phase isolation instead of another completion fence).
- **When:** 2026-11-17, 20:18–22:11 laptop time. **Board:** SM8750 `1d9c8f40`; builds DQ1 `0f8ae57e5`, AC1 `d0c7f9309`,
  OC1 `a02c5839c` (each one line on 99b95488c) and the pinned 99b95488c.
- **Reading: 3, "no single phase alone".** No variant met "removes it" in both passes. **OC1 (output copy on one thread)
  came closest, "partly":** among successful calls 0 / 20 and 1 / 20 prompts varying (share 1.000 / 0.957), **but it
  produced "@" garbage on 8 and 6 calls**, which the server returned as errors. DQ1 and AC1: "does not". Expected 1
  or 3: **3 met.**

Synthetic prompts (M9-21's 20 agent prompts). Data: `results/nd/m9_phase_sm8750/`.

## Results
Llama 3.2 3B Q4_0, NPU lane, default 6 threads, 20 prompts × 5 = 100 calls per arm, first 2 set aside. Validity:
`hwinfo` threads 6 and the arm's build in every lane log (8 / 8); both pinned arms vary (share 0.007, 0.005 < 0.95):
**informative.** Every failed call is "@" garbage: the server log shows `Unexpected empty grammar stack after accepting
piece: @ (31)` for each (no other errors).

| arm | single-threaded phase | share (ok calls) | prompts varying (ok calls) | odd calls | "@" garbage calls (prompts) | median call |
|---|---|---|---|---|---|---|
| D_a | none (pinned) | 0.007 | 20 | 59 | 0 | 2.36 s |
| DQ1_a | weight dequantization | 0.072 | 19 | 39 | 0 | 2.42 s |
| AC1_a | activation transfer | 0.008 | 20 | 53 | 1 (1) | 2.35 s |
| **OC1_a** | **output copy** | **1.000** | **0** | **0** | **8 (8)** | 2.33 s |
| **OC1_b** | **output copy** | **0.957** | **1** | **1** | **6 (6)** | 2.33 s |
| AC1_b | activation transfer | 0.081 | 19 | 48 | 7 (6) | 2.37 s |
| DQ1_b | weight dequantization | 0.179 | 17 | 39 | 0 | 2.43 s |
| D_b | none (pinned) | 0.005 | 20 | 53 | 2 (2) | 2.36 s |

The garbage calls come in runs of consecutive calls (OC1_a calls 21–22 and 83–88; OC1_b 49–53; AC1_b 28–33).

**Per variant (registered rule):** DQ1 share 0.072 / 0.179 → "does not"; AC1 0.008 / 0.081 → "does not"; OC1 1.000 /
0.957 with 0 / 1 prompts varying → **"partly"** (pass B below 0.99).

## Reading (as registered)
- Pinned arms vary in both passes: informative.
- No variant "removes it" → **reading 3, "no single phase alone"**. Expected 1 or 3: met.

## What it means, in plain words
1. **Making only the HMX output copy single-threaded removes almost all of the small run-to-run differences:** 59 and 53
   odd calls in the pinned arms against 0 and 1 with OC1. Dequantization and activation transfer on one thread change
   little (39–53 odd calls).
2. **But OC1 still produced "@" garbage**, 8 and 6 calls, more than the pinned build here (0 and 2). So the output
   copy's threading is the main lever for the small differences, but **garbage has another cause, or a second place
   where threads race**, that single-threading the copy does not remove (and may expose more often; not tested).
3. **OC1 costs no time** (2.33 s per call against 2.36 s pinned), unlike 3 threads everywhere (~7–10 % slower).
4. **For the mechanism:** together with M9-43 (the copy writes what VTCM holds when it is checked), this points at the
   timing between the HMX output and its multithreaded readers, not at wrong values written by the copy itself. Not
   proven: a timing change (one copy thread is slower) could also hide the race, as the probe and the wait did.

## Post hoc, labelled
- Counting a prompt with a garbage call as varying, OC1 has 8 and 7 varying prompts (of 20) against 20 and 20 for the
  pinned build.

## Verification
| step | result |
|---|---|
| ran it | 8 arms, 800 calls, 24 "@" garbage errors, no other failures; three packages pushed by sha256 (26 / 26 files each) and `--version` |
| self-tests | `bench.nd_probs` / `bench.nd_tune` unchanged (tests pass); the build commits checked in every lane log |
| independent re-derivation | prompts varying and odd calls recounted by comparing full JSON token records as strings (not `record_hash`): identical to the driver in all 8 arms (difference 0); garbage classified from the lane logs (2 error lines per garbage call, 0 other errors) |
| mutation check | not applicable (no new analysis code); the variants are the intervention |

## Disagreements recorded, not resolved
- **Expected OC1 to either remove it or not; it removed the small differences but not the garbage.** Not explained.
- **More garbage with OC1 (14) and AC1_b (7) than the pinned arms (2).** One run each; not tested.
- **Shubham's SM8650 twin (M9-S62, his run) so far:** DQ1_a 0.359, AC1_a 0.004 (his 20:44 note; not read).

## Blocked / needs a decision
- **Next step for the mechanism (G + S):** a build that makes the output copy single-threaded **and** checks the copied
  output for NaN / garbage at the copy (where the "@" comes from), or OC1 combined with 3 threads elsewhere, to see what
  is left. Either needs a new registration.
- Paper wording: "single-threading the HMX output copy removes the small differences at no cost but not the
  garbage" (G + S).

## What I could not verify
- Where the "@" garbage is created (NaN at which op); the eval-callback run (#49, M9-S61, next on this board) may show
  the first diverging layer.
- Whether OC1's garbage rate is really higher than pinned (small counts).
