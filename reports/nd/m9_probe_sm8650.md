# M9-S47 (#22): what the wrong values are on v75 — tile probe, twin of M9-43 (SM8650) — report

## Status
DONE. Amendment M9-S47 (`reports/nd/m9_cause_prereg.md`, fixed by commit before any run). Ran 2026-11-17 22:07–23:44
(laptop time). **Reading 5, "mixed"**, as expected; the same reading as M9-43 on the SM8750.

## Result
SM8650 `ab8f6592`, Llama 3.2 3B Q4_0, the 20 agent prompts; G's probe build `pin-probe` (`5b0004f4b`: the threaded HVX
copy of HMX output is re-done single-threaded per VTCM chunk and compared) and positive control `pin-probectl`
(`797fa6e27`: one flipped bit per chunk), pushed by sha256 and `--version`.

| arm | build, threads | chunks checked | chunks / elements differing | share bit-identical | prompts varying | median call |
|---|---|---|---|---|---|---|
| CTL | control, 4 | 158,762 | **158,762 / 158,762** (every chunk, as planted) | – | – | – |
| P4_a | probe, 4 | 793,810 | **0 / 0** | 0.979 | 1 (prompt 18) | 10.9 s |
| P1 | probe, 1 | 793,810 | 0 / 0 | 1.000 | 0 | 14.0 s |
| P4_b | probe, 4 | 793,810 | **0 / 0** | 0.979 | 1 (prompt 18) | 10.9 s |

- **Validity:** CTL counted every checked chunk (the probe sees a wrong copy when there is one); P1 (the negative
  control) 0 differing elements and share 1.000, as expected.
- **Reading:** 0 differing elements in both P4 arms, with the share 0.979 in both: not "faithful" (needs share < 0.95),
  not "the probe hides it" (needs ≥ 0.99): **5 "mixed"**.

## In plain words
The threaded output copy never writes anything different from what VTCM holds (0 of 1.59 million checked chunks), on v75
as on v79. But with the probe in place the run also becomes almost repeatable (1 prompt of 20 still varies, against 20 of
20 normally), because the probe slows each call about 3.5× (10.9 s against 3.0–3.1 s in M9-S62). So the race is a timing
race that a slower copy nearly closes, and the wrong values are already in VTCM before the copy reads them, or are made
elsewhere. Together with M9-S62 (no single phase alone): the copy is faithful, single-threading it only trims the
variation, and slowing the whole call nearly removes it.

## Verification
| step | result |
|---|---|
| ran the module | driver's `nd-probe-total` lines and `bench.nd_probs analyse` per arm |
| independent re-derivation | prompts varying recounted from the raw rows with separate code: 1 / 0 / 1 (prompt 18 in both P4 arms), equal to the driver |
| controls | CTL 158,762 / 158,762 flagged; P1 0 differing, share 1.000 |

## Disagreements recorded, not resolved
- M9-43 (v79) read "mixed" differently: P6_a share 1.000, P6_b 0.011 (identical for 80 calls, then a whole pass shifted).
  Here both passes read 0.979 with the same single prompt varying. Not explained.

## What I could not verify
- Whether values are wrong in VTCM before the copy (the probe sees only the copy); one model, 20 prompts.
