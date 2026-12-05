#!/bin/zsh
# SM8750 queue v2 (G, 2026-11-23 02:45), after S's energy chain (pid $1, now in M9-S151) exits. Why a new chain: at 02:06 the board had
# 479 MB free, so M9-S136 stopped (< 500 MB) and the energy chain skipped S145 / S149 / S147 (no pin-hmxsel); Gagan OK'd deleting the 7
# old pin packages (1.7 GB free after). Order (S 01:25: M9-S153 first after the current run):
#   M9-S153 (pin-wqonce) -> M9-S136 (pushes pin-hmxsel) -> energy chain again (S145, S149, S147; S151's finished arms are skipped)
#   -> M9-S140 -> M9-S133 rerun in full.
cd "${0:A:h}/../.."
P=${1:?pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz)
while kill -0 $P 2>/dev/null; do sleep 60; done
$E zsh results/nd/run_m9_s152.sh sm8750 >> results/nd/m9_s153_sm8750.out 2>&1 < /dev/null
$E zsh results/nd/run_m9_s135.sh sm8750 >> results/nd/m9_s136_sm8750.out 2>&1 < /dev/null
$E zsh results/nd/chain_g_energy_sm8750.sh >> results/nd/chain_g_energy_sm8750.out 2>&1 < /dev/null
$E zsh results/nd/run_m9_s139.sh sm8750 >> results/nd/m9_s140_sm8750.out 2>&1 < /dev/null
$E zsh results/nd/run_m9_s133.sh >> results/nd/m9_s133_sm8750.out 2>&1 < /dev/null
