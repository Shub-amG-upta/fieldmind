# 7 Advice for benchmarking and deploying LLMs on phone NPUs (DRAFT v1, S, 2026-11-22; replaces v0 of 13 Nov)

1. **Test repeatability before trusting a number.** Run every prompt at least twice in the same session and compare the
   token record, not only the text (one record difference in six to seven reaches the text, and the text changes more with
   longer answers). Our stress protocol (12 long prompts, 300 calls back to back) and the one-command phone checker do this.
2. **On llama.cpp's Hexagon backend, cap the threads that touch HMX.** HMX matrix multiplies on one thread fix all three chips at
   1.06–1.10× (short prompts); fewer HVX threads overall also work (v75: 1; v79: 3) at a higher cost on v75. A delay before the
   output copy is not a fix on v79 and not on long prompts on v75.
3. **Serve one request at a time on the NPU.** Two parallel slots vary even with the fix (v79). [PENDING M9-S124: whether two
   separate NPU processes are also unsafe; LiteRT varied only with two processes, M9-S117 / S119.]
4. **Pin anything the template takes from the device.** The chat template's date line changes about one reply in five when the
   board clock rolls over; render prompts with a fixed date or pass `date_string`.
5. **Watch the chip temperature and leave cooling gaps.** Heat raises the change rate (×2 odds per 13 °C on the 8 Elite; above
   ~60 °C on the 8 Gen 3's partly fixed build; Genie above ~85 °C). Restarting the server does not help; cooling does (−65 %).
6. **Report benchmark spread, not one pass.** Identical GSM8K passes on the 8 Elite's default range from 13 % to 63 %; one pass can
   be off by ±0.2. Averaged metrics such as perplexity do not reveal the variation.
7. **If the fix is not available, re-ask the risky replies.** The top-1 / top-2 margins of one run predict which replies are
   likely to change: re-asking the 20 % riskiest catches 70–82 % of changes on the 8 Gen 3 (post hoc) [PENDING M9-S126: the
   registered check]. It does not help against garbage runs, which arrive in bursts (the next call is garbage 74–89 % of the
   time), so a retry is likely to fail again; whether a server restart breaks the burst is [PENDING M9-S129].
8. **Let checked, deterministic layers own the decision.** In the agent, a gate and a bounded merge rule absorb most changed
   replies; a model-wins rule doubles the changes and lets them flip correctness (§6).
