# nd module 9 / the 1-thread "call 14" difference on the SM8650: post-hoc analysis (not registered)

## Status
DONE (post hoc, existing data only, no board time; Shubham 17 Nov: "yes"). Asked by the audit (`audit_17nov.md`): at
1 thread on the SM8650, the first call of agent prompt 14 differs from that prompt's later calls in three separate
1-thread arms (M9-S44 T_a, T_b; M9-S55 T1). Is it run-to-run variation, and what explains it?

## What is established
| check | result |
|---|---|
| is the odd record itself repeatable? | **yes: call 14's token record is bit-identical across the three arms** (two sessions on 16–17 Nov, one on 17 Nov) |
| are the later calls of prompt 14 repeatable? | yes: identical to each other in every arm |
| where does it differ? | from **generated token 18** (of 42) onwards; 24 of 42 positions differ |
| how much? | the chosen token is the same at every position (reply text identical); log-probabilities differ by at most 0.04 over the top-20; the top-20 token set is the same |
| other prompts | no other call differs in these arms (odd calls with nothing set aside: only call 14) |

**So it is not run-to-run variation.** Within a session, prompt 14's first call takes one deterministic path and every later
call another; both are repeatable across sessions. A claim "1 thread is repeatable" stays true run to run; the caveat is a
deterministic first-call difference for this prompt.

## Hypotheses checked against the data (none holds)
1. **"Prompt 14 is the first prompt longer than all before it"** (prompt tokens with the pinned tokenizer, chat template
   included: 721, 732, 725, 736, 670, 664, 712, 731, 679, 737, 705, 724, 629, 721, **772**, …, 814): prompts 1, 3, 9 and 18
   also set a new maximum and do not differ. Not it.
2. **"The first prompt above 768 tokens (3 × 256)"**: M9-S57's 1-thread length pass LA crosses 768 tokens with new
   lengths (1,000 to 2,500) and has 0 first-occurrence-only cells. Not supported.
3. **"The first call that passes the session's longest context so far reads KV-cache cells never written"**: call 14
   passes the previous maximum (776 tokens) at generated token 4, but the difference starts at token 18 (790 tokens);
   calls 1, 3 and 18 also pass new maxima without any difference. Not it.

## What is left open
- The cause. Two things fit the data but are **not tested**: a state left by earlier calls of the session that the later
  calls of prompt 14 see and the first call does not (prompt 14's own first call writes something its later calls read),
  or a buffer reused across calls. Testing would need a registered run (e.g. prompt 14 asked first in a fresh session).
- Whether it occurs at other thread counts (at the default it would be hidden by the run-to-run variation).

## For the paper
State 1 thread on the SM8650 as "repeatable run to run; one prompt shows a deterministic difference between its first and
later calls within a session (reply text unchanged)". Do not count it as run-to-run variation, and do not explain it.

## Verification
| step | result |
|---|---|
| ran it | read from the three arms' rows; prompt token counts from the pinned build's server on the laptop (same model file) |
| independent re-derivation | the odd call located by `odd_calls` with nothing set aside, and separately by comparing JSON token records of call 14 with each later call of prompt 14 |
