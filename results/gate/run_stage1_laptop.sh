#!/bin/zsh
# Gate stage 1 arms B (never) and D (code trick) on the laptop, mock backend, no model call (reports/gate_stage1_prereg.md).
set -u
cd "${0:A:h}/../.."
PY=(env -u PYTHONPATH .venv/bin/python); LOG=results/gate/stage1_laptop.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
typeset -A OV=(boiler configs/v3.yaml cf configs/v3.yaml,configs/cranfield.yaml tep configs/v3.yaml,configs/tep.yaml)
typeset -A EPS
EPS[boiler]="dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal"
EPS[cf]="cf_F1_1.2_air_line_blockage cf_F2_2.2_water_line_blockage cf_F3_3.2_top_separator_input_blockage cf_F4_4.2_open_direct_bypass cf_F5_5.1_slugging_conditions cf_F6_6.1_pressurization_of_the_2in_line"
EPS[tep]="$(echo tep_board_F{01..20}_r1) tep_board_N_r1 tep_board_N_r2"
say "laptop arms B and D start"
for p in boiler cf tep; do
  "${PY[@]}" bench/benchmark.py gate1_B_$p ${=EPS[$p]} --plain --backend mock --overlay ${OV[$p]} --merge-rule hybrid --bev no_llm=on >> $LOG 2>&1 < /dev/null; say "B $p rc=$?"
  "${PY[@]}" bench/benchmark.py gate1_D_$p ${=EPS[$p]} --plain --backend mock --overlay ${OV[$p]} --merge-rule first_shown --bev no_llm=on >> $LOG 2>&1 < /dev/null; say "D $p rc=$?"
done
say "laptop arms done"
