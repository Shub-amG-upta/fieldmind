# Board queue handoff · 25 Nov 2026, IST

**SM8650 (S):** let G3 finish subject to its registered guards → S186 at the next safe slot → S188 wording replay → incomplete essential retries only → S163/S164 if spare. Score G3 against its registered overlap criterion; it has the same heat gate as G1. S156 already has six complete streams and a corrected reading. Do not repeat those arms just to replace the original scorer's `no reading`.

**SM8750 (G):** keep the v23 sequence S185 → G1b. G1 was stopped without a valid overlap reading; G1b controls overlap with paired dispatch. Then take the first ready of **S189** (rewrite package ready) or **S187** (valid S186 summary ready). Run S178 r2 when storage is ready, without waiting indefinitely for either new run. If the guard stays in the main text, put S184 ahead of S160/S161. Reserve garbage recovery, CPU affinity and hot perplexity for spare slots.

**Retail Snapdragon (G):** ST-1r retry after physical-phone preflight. This can run alongside the board studies; MediaTek stays on hold until it arrives.

At staging, this host saw neither QIDK in the ADB device list. G3's last local log entry is the start of H2_a at 21:08. No active script was changed, started or stopped. Board owners need to claim and publish the staged amendments before any counted calls, retire or hand off the previous supervisor at a run boundary, and confirm the board has no other NPU user.

## Running the staged experiments

**Concurrency priority, 26 Nov:** S186 goes first at the next free Gen 3 slot. On Elite v24, finish S178 r2 and any necessary restore, then insert S187 at the next safe boundary if S186 is valid. Keep other ready work moving until that summary is available. The launcher refuses to start while the previous board queue supervisor is running; an owner must hand off the slot and claim it in TASKS §1. No launcher stops the old queue.

**F16 retry, 26 Nov (M9-S185 r2, G):** After S178 r2 and the model restore, give ready S187/S189 priority, then run S185 r2 before S184 and the fillers. Take S185 r2 if neither higher-priority task is ready. Claim the run under TASKS §1 and hand off the current supervisor at a run boundary. Run `zsh results/nd/run_m9_s185_retry.sh` to preview and add `--execute` when SM8750 is free. The launcher starts with a 55 °C post-load baseline and restarts once at 60 °C if a loaded baseline arm is too warm. Attempts go into separate directories and are scored separately. Keep the original S185 as invalid and F16 under heat unresolved pending a valid r2 reading.

Use the existing, manifest-verified `pin-hmxsel` package (2e37d47f6) and the allowlisted GGUF. Validate the exact arm list by running the commands without `--execute` first; dry-run does not contact ADB or create an output directory. Do not reuse a partial output folder; retain it and record the run disposition.

```sh
# S, once G3 and the old queue have handed off
zsh results/nd/run_concurrency_next.sh sm8650 --execute
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_queue_followups gsm8k-tokens --run-id M9-S188 --serial ab8f6592 --out results/nd/m9_s188_sm8650 --execute

# G, at the next safe v24 boundary with a valid S186 summary locally
zsh results/nd/run_concurrency_next.sh sm8750 --execute
```

## G: S189 upstream rewrite screen

1. Fetch the Hexagon rewrite PR head in the upstream llama.cpp build clone and freeze its full SHA. Build it under a new label (`rewrite-<first9>`) with `bench/nd_build_m3.sh <full-sha> <label>`, using the toolchain documented at that SHA. Record the image digest and package manifest. Verify the package, then stage it at `/data/local/tmp/llm/nd_m3/rewrite-<first9>` on **SM8750** without replacing the paper pin.
2. Claim the run under TASKS §1 and commit a note in the registration that includes the literal line `M9-S189 rewrite commit: <full-40-digit-sha>`. Run the command without `--execute` to check the order, then with it at the next safe Elite slot after S185/G1b. A failed pin control or invalid offload is inconclusive.

```sh
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_rewrite_screen \
  --rewrite-sha <full-40-digit-sha> --out results/nd/m9_s189_sm8750 --execute
```

## G: ST-1r retail Snapdragon retry

1. Confirm your phone's exact model, SoC, firmware and ADB serial. If it differs from the existing ST-1r notes, record a device-specific amendment before counted calls. Use a dedicated test phone with no other llama-server active; the legacy runner stops that service on the selected device between arms. Keep the board on its own serial and forward.
2. Verify the pin-hmxcap binary, compatible HTP library and full GGUF hash after staging into the phone's `/data/local/tmp/nd`. Confirm storage, a stable connection, readable thermals and all-layer HTP0 offload in a smoke call. Use the strongest model already covered by the chosen device registration. A different model or context requires a note before counted calls.
3. Claim and commit the retry note, then use a new results path. Read D vs. C first. L is required for the registered clean-stock reading. Upload, thermal, placement or timeout failures are not evidence of repeatability. Save lane logs and report record-level and text-level variation separately.

```sh
env -u PYTHONPATH .venv/bin/python -B results/nd/run_st1r_s26.py \
  --serial <phone-serial> --soc <SM8850-or-SM8750> --model <1B-or-3B> \
  --deadline "<host-local YYYY-mm-dd HH:MM>" --out results/nd/st1r_retail_retry
```

## Storage rule for S178 r2

On the 8 Elite, check actual `/data` free space after S185 and keep the v23 gate of at least 4,000 MB. If space is short, make a targeted backup on the owner's host for only the finished model files approved in the v22 handoff. Record serial, exact absolute source path, size, and full SHA-256 in a manifest. Pull each entire file and compare its local hash with the board hash and the registered value. Only then may the owner evict that exact file. Keep raw run outputs, calibration assets, packages and all unrelated files in place. After S178 r2, restore each evicted file to its original path and re-hash it. If the experiment model also needs temporary removal before restoring, verify its recoverable copy first. If the backups, space check or restoration cannot be verified, leave the files as they are and run a different ready item.

Paper correction for the handoff: the historical GSM8K question 74 control that scored 10/10 used the 100 µs wait build at four global HVX threads (M9-S51). S188 compares stock against the HMX-only cap and has no result yet.
