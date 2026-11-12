# 5. Why the answers change (DRAFT v0, 2026-11-13; numbers trace to `reports/nd/`)

## 5.1 Tiny differences, decisive only at near-ties (m4)
We record the log-probability of every chosen token, together with its 20 strongest alternatives.

- **Size of the difference:** at positions where every repeated call has produced the same text so far, the chosen
  token's log-probability differs between calls by a median of about 0.01 nats, on 99.8% of positions. This is the
  "jitter".
- **Where answers split:** the first differing token is where the two leading candidates were within a median of
  0.024 nats. At an ordinary position the gap is 2.08.
- **Effect on answers:** a 0.01-nat wobble flips the answer only where the model was almost undecided. Answers therefore
  diverge rarely, but whenever such a near-tie occurs.
- **A second, rarer effect:** 1.0–1.4% of NPU calls are far off (first tokens at about −14 nats). Their cause is not
  established. They resemble the constant failure of a v73 phone (Section 6), but that link is not tested.

## 5.2 What drives the jitter (m2)
We changed one factor at a time, with a pre-registered rule: a factor "moves" the jitter if the change exceeds both twice
the night's drift and 20%.

| factor | finding |
|---|---|
| decoding grammar | **no effect** on the jitter. It changes how often a wobble flips a reply, not the wobble itself |
| 8-bit instead of 4-bit weights | **no effect** |
| chip temperature | **no effect**, on a weak test |
| prompt length and content | **the driver** |

- **Short prompts:** short GSM8K prompts make 62% of positions bit-identical, against 0.25% for the agent's prompts.
- **Padding:** padding the same short prompts to agent length brings much of the jitter back (3% bit-identical).

## 5.3 Where it comes from: threads sharing the matrix unit (m9)
Holding the model, prompts and number formats fixed, we changed one llama.cpp Hexagon setting at a time (20 agent prompts ×
5 calls).

| setting | Snapdragon 8 Gen 3 (v75, 4 HVX threads) | Snapdragon 8 Elite (v79, 6 HVX threads) |
|---|---|---|
| default | 0.2% bit-identical | 0.2% |
| **one HVX thread** | **100%**, 2.1× latency | **100%**, 2.1× |
| two HVX threads | not run | **100%**, 1.26× |
| matrix multiply on vector units instead of HMX | not run | 100%, 5.4× |
| HMX disabled | 97%, 7.5× | 100%, 6.7× |
| fused attention disabled | 94%, 1.6× | 5.7%, no effect |
| fused attention on vector units instead of HMX | 89.5%, 2.7× | 11.7%, no effect |

**Three conclusions:**
1. **It is not precision.** The arithmetic formats are unchanged in every row, yet one thread makes every call identical.
2. **The common factor is multithreaded work on the single HMX unit.** Removing either the threads or HMX removes the
   variation on both chips.
3. **The operation that carries it depends on the generation:** fused attention on v75, matrix multiplication on v79.

**Prior work:** a kernel-level report of nondeterministic HMX fused attention on v75 exists (llama.cpp #26759, partly
traced to a queue race). The ordering fix that followed (#27042) is in our build. Our results show that answers still vary
after it, and that on v79 the effect sits elsewhere.

**Open:**
- **The mechanism:** a varying order of partial results across threads, or a race on shared on-chip memory. Not yet
  distinguished.
- **Chip temperature:** in m9 it was not matched between arms.
- **Model:** the replication on a second model (Qwen3) is running.

## 5.4 Upstream fixes and the CPU (m3, m1, m4)
- **Upstream fix:** llama.cpp's fix for a copy-kernel race (#30067) leaves Llama's variation unchanged (18.4%, 19.5%,
  18.7% of pairs) and halves Qwen3's (11.3% to 5.3%).
- **The CPU lane:**
  - bit-identical within a boot;
  - after a reboot, 25 of 100 prompts gave a different, equally stable answer, and a third boot returned to the first
    set;
  - its log-probabilities shift by about 0.004 nats between boots, enough to flip near-ties.
- **So the CPU is not a safe reference across days.**

---
**To do before final:**
- add the Qwen3 and 100-prompt results (M9-2, M9-3);
- Figure 1 (near-tie gaps);
- cite #26759, #27042, #30067 and Yuan et al. / Thinking Machines for the GPU mechanism.
