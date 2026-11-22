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
