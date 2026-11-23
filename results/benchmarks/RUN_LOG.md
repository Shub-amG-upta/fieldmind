| 2026-11-22 15:52:46 | m9s133_H_a | batch_start | command=scripts/benchmark.sh m9s133_H_a dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "21b5ec7e", "branch": "nd-paper", "uncommitted_changes": false}; episodes=18; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-22 15:53:02 | m9s133_H_a | episode_start | episode=dev_A03_bfp_suction; run=1; stem=dev_A03_bfp_suction_multi; chip_c=74.6 |
| 2026-11-22 15:55:49 | m9s133_H_a | episode_done | episode=dev_A03_bfp_suction; run=1; wall_s=161.6; group_top1=0.452; calls=69; unusable=2 |
| 2026-11-22 15:55:57 | m9s133_H_a | episode_start | episode=dev_A04_strainer_choke; run=1; stem=dev_A04_strainer_choke_multi; chip_c=80.7 |
| 2026-11-22 15:58:24 | m9s133_H_a | episode_done | episode=dev_A04_strainer_choke; run=1; wall_s=142.0; calls=52; unusable=3 |
| 2026-11-22 15:58:33 | m9s133_H_a | episode_start | episode=dev_A05_fcv_caught; run=1; stem=dev_A05_fcv_caught_multi; chip_c=82.6 |
| 2026-11-22 15:59:57 | m9s133_H_a | episode_done | episode=dev_A05_fcv_caught; run=1; wall_s=78.6; group_top1=0.0; calls=29; unusable=0 |
| 2026-11-22 16:00:09 | m9s133_H_a | episode_start | episode=dev_A06_fcv_seize_repeat; run=1; stem=dev_A06_fcv_seize_repeat_multi; chip_c=81.9 |
| 2026-11-22 16:01:13 | m9s133_H_a | episode_done | episode=dev_A06_fcv_seize_repeat; run=1; wall_s=59.0; group_top1=0.034; calls=23; unusable=0 |
| 2026-11-22 16:01:22 | m9s133_H_a | episode_start | episode=dev_B03_tube_leak_slow; run=1; stem=dev_B03_tube_leak_slow_multi; chip_c=82.2 |
| 2026-11-22 16:06:47 | m9s133_H_a | episode_done | episode=dev_B03_tube_leak_slow; run=1; wall_s=320.3; group_top1=0.671; calls=164; unusable=93 |
| 2026-11-22 16:06:56 | m9s133_H_a | episode_start | episode=dev_B04_cbd_left_open; run=1; stem=dev_B04_cbd_left_open_multi; chip_c=80.3 |
| 2026-11-22 16:08:27 | m9s133_H_a | episode_done | episode=dev_B04_cbd_left_open; run=1; wall_s=86.1; calls=39; unusable=14 |
| 2026-11-22 16:08:35 | m9s133_H_a | episode_start | episode=dev_B05_tube_leak_repeat; run=1; stem=dev_B05_tube_leak_repeat_multi; chip_c=81.5 |
| 2026-11-22 16:11:16 | m9s133_H_a | episode_done | episode=dev_B05_tube_leak_repeat; run=1; wall_s=155.1; group_top1=1.0; calls=79; unusable=38 |
| 2026-11-22 16:11:24 | m9s133_H_a | episode_start | episode=dev_C03_wet_coal_mild; run=1; stem=dev_C03_wet_coal_mild_multi; chip_c=80.7 |
| 2026-11-22 16:12:34 | m9s133_H_a | episode_done | episode=dev_C03_wet_coal_mild; run=1; wall_s=64.5; group_top1=0.867; calls=19; unusable=0 |
| 2026-11-22 16:12:58 | m9s133_H_a | episode_start | episode=dev_C04_feeder_trip_caught; run=1; stem=dev_C04_feeder_trip_caught_multi; chip_c=69.6 |
| 2026-11-22 16:15:42 | m9s133_H_a | episode_done | episode=dev_C04_feeder_trip_caught; run=1; wall_s=158.2; group_top1=0.767; calls=58; unusable=2 |
| 2026-11-22 16:16:06 | m9s133_H_a | episode_start | episode=dev_C05_low_cv_coal; run=1; stem=dev_C05_low_cv_coal_multi; chip_c=69.6 |
| 2026-11-22 16:19:10 | m9s133_H_a | episode_failed | episode=dev_C05_low_cv_coal; run=1; exit=1; last=http.client.RemoteDisconnected: Remote end closed connection without response; board_connection_lost=True |
| 2026-11-22 16:19:10 | m9s133_H_a | board_lost | episode=dev_C05_low_cv_coal |
| 2026-11-22 16:19:40 | m9s133_H_a | board_back | episode=dev_C05_low_cv_coal; waited_s=30 |
| 2026-11-22 16:19:59 | m9s133_H_a | episode_start | episode=dev_C05_low_cv_coal; run=1; stem=dev_C05_low_cv_coal_multi; chip_c=71.5 |
| 2026-11-23 16:09:36 | m9s133_H_a | batch_start | command=scripts/benchmark.sh m9s133_H_a dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "f2a2e97c", "branch": "nd-paper", "uncommitted_changes": false}; episodes=18; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-23 16:09:48 | m9s133_H_a | episode_start | episode=dev_A03_bfp_suction; run=1; stem=dev_A03_bfp_suction_multi; chip_c=77.2 |
| 2026-11-23 16:12:35 | m9s133_H_a | episode_done | episode=dev_A03_bfp_suction; run=1; wall_s=162.1; group_top1=0.452; calls=68; unusable=0 |
| 2026-11-23 16:12:43 | m9s133_H_a | episode_start | episode=dev_A04_strainer_choke; run=1; stem=dev_A04_strainer_choke_multi; chip_c=80.7 |
| 2026-11-23 16:15:11 | m9s133_H_a | episode_done | episode=dev_A04_strainer_choke; run=1; wall_s=142.4; calls=50; unusable=1 |
| 2026-11-23 16:15:20 | m9s133_H_a | episode_start | episode=dev_A05_fcv_caught; run=1; stem=dev_A05_fcv_caught_multi; chip_c=80.7 |
| 2026-11-23 16:16:38 | m9s133_H_a | episode_done | episode=dev_A05_fcv_caught; run=1; wall_s=72.9; group_top1=0.0; calls=31; unusable=6 |
| 2026-11-23 16:16:46 | m9s133_H_a | episode_start | episode=dev_A06_fcv_seize_repeat; run=1; stem=dev_A06_fcv_seize_repeat_multi; chip_c=81.9 |
| 2026-11-23 16:17:52 | m9s133_H_a | episode_done | episode=dev_A06_fcv_seize_repeat; run=1; wall_s=60.3; group_top1=0.034; calls=23; unusable=0 |
| 2026-11-23 16:18:00 | m9s133_H_a | episode_start | episode=dev_B03_tube_leak_slow; run=1; stem=dev_B03_tube_leak_slow_multi; chip_c=81.5 |
| 2026-11-23 16:23:34 | m9s133_H_a | episode_done | episode=dev_B03_tube_leak_slow; run=1; wall_s=327.7; group_top1=0.671; calls=117; unusable=9 |
| 2026-11-23 16:23:42 | m9s133_H_a | episode_start | episode=dev_B04_cbd_left_open; run=1; stem=dev_B04_cbd_left_open_multi; chip_c=81.9 |
| 2026-11-23 16:25:18 | m9s133_H_a | episode_done | episode=dev_B04_cbd_left_open; run=1; wall_s=90.1; calls=32; unusable=0 |
| 2026-11-23 16:25:26 | m9s133_H_a | episode_start | episode=dev_B05_tube_leak_repeat; run=1; stem=dev_B05_tube_leak_repeat_multi; chip_c=81.9 |
| 2026-11-23 16:28:25 | m9s133_H_a | episode_done | episode=dev_B05_tube_leak_repeat; run=1; wall_s=173.8; group_top1=1.0; calls=62; unusable=0 |
| 2026-11-23 16:28:34 | m9s133_H_a | episode_start | episode=dev_C03_wet_coal_mild; run=1; stem=dev_C03_wet_coal_mild_multi; chip_c=83.4 |
| 2026-11-23 16:29:43 | m9s133_H_a | episode_done | episode=dev_C03_wet_coal_mild; run=1; wall_s=63.8; group_top1=0.867; calls=19; unusable=1 |
| 2026-11-23 16:29:51 | m9s133_H_a | episode_start | episode=dev_C04_feeder_trip_caught; run=1; stem=dev_C04_feeder_trip_caught_multi; chip_c=81.5 |
| 2026-11-23 16:32:47 | m9s133_H_a | episode_done | episode=dev_C04_feeder_trip_caught; run=1; wall_s=170.2; group_top1=0.767; calls=58; unusable=0 |
| 2026-11-23 16:32:55 | m9s133_H_a | episode_start | episode=dev_C05_low_cv_coal; run=1; stem=dev_C05_low_cv_coal_multi; chip_c=82.2 |
| 2026-11-23 16:37:03 | m9s133_H_a | episode_done | episode=dev_C05_low_cv_coal; run=1; wall_s=242.1; group_top1=0.194; calls=82; unusable=2 |
| 2026-11-23 16:37:11 | m9s133_H_a | episode_start | episode=dev_C06_wet_coal_repeat; run=1; stem=dev_C06_wet_coal_repeat_multi; chip_c=82.6 |
| 2026-11-23 16:38:47 | m9s133_H_a | episode_done | episode=dev_C06_wet_coal_repeat; run=1; wall_s=90.7; group_top1=0.321; calls=27; unusable=0 |
| 2026-11-23 16:39:12 | m9s133_H_a | episode_start | episode=dev_D02_low_primary_air; run=1; stem=dev_D02_low_primary_air_multi; chip_c=70.7 |
| 2026-11-23 16:44:05 | m9s133_H_a | episode_done | episode=dev_D02_low_primary_air; run=1; wall_s=287.8; calls=86; unusable=1 |
| 2026-11-23 16:44:13 | m9s133_H_a | episode_start | episode=dev_D04_low_pa_caught; run=1; stem=dev_D04_low_pa_caught_multi; chip_c=82.6 |
| 2026-11-23 16:45:10 | m9s133_H_a | episode_done | episode=dev_D04_low_pa_caught; run=1; wall_s=51.2; calls=17; unusable=1 |
| 2026-11-23 16:45:18 | m9s133_H_a | episode_start | episode=dev_E01_fouling_drift; run=1; stem=dev_E01_fouling_drift_multi; chip_c=81.1 |
| 2026-11-23 16:45:26 | m9s133_H_a | episode_done | episode=dev_E01_fouling_drift; run=1; wall_s=3.0; calls=0; unusable=0 |
| 2026-11-23 16:45:35 | m9s133_H_a | episode_start | episode=dev_E02_fouling_drift; run=1; stem=dev_E02_fouling_drift_multi; chip_c=73.0 |
| 2026-11-23 16:45:43 | m9s133_H_a | episode_done | episode=dev_E02_fouling_drift; run=1; wall_s=3.0; calls=0; unusable=0 |
| 2026-11-23 16:45:51 | m9s133_H_a | episode_start | episode=dev_E03_fouling_drift; run=1; stem=dev_E03_fouling_drift_multi; chip_c=69.9 |
| 2026-11-23 16:46:02 | m9s133_H_a | episode_done | episode=dev_E03_fouling_drift; run=1; wall_s=5.6; calls=1; unusable=0 |
| 2026-11-23 16:46:11 | m9s133_H_a | episode_start | episode=dev_N03_normal; run=1; stem=dev_N03_normal_multi; chip_c=68.8 |
| 2026-11-23 16:46:19 | m9s133_H_a | episode_done | episode=dev_N03_normal; run=1; wall_s=2.5; calls=0; unusable=0 |
| 2026-11-23 16:46:27 | m9s133_H_a | episode_start | episode=dev_N04_normal; run=1; stem=dev_N04_normal_multi; chip_c=65.3 |
| 2026-11-23 16:46:41 | m9s133_H_a | episode_done | episode=dev_N04_normal; run=1; wall_s=8.1; calls=2; unusable=0 |
| 2026-11-23 16:46:42 | m9s133_H_a | batch_end | status=all episodes done |
| 2026-11-23 16:46:45 | m9s133_H_b | batch_start | command=scripts/benchmark.sh m9s133_H_b dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "f2a2e97c", "branch": "nd-paper", "uncommitted_changes": false}; episodes=18; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-23 16:46:57 | m9s133_H_b | episode_start | episode=dev_A03_bfp_suction; run=1; stem=dev_A03_bfp_suction_multi; chip_c=65.7 |
| 2026-11-23 16:49:43 | m9s133_H_b | episode_done | episode=dev_A03_bfp_suction; run=1; wall_s=160.6; group_top1=0.452; calls=70; unusable=2 |
| 2026-11-23 16:50:08 | m9s133_H_b | episode_start | episode=dev_A04_strainer_choke; run=1; stem=dev_A04_strainer_choke_multi; chip_c=68.8 |
| 2026-11-23 16:52:29 | m9s133_H_b | episode_done | episode=dev_A04_strainer_choke; run=1; wall_s=135.8; calls=49; unusable=0 |
| 2026-11-23 16:52:53 | m9s133_H_b | episode_start | episode=dev_A05_fcv_caught; run=1; stem=dev_A05_fcv_caught_multi; chip_c=69.6 |
| 2026-11-23 16:54:13 | m9s133_H_b | episode_done | episode=dev_A05_fcv_caught; run=1; wall_s=75.0; group_top1=0.0; calls=29; unusable=0 |
| 2026-11-23 16:54:38 | m9s133_H_b | episode_start | episode=dev_A06_fcv_seize_repeat; run=1; stem=dev_A06_fcv_seize_repeat_multi; chip_c=68.4 |
| 2026-11-23 16:55:40 | m9s133_H_b | episode_done | episode=dev_A06_fcv_seize_repeat; run=1; wall_s=56.7; group_top1=0.034; calls=23; unusable=0 |
| 2026-11-23 16:56:05 | m9s133_H_b | episode_start | episode=dev_B03_tube_leak_slow; run=1; stem=dev_B03_tube_leak_slow_multi; chip_c=67.6 |
| 2026-11-23 17:01:29 | m9s133_H_b | episode_done | episode=dev_B03_tube_leak_slow; run=1; wall_s=318.1; group_top1=0.681; calls=113; unusable=3 |
| 2026-11-23 17:01:53 | m9s133_H_b | episode_start | episode=dev_B04_cbd_left_open; run=1; stem=dev_B04_cbd_left_open_multi; chip_c=71.9 |
| 2026-11-23 17:03:26 | m9s133_H_b | episode_done | episode=dev_B04_cbd_left_open; run=1; wall_s=87.6; calls=32; unusable=0 |
| 2026-11-23 17:03:51 | m9s133_H_b | episode_start | episode=dev_B05_tube_leak_repeat; run=1; stem=dev_B05_tube_leak_repeat_multi; chip_c=68.8 |
| 2026-11-23 17:06:46 | m9s133_H_b | episode_done | episode=dev_B05_tube_leak_repeat; run=1; wall_s=169.6; group_top1=1.0; calls=63; unusable=1 |
| 2026-11-23 17:07:11 | m9s133_H_b | episode_start | episode=dev_C03_wet_coal_mild; run=1; stem=dev_C03_wet_coal_mild_multi; chip_c=69.6 |
| 2026-11-23 17:08:20 | m9s133_H_b | episode_done | episode=dev_C03_wet_coal_mild; run=1; wall_s=63.8; group_top1=0.867; calls=20; unusable=1 |
| 2026-11-23 17:08:45 | m9s133_H_b | episode_start | episode=dev_C04_feeder_trip_caught; run=1; stem=dev_C04_feeder_trip_caught_multi; chip_c=68.4 |
| 2026-11-23 17:11:35 | m9s133_H_b | episode_done | episode=dev_C04_feeder_trip_caught; run=1; wall_s=164.2; group_top1=0.767; calls=58; unusable=0 |
| 2026-11-23 17:12:00 | m9s133_H_b | episode_start | episode=dev_C05_low_cv_coal; run=1; stem=dev_C05_low_cv_coal_multi; chip_c=69.9 |
| 2026-11-23 17:16:01 | m9s133_H_b | episode_done | episode=dev_C05_low_cv_coal; run=1; wall_s=236.5; group_top1=0.194; calls=86; unusable=9 |
| 2026-11-23 17:16:26 | m9s133_H_b | episode_start | episode=dev_C06_wet_coal_repeat; run=1; stem=dev_C06_wet_coal_repeat_multi; chip_c=71.1 |
| 2026-11-23 17:17:58 | m9s133_H_b | episode_done | episode=dev_C06_wet_coal_repeat; run=1; wall_s=86.1; group_top1=0.302; calls=27; unusable=0 |
| 2026-11-23 17:18:23 | m9s133_H_b | episode_start | episode=dev_D02_low_primary_air; run=1; stem=dev_D02_low_primary_air_multi; chip_c=69.2 |
| 2026-11-23 17:23:02 | m9s133_H_b | episode_done | episode=dev_D02_low_primary_air; run=1; wall_s=274.1; calls=91; unusable=12 |
| 2026-11-23 17:23:27 | m9s133_H_b | episode_start | episode=dev_D04_low_pa_caught; run=1; stem=dev_D04_low_pa_caught_multi; chip_c=70.3 |
| 2026-11-23 17:24:22 | m9s133_H_b | episode_done | episode=dev_D04_low_pa_caught; run=1; wall_s=49.7; calls=16; unusable=0 |
| 2026-11-23 17:24:47 | m9s133_H_b | episode_start | episode=dev_E01_fouling_drift; run=1; stem=dev_E01_fouling_drift_multi; chip_c=68.0 |
| 2026-11-23 17:24:55 | m9s133_H_b | episode_done | episode=dev_E01_fouling_drift; run=1; wall_s=3.1; calls=0; unusable=0 |
| 2026-11-23 17:25:04 | m9s133_H_b | episode_start | episode=dev_E02_fouling_drift; run=1; stem=dev_E02_fouling_drift_multi; chip_c=65.7 |
| 2026-11-23 17:25:12 | m9s133_H_b | episode_done | episode=dev_E02_fouling_drift; run=1; wall_s=3.0; calls=0; unusable=0 |
| 2026-11-23 17:25:20 | m9s133_H_b | episode_start | episode=dev_E03_fouling_drift; run=1; stem=dev_E03_fouling_drift_multi; chip_c=64.9 |
| 2026-11-23 17:25:31 | m9s133_H_b | episode_done | episode=dev_E03_fouling_drift; run=1; wall_s=5.6; calls=1; unusable=0 |
| 2026-11-23 17:25:40 | m9s133_H_b | episode_start | episode=dev_N03_normal; run=1; stem=dev_N03_normal_multi; chip_c=63.8 |
| 2026-11-23 17:25:48 | m9s133_H_b | episode_done | episode=dev_N03_normal; run=1; wall_s=2.5; calls=0; unusable=0 |
| 2026-11-23 17:25:56 | m9s133_H_b | episode_start | episode=dev_N04_normal; run=1; stem=dev_N04_normal_multi; chip_c=61.5 |
| 2026-11-23 17:26:09 | m9s133_H_b | episode_done | episode=dev_N04_normal; run=1; wall_s=8.1; calls=2; unusable=0 |
| 2026-11-23 17:26:11 | m9s133_H_b | batch_end | status=all episodes done |
