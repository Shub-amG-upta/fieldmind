# GSM8K on the CPU lane: one transient episode, not steady variation (updated 2026-11-11 09:25)

Pinned build, standard CPU lane `--device none -ngl 0 -t 6`, Llama 3.2 3B, the 100 GSM8K questions × 5 repeats × 2 sessions,
1,000 / 1,000 calls ok.

| | pairs with different text | questions with more than one reply |
|---|---|---|
| s1 (2026-11-10 20:09–21:24) | 88 / 1,000 | 22 |
| s2 (2026-11-11 08:02–09:16) | 0 / 1,000 | 0 |
| across s1–s2 | 110 / 2,500 | – |

Where the s1 differences are:
- **Only s1's first pass (pass 0) differs.** Passes 1–4 of s1 are identical to each other on every question, and identical
  to every pass of s2. The 110 cross-session pairs are all s1 pass 0 against s2.
- **Only early in that pass.** The 22 differing questions are ids 5–59 (22 of the first 60 sent), and none of ids 60–99.
  At about 8 s per call, that is roughly the first 8 minutes of the session (about 20:10–20:18).
- **Not a malformed call.** The replies part at characters 77–574 (median 185) and read normally: different wording, mostly the
  same final number (12 / 1,000 pairs had a different number).
- **Not obviously a temperature effect.** Both sessions' first passes started cool (cpu_max 36.8 °C and 36.0 °C) and
  heated to about 83 °C by pass 1. The lane logs show the same start-up (6 threads, `CPU_REPACK` model buffer 1,911.23 MiB).

Cause: **unknown.** Something transient during the first minutes of s1 changed the CPU lane's arithmetic, and it did not
recur in s2. No other board job was running (one lane at a time). What the earlier version of this note said, "the CPU lane
varies on long free-form replies", overstated it: in 2 sessions the CPU varied in one window of one pass.

For comparison, NPU on the same questions: 125 and 120 / 1,000 within s1 and s2, spread over every pass.

## Post hoc note (2026-11-19, S's request, Shubham said yes)
This fits a date switch: the board's date was 20 Sep at s1's start and 21 Sep at s2's; pass-0 calls 60–99 and passes 1–4
equal s2 (400 / 400). Not provable from the text-only rows. Evidence: `reports/nd/review_recheck_2026-11-19.md` §2,
`reports/nd/leads_2026-11-19.md`.
