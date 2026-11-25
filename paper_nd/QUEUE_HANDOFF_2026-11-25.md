# Board queue handoff · 25 Nov 2026, IST

**SM8650 (S):** let G3 finish subject to its registered guards → S186 at the next safe slot → S188 wording replay → incomplete essential retries only → S163/S164 if spare. Score G3 against its registered overlap criterion; it has the same heat gate as G1. S156 already has six complete streams and a corrected reading. Do not repeat those arms just to replace the original scorer's `no reading`.

**SM8750 (G):** keep the v23 sequence S185 → G1b. G1 was stopped without a valid overlap reading; G1b controls overlap with paired dispatch. After those runs take S187 if S186 has a valid summary ready; otherwise take S178 r2 when its storage is ready and slot S187 at the next safe run boundary after its prerequisite. If the guard stays in the main text, put S184 ahead of S160/S161. Skip waiting indefinitely on S178 r2 storage; keep it queued behind the available higher-priority work. Reserve garbage recovery, CPU affinity and hot perplexity for spare slots.

At staging, this host saw neither QIDK in the ADB device list. G3's last local log entry is the start of H2_a at 21:08. No active script was changed, started or stopped. Board owners need to claim and publish the staged amendments before any counted calls, retire or hand off the previous supervisor at a run boundary, and confirm the board has no other NPU user.

## Running the staged experiments

Use the existing, manifest-verified `pin-hmxsel` package (2e37d47f6) and the allowlisted GGUF. Validate the exact arm list by running the commands without `--execute` first; dry-run does not contact ADB or create an output directory. Do not reuse a partial output folder; retain it and record the run disposition.

```sh
# S, once G3 and the old queue have handed off
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_queue_followups matched-context --run-id M9-S186 --serial ab8f6592 --out results/nd/m9_s186_sm8650 --execute
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_queue_followups gsm8k-tokens --run-id M9-S188 --serial ab8f6592 --out results/nd/m9_s188_sm8650 --execute

# G, after S185 and once the valid S186 summary is available locally
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_queue_followups matched-context --run-id M9-S187 --serial 1d9c8f40 --gen3-result results/nd/m9_s186_sm8650/summary.json --out results/nd/m9_s187_sm8750 --execute
```

## Storage rule for S178 r2

On the 8 Elite, check actual `/data` free space after S185 and keep the v23 gate of at least 4,000 MB. If space is short, make a targeted backup on the owner's host for only the finished model files approved in the v22 handoff. Record serial, exact absolute source path, size, and full SHA-256 in a manifest. Pull each entire file and compare its local hash with the board hash and the registered value. Only then may the owner evict that exact file. Keep raw run outputs, calibration assets, packages and all unrelated files in place. After S178 r2, restore each evicted file to its original path and re-hash it. If the experiment model also needs temporary removal before restoring, verify its recoverable copy first. If the backups, space check or restoration cannot be verified, leave the files as they are and run a different ready item.

Paper correction for the handoff: the historical GSM8K question 74 control that scored 10/10 used the 100 µs wait build at four global HVX threads (M9-S51). S188 compares stock against the HMX-only cap and has no result yet.
