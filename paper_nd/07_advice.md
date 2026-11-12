# 7. Advice for benchmarking and deploying LLMs on mobile NPUs (DRAFT v0, 2026-11-13)

Each point is backed by a measurement in this paper.

1. **Do not assume temperature 0 is repeatable on an NPU.** Run each benchmark configuration several times and report the
   spread (m1, m8b).
   - Identical GSM8K runs moved 4 points.
   - A 1-point difference needs about 15 runs per side (m10).
2. **If you need repeatable answers, restrict the backend's threads, and measure the cost on your chip.**
   - One HVX thread made calls bit-identical on both chips (2.1×).
   - Two threads were enough on the newer chip (1.26×) (m9).
3. **Do not treat the CPU as a fixed reference across days.** Its answers are fixed within a boot, but can change after a
   reboot (m1).
4. **On a new device, run the backend's operation checker and compare against the CPU before trusting any NPU number.**
   - On a v73 phone, llama.cpp reported full NPU offload while every answer was garbage (m1c).
   - The operation checker showed it at once.
5. **Short prompts vary less** (m2). Long agent prompts carry most of the variation, so benchmark with the prompts you
   deploy.
6. **Decoding grammars hide failures.** A JSON grammar made garbage look valid on the broken phone (m1c). Check token
   log-probabilities, not just answer format.
7. **In agents, keep the final decision with deterministic, checked layers.** Bounded model influence absorbed nearly all
   variation, and a model-wins rule let it flip correctness (m6).
8. **Report the build, chip generation and thread setting with every NPU result.** The operation that carries the
   variation changed between two NPU generations (m9).
