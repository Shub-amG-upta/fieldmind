# 7 Advice for benchmarking and deploying LLMs on phone NPUs (DRAFT v1.1, S, 2026-11-22: M9-S119–S129 results in)

1. **Test repeatability before trusting a number.** Run every prompt at least twice in the same session and compare the
   token record, not only the text (one record difference in six to seven reaches the text, and the text changes more with
   longer answers). Our stress protocol (12 long prompts, 300 calls back to back) and the one-command phone checker do this.
2. **On llama.cpp's Hexagon backend, cap the threads that touch HMX.** HMX matrix multiplies on one thread fix all three chips at
   1.06–1.10× (short prompts) and, unlike the other fixes, return the model's own race-free answer bit for bit; fewer HVX threads overall also work (v75: 1; v79: 3) at a higher cost on v75. A delay before the
   output copy is not a fix on v79 and not on long prompts on v75.
3. **Serve one request at a time per server, and expect other NPU users.** Two parallel slots in one llama.cpp server vary even
   with the fix (v79); two separate servers with the fix stay exact (M9-S124). On LiteRT a second process is the trigger
   (M9-S119), and the app cannot detect or prevent it, so a LiteRT deployment that needs repeatable answers must own the NPU.
4. **Pin anything the template takes from the device.** The chat template's date line changes about one reply in five when the
   board clock rolls over; render prompts with a fixed date or pass `date_string`.
5. **Watch the chip temperature and leave cooling gaps.** Heat raises the change rate causally on the 8 Elite (randomised, M9-S125;
   ×2 odds per 13 °C), above ~60 °C on the 8 Gen 3's partly fixed build, and for Genie (holding calls below 80 °C cuts its
   changes 5×, M9-S121). Cooling helps (−65 %); restarting does not lower the rate.
6. **Report benchmark spread, not one pass.** Identical GSM8K passes on the 8 Elite's default range from 13 % to 63 %; one pass can
   be off by ±0.2. Averaged metrics such as perplexity do not reveal the variation.
7. **If the fix is not available, re-ask the risky replies and restart after garbage.** The top-1 / top-2 margins of one run
   point at the replies likely to change: re-asking the riskiest 20 % caught 42 % and 91 % of changes on the 8 Gen 3 in the
   registered forward test (M9-S126), but only 25–35 % on the 8 Elite, where garbage runs dominate. Garbage arrives in bursts
   (the next call is garbage 74–89 % of the time), so a plain retry usually fails again; **restarting the server after a garbage
   reply cut the garbage rate from 0.255 to 0.030** (M9-S129, 8 Elite).
8. **Let checked, deterministic layers own the decision.** In the agent, a gate and a bounded merge rule absorb most changed
   replies; a model-wins rule doubles the changes and lets them flip correctness (§6).
