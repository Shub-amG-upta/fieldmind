# Benchmark run log

One line per event, laptop time. Written by `scripts/benchmark.sh`; never rewritten.

| time | test | event | details |
|---|---|---|---|
| 2026-10-19 13:59:55 | bevideas_shadow | batch_start | command=scripts/benchmark.sh bevideas_shadow dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --bev explain=shadow,first=shadow,actions=shadow,unknown=shadow,verifier=shadow,notes=shadow,clear_skip=shadow; git={"commit": "41e2bd0", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev": "explain=shadow,first=shadow,actions=shadow,unknown=shadow,verifier=shadow,notes=shadow,clear_skip=shadow", "bev_device": "npu"} |
| 2026-10-19 14:00:13 | bevideas_shadow | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=36.0 |
| 2026-10-19 14:02:42 | bevideas_shadow | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=141.6; group_top1=0.561; calls=31; unusable=0; bev_ideas={"actions": {"calls": 14, "failed": 0, "rejected": 0, "used": 0}, "explain": {"calls": 31, "failed": 0, "rejected": 0, "used": 0}, "first": {"calls": 23, "failed": 0, "rejected": 0, "used": 0}, "notes": {"calls": 1, "failed": 0, "rejected": 0, "used": 0}, "unknown": {"calls": 57, "failed": 0, "rejected": 0, "used": 0}} |
| 2026-10-19 14:06:05 | bevideas_shadow | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=39.7 |
| 2026-10-19 14:09:35 | bevideas_shadow | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=201.1; group_top1=0.625; calls=51; unusable=0; bev_ideas={"actions": {"calls": 14, "failed": 0, "rejected": 0, "used": 0}, "clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 0}, "explain": {"calls": 40, "failed": 0, "rejected": 0, "used": 0}, "first": {"calls": 18, "failed": 0, "rejected": 0, "used": 0}, "unknown": {"calls": 64, "failed": 0, "rejected": 0, "used": 0}, "verifier": {"calls": 22, "failed": 0, "rejected": 0, "used": 0}} |
| 2026-10-19 14:14:15 | bevideas_shadow | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=39.7 |
| 2026-10-19 14:18:43 | bevideas_shadow | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=259.1; group_top1=0.953; calls=65; unusable=0; bev_ideas={"actions": {"calls": 2, "failed": 0, "rejected": 0, "used": 0}, "clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 0}, "explain": {"calls": 58, "failed": 0, "rejected": 0, "used": 0}, "first": {"calls": 39, "failed": 0, "rejected": 0, "used": 0}, "notes": {"calls": 1, "failed": 0, "rejected": 0, "used": 0}, "unknown": {"calls": 128, "failed": 0, "rejected": 0, "used": 0}, "verifier": {"calls": 7, "failed": 0, "rejected": 0, "used": 0}} |
| 2026-10-19 14:24:21 | bevideas_shadow | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=39.3 |
| 2026-10-19 14:25:57 | bevideas_shadow | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=88.0; group_top1=1.0; calls=24; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 0}, "explain": {"calls": 23, "failed": 0, "rejected": 0, "used": 0}, "first": {"calls": 2, "failed": 0, "rejected": 0, "used": 0}, "unknown": {"calls": 51, "failed": 0, "rejected": 0, "used": 0}} |
| 2026-10-19 14:29:40 | bevideas_shadow | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=39.3 |
| 2026-10-19 14:32:08 | bevideas_shadow | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=140.1; group_top1=0.529; calls=27; unusable=0; bev_ideas={"actions": {"calls": 17, "failed": 0, "rejected": 0, "used": 0}, "clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 0}, "explain": {"calls": 27, "failed": 0, "rejected": 0, "used": 0}, "first": {"calls": 20, "failed": 0, "rejected": 0, "used": 0}, "notes": {"calls": 1, "failed": 0, "rejected": 0, "used": 0}, "unknown": {"calls": 52, "failed": 0, "rejected": 0, "used": 0}} |
| 2026-10-19 14:37:27 | bevideas_shadow | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=39.7 |
| 2026-10-19 14:41:44 | bevideas_shadow | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=249.6; group_top1=0.429; calls=58; unusable=0; bev_ideas={"actions": {"calls": 34, "failed": 0, "rejected": 0, "used": 0}, "explain": {"calls": 42, "failed": 0, "rejected": 0, "used": 0}, "first": {"calls": 41, "failed": 0, "rejected": 0, "used": 0}, "unknown": {"calls": 77, "failed": 0, "rejected": 0, "used": 0}, "verifier": {"calls": 28, "failed": 0, "rejected": 0, "used": 0}} |
| 2026-10-19 14:48:21 | bevideas_shadow | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=39.7 |
| 2026-10-19 15:01:02 | bevideas_shadow | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=753.4; group_top1=0.804; calls=134; unusable=0; bev_ideas={"actions": {"calls": 241, "failed": 0, "rejected": 0, "used": 0}, "clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 0}, "explain": {"calls": 127, "failed": 0, "rejected": 0, "used": 0}, "first": {"calls": 8, "failed": 0, "rejected": 0, "used": 0}, "notes": {"calls": 1, "failed": 0, "rejected": 0, "used": 0}, "unknown": {"calls": 250, "failed": 0, "rejected": 0, "used": 0}, "verifier": {"calls": 9, "failed": 0, "rejected": 0, "used": 0}} |
| 2026-10-19 15:07:58 | bevideas_shadow | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=39.7 |
| 2026-10-19 15:13:23 | bevideas_shadow | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=317.2; group_top1=0.939; calls=56; unusable=0; bev_ideas={"actions": {"calls": 132, "failed": 0, "rejected": 0, "used": 0}, "clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 0}, "explain": {"calls": 56, "failed": 0, "rejected": 0, "used": 0}, "first": {"calls": 11, "failed": 0, "rejected": 0, "used": 0}, "notes": {"calls": 1, "failed": 0, "rejected": 0, "used": 0}, "unknown": {"calls": 132, "failed": 0, "rejected": 0, "used": 0}} |
| 2026-10-19 15:19:59 | bevideas_shadow | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=39.7 |
| 2026-10-19 15:20:14 | bevideas_shadow | episode_done | episode=dev_N01_normal; run=1; wall_s=6.5; calls=0; unusable=0 |
| 2026-10-19 15:20:45 | bevideas_shadow | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=39.7 |
| 2026-10-19 15:21:03 | bevideas_shadow | episode_done | episode=dev_N02_normal; run=1; wall_s=10.5; calls=1; unusable=0; bev_ideas={"actions": {"calls": 1, "failed": 0, "rejected": 0, "used": 0}, "explain": {"calls": 1, "failed": 0, "rejected": 0, "used": 0}, "unknown": {"calls": 1, "failed": 0, "rejected": 0, "used": 0}} |
| 2026-10-19 15:21:04 | bevideas_shadow | batch_end | status=all episodes done |
| 2026-10-19 15:26:24 | bevideas_A1 | batch_start | command=scripts/benchmark.sh bevideas_A1 dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml; git={"commit": "41e2bd0", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-10-19 15:26:44 | bevideas_A1 | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=38.6 |
| 2026-10-19 15:28:30 | bevideas_A1 | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=98.6; group_top1=0.561; calls=31; unusable=0 |
| 2026-10-19 15:30:18 | bevideas_A1 | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=42.0 |
| 2026-10-19 15:32:45 | bevideas_A1 | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=138.6; group_top1=0.625; calls=51; unusable=0 |
| 2026-10-19 15:35:49 | bevideas_A1 | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=42.0 |
| 2026-10-19 15:39:03 | bevideas_A1 | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=186.1; group_top1=0.953; calls=65; unusable=0 |
| 2026-10-19 15:42:28 | bevideas_A1 | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=42.0 |
| 2026-10-19 15:43:44 | bevideas_A1 | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=68.5; group_top1=1.0; calls=24; unusable=0 |
| 2026-10-19 15:45:51 | bevideas_A1 | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=42.0 |
| 2026-10-19 15:47:35 | bevideas_A1 | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=96.0; group_top1=0.451; calls=27; unusable=0 |
| 2026-10-19 15:50:02 | bevideas_A1 | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=42.0 |
| 2026-10-19 15:53:02 | bevideas_A1 | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=171.6; group_top1=0.429; calls=58; unusable=0 |
| 2026-10-19 15:56:07 | bevideas_A1 | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=41.8 |
| 2026-10-19 16:03:59 | bevideas_A1 | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=464.3; group_top1=0.804; calls=134; unusable=0 |
| 2026-10-19 16:07:42 | bevideas_A1 | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=42.0 |
| 2026-10-19 16:10:41 | bevideas_A1 | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=171.6; group_top1=0.939; calls=56; unusable=0 |
| 2026-10-19 16:14:05 | bevideas_A1 | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=42.0 |
| 2026-10-19 16:14:20 | bevideas_A1 | episode_done | episode=dev_N01_normal; run=1; wall_s=7.0; calls=0; unusable=0 |
| 2026-10-19 16:14:51 | bevideas_A1 | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=41.7 |
| 2026-10-19 16:15:10 | bevideas_A1 | episode_done | episode=dev_N02_normal; run=1; wall_s=10.5; calls=1; unusable=0 |
| 2026-10-19 16:15:11 | bevideas_A1 | batch_end | status=all episodes done |
| 2026-10-19 16:15:11 | bevideas_B_explain | batch_start | command=scripts/benchmark.sh bevideas_B_explain dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --bev explain=on; git={"commit": "41e2bd0", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev": "explain=on", "bev_device": "npu"} |
| 2026-10-19 16:15:29 | bevideas_B_explain | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=43.4 |
| 2026-10-19 16:16:43 | bevideas_B_explain | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=65.5; group_top1=0.509; calls=62; unusable=0; bev_ideas={"explain": {"calls": 31, "failed": 0, "rejected": 0, "used": 31}} |
| 2026-10-19 16:17:13 | bevideas_B_explain | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=46.7 |
| 2026-10-19 16:19:05 | bevideas_B_explain | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=103.0; group_top1=0.625; calls=91; unusable=0; bev_ideas={"explain": {"calls": 40, "failed": 0, "rejected": 0, "used": 40}} |
| 2026-10-19 16:20:14 | bevideas_B_explain | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=46.7 |
| 2026-10-19 16:22:29 | bevideas_B_explain | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=128.1; group_top1=0.953; calls=123; unusable=0; bev_ideas={"explain": {"calls": 58, "failed": 0, "rejected": 0, "used": 58}} |
| 2026-10-19 16:23:39 | bevideas_B_explain | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=48.2 |
| 2026-10-19 16:24:30 | bevideas_B_explain | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=43.5; group_top1=1.0; calls=47; unusable=0; bev_ideas={"explain": {"calls": 23, "failed": 0, "rejected": 0, "used": 23}} |
| 2026-10-19 16:25:20 | bevideas_B_explain | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=47.5 |
| 2026-10-19 16:26:32 | bevideas_B_explain | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=64.0; group_top1=0.549; calls=54; unusable=0; bev_ideas={"explain": {"calls": 27, "failed": 0, "rejected": 0, "used": 27}} |
| 2026-10-19 16:27:22 | bevideas_B_explain | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=47.5 |
| 2026-10-19 16:29:21 | bevideas_B_explain | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=111.6; group_top1=0.571; calls=98; unusable=0; bev_ideas={"explain": {"calls": 42, "failed": 0, "rejected": 0, "used": 42}} |
| 2026-10-19 16:30:52 | bevideas_B_explain | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=46.7 |
| 2026-10-19 16:36:19 | bevideas_B_explain | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=318.7; group_top1=0.804; calls=261; unusable=0; bev_ideas={"explain": {"calls": 127, "failed": 0, "rejected": 0, "used": 127}} |
| 2026-10-19 16:38:06 | bevideas_B_explain | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=47.1 |
| 2026-10-19 16:40:21 | bevideas_B_explain | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=126.6; group_top1=0.939; calls=112; unusable=0; bev_ideas={"explain": {"calls": 56, "failed": 0, "rejected": 0, "used": 56}} |
| 2026-10-19 16:41:50 | bevideas_B_explain | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=46.7 |
| 2026-10-19 16:42:05 | bevideas_B_explain | episode_done | episode=dev_N01_normal; run=1; wall_s=7.0; calls=0; unusable=0 |
| 2026-10-19 16:42:16 | bevideas_B_explain | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=47.1 |
| 2026-10-19 16:42:34 | bevideas_B_explain | episode_done | episode=dev_N02_normal; run=1; wall_s=9.0; calls=2; unusable=0; bev_ideas={"explain": {"calls": 1, "failed": 0, "rejected": 0, "used": 1}} |
| 2026-10-19 16:42:35 | bevideas_B_explain | batch_end | status=all episodes done |
| 2026-10-19 16:42:35 | bevideas_B_actions | batch_start | command=scripts/benchmark.sh bevideas_B_actions dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --bev actions=on; git={"commit": "41e2bd0", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev": "actions=on", "bev_device": "npu"} |
| 2026-10-19 16:42:53 | bevideas_B_actions | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=47.3 |
| 2026-10-19 16:44:47 | bevideas_B_actions | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=106.2; group_top1=0.561; calls=45; unusable=0; bev_ideas={"actions": {"calls": 14, "failed": 0, "rejected": 0, "used": 14}} |
| 2026-10-19 16:45:18 | bevideas_B_actions | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=51.7 |
| 2026-10-19 16:47:57 | bevideas_B_actions | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=150.6; group_top1=0.625; calls=65; unusable=0; bev_ideas={"actions": {"calls": 14, "failed": 0, "rejected": 0, "used": 14}} |
| 2026-10-19 16:48:47 | bevideas_B_actions | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=51.3 |
| 2026-10-19 16:52:12 | bevideas_B_actions | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=197.1; group_top1=0.953; calls=67; unusable=0; bev_ideas={"actions": {"calls": 2, "failed": 0, "rejected": 0, "used": 2}} |
| 2026-10-19 16:53:21 | bevideas_B_actions | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=50.2 |
| 2026-10-19 16:54:44 | bevideas_B_actions | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=75.0; group_top1=1.0; calls=24; unusable=0 |
| 2026-10-19 16:55:15 | bevideas_B_actions | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=51.7 |
| 2026-10-19 16:57:08 | bevideas_B_actions | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=105.1; group_top1=0.549; calls=44; unusable=0; bev_ideas={"actions": {"calls": 17, "failed": 0, "rejected": 0, "used": 17}} |
| 2026-10-19 16:58:00 | bevideas_B_actions | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=49.8 |
| 2026-10-19 17:01:20 | bevideas_B_actions | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=191.6; group_top1=0.429; calls=92; unusable=0; bev_ideas={"actions": {"calls": 34, "failed": 0, "rejected": 0, "used": 34}} |
| 2026-10-19 17:02:12 | bevideas_B_actions | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=51.3 |
| 2026-10-19 17:12:08 | bevideas_B_actions | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=587.4; group_top1=0.804; calls=375; unusable=0; bev_ideas={"actions": {"calls": 241, "failed": 0, "rejected": 0, "used": 241}} |
| 2026-10-19 17:13:36 | bevideas_B_actions | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=50.2 |
| 2026-10-19 17:17:46 | bevideas_B_actions | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=242.1; group_top1=0.939; calls=188; unusable=0; bev_ideas={"actions": {"calls": 132, "failed": 0, "rejected": 0, "used": 132}} |
| 2026-10-19 17:18:56 | bevideas_B_actions | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=50.9 |
| 2026-10-19 17:19:11 | bevideas_B_actions | episode_done | episode=dev_N01_normal; run=1; wall_s=7.0; calls=0; unusable=0 |
| 2026-10-19 17:19:22 | bevideas_B_actions | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=50.5 |
| 2026-10-19 17:19:40 | bevideas_B_actions | episode_done | episode=dev_N02_normal; run=1; wall_s=10.0; calls=2; unusable=0; bev_ideas={"actions": {"calls": 1, "failed": 0, "rejected": 0, "used": 1}} |
| 2026-10-19 17:19:41 | bevideas_B_actions | batch_end | status=all episodes done |
| 2026-10-19 17:19:42 | bevideas_B_unknown | batch_start | command=scripts/benchmark.sh bevideas_B_unknown dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --bev unknown=on; git={"commit": "41e2bd0", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev": "unknown=on", "bev_device": "npu"} |
| 2026-10-19 17:20:18 | bevideas_B_unknown | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=51.3 |
| 2026-10-19 17:22:30 | bevideas_B_unknown | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=124.1; group_top1=0.614; calls=88; unusable=0; bev_ideas={"unknown": {"calls": 57, "failed": 0, "rejected": 0, "used": 57}} |
| 2026-10-19 17:23:01 | bevideas_B_unknown | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=53.6 |
| 2026-10-19 17:25:59 | bevideas_B_unknown | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=169.6; group_top1=0.625; calls=115; unusable=0; bev_ideas={"unknown": {"calls": 64, "failed": 0, "rejected": 0, "used": 64}} |
| 2026-10-19 17:26:31 | bevideas_B_unknown | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=54.4 |
| 2026-10-19 17:30:39 | bevideas_B_unknown | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=239.1; group_top1=0.953; calls=193; unusable=0; bev_ideas={"unknown": {"calls": 128, "failed": 0, "rejected": 0, "used": 128}} |
| 2026-10-19 17:31:31 | bevideas_B_unknown | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=52.9 |
| 2026-10-19 17:33:09 | bevideas_B_unknown | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=90.0; group_top1=1.0; calls=75; unusable=0; bev_ideas={"unknown": {"calls": 51, "failed": 0, "rejected": 0, "used": 51}} |
| 2026-10-19 17:33:42 | bevideas_B_unknown | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=54.0 |
| 2026-10-19 17:35:47 | bevideas_B_unknown | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=117.1; group_top1=0.451; calls=79; unusable=0; bev_ideas={"unknown": {"calls": 52, "failed": 0, "rejected": 0, "used": 52}} |
| 2026-10-19 17:36:20 | bevideas_B_unknown | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=54.8 |
| 2026-10-19 17:39:56 | bevideas_B_unknown | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=208.6; group_top1=0.455; calls=135; unusable=0; bev_ideas={"unknown": {"calls": 77, "failed": 0, "rejected": 0, "used": 77}} |
| 2026-10-19 17:40:48 | bevideas_B_unknown | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=53.2 |
| 2026-10-19 17:50:31 | bevideas_B_unknown | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=574.9; group_top1=0.804; calls=384; unusable=0; bev_ideas={"unknown": {"calls": 250, "failed": 0, "rejected": 0, "used": 250}} |
| 2026-10-19 17:51:23 | bevideas_B_unknown | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=54.4 |
| 2026-10-19 17:55:23 | bevideas_B_unknown | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=231.7; group_top1=0.939; calls=188; unusable=0; bev_ideas={"unknown": {"calls": 132, "failed": 0, "rejected": 0, "used": 132}} |
| 2026-10-19 17:56:15 | bevideas_B_unknown | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=53.2 |
| 2026-10-19 17:56:30 | bevideas_B_unknown | episode_done | episode=dev_N01_normal; run=1; wall_s=7.0; calls=0; unusable=0 |
| 2026-10-19 17:56:42 | bevideas_B_unknown | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=52.9 |
| 2026-10-19 17:57:00 | bevideas_B_unknown | episode_done | episode=dev_N02_normal; run=1; wall_s=10.5; calls=2; unusable=0; bev_ideas={"unknown": {"calls": 1, "failed": 0, "rejected": 0, "used": 1}} |
| 2026-10-19 17:57:01 | bevideas_B_unknown | batch_end | status=all episodes done |
| 2026-10-19 17:57:02 | bevideas_B_verifier | batch_start | command=scripts/benchmark.sh bevideas_B_verifier dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --bev verifier=on; git={"commit": "41e2bd0", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev": "verifier=on", "bev_device": "npu"} |
| 2026-10-19 17:57:20 | bevideas_B_verifier | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=52.9 |
| 2026-10-19 17:59:17 | bevideas_B_verifier | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=109.1; group_top1=0.561; calls=31; unusable=0 |
| 2026-10-19 17:59:47 | bevideas_B_verifier | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=54.0 |
| 2026-10-19 18:02:09 | bevideas_B_verifier | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=135.1; group_top1=0.625; calls=73; unusable=0; bev_ideas={"verifier": {"calls": 22, "failed": 0, "rejected": 0, "used": 11}} |
| 2026-10-19 18:02:42 | bevideas_B_verifier | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=55.6 |
| 2026-10-19 18:06:02 | bevideas_B_verifier | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=191.6; group_top1=0.953; calls=72; unusable=0; bev_ideas={"verifier": {"calls": 7, "failed": 0, "rejected": 0, "used": 7}} |
| 2026-10-19 18:06:35 | bevideas_B_verifier | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=56.7 |
| 2026-10-19 18:07:58 | bevideas_B_verifier | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=75.5; group_top1=1.0; calls=24; unusable=0 |
| 2026-10-19 18:08:31 | bevideas_B_verifier | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=55.6 |
| 2026-10-19 18:10:23 | bevideas_B_verifier | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=103.6; group_top1=0.451; calls=27; unusable=0 |
| 2026-10-19 18:10:55 | bevideas_B_verifier | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=55.2 |
| 2026-10-19 18:13:45 | bevideas_B_verifier | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=161.6; group_top1=0.429; calls=87; unusable=0; bev_ideas={"verifier": {"calls": 29, "failed": 0, "rejected": 0, "used": 16}} |
| 2026-10-19 18:14:18 | bevideas_B_verifier | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=55.6 |
| 2026-10-19 18:22:31 | bevideas_B_verifier | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=484.9; group_top1=0.804; calls=143; unusable=0; bev_ideas={"verifier": {"calls": 9, "failed": 0, "rejected": 0, "used": 7}} |
| 2026-10-19 18:23:04 | bevideas_B_verifier | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=56.7 |
| 2026-10-19 18:26:23 | bevideas_B_verifier | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=191.6; group_top1=0.939; calls=56; unusable=0 |
| 2026-10-19 18:26:56 | bevideas_B_verifier | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=56.3 |
| 2026-10-19 18:27:11 | bevideas_B_verifier | episode_done | episode=dev_N01_normal; run=1; wall_s=6.5; calls=0; unusable=0 |
| 2026-10-19 18:27:24 | bevideas_B_verifier | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=53.6 |
| 2026-10-19 18:27:42 | bevideas_B_verifier | episode_done | episode=dev_N02_normal; run=1; wall_s=10.0; calls=1; unusable=0 |
| 2026-10-19 18:27:43 | bevideas_B_verifier | batch_end | status=all episodes done |
| 2026-10-19 18:27:44 | bevideas_B_notes | batch_start | command=scripts/benchmark.sh bevideas_B_notes dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --bev notes=on; git={"commit": "41e2bd0", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev": "notes=on", "bev_device": "npu"} |
| 2026-10-19 18:28:02 | bevideas_B_notes | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=53.1 |
| 2026-10-19 18:29:49 | bevideas_B_notes | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=99.5; group_top1=0.561; calls=32; unusable=0; bev_ideas={"notes": {"calls": 1, "failed": 0, "rejected": 0, "used": 1}} |
| 2026-10-19 18:30:22 | bevideas_B_notes | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=53.2 |
| 2026-10-19 18:33:01 | bevideas_B_notes | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=151.6; group_top1=0.625; calls=51; unusable=0 |
| 2026-10-19 18:33:34 | bevideas_B_notes | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=54.8 |
| 2026-10-19 18:36:59 | bevideas_B_notes | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=196.6; group_top1=0.953; calls=66; unusable=0; bev_ideas={"notes": {"calls": 1, "failed": 0, "rejected": 0, "used": 1}} |
| 2026-10-19 18:37:32 | bevideas_B_notes | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=56.0 |
| 2026-10-19 18:38:54 | bevideas_B_notes | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=74.5; group_top1=1.0; calls=24; unusable=0 |
| 2026-10-19 18:39:27 | bevideas_B_notes | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=54.0 |
| 2026-10-19 18:41:14 | bevideas_B_notes | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=99.6; group_top1=0.451; calls=28; unusable=0; bev_ideas={"notes": {"calls": 1, "failed": 0, "rejected": 0, "used": 1}} |
| 2026-10-19 18:41:47 | bevideas_B_notes | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=54.4 |
| 2026-10-19 18:44:58 | bevideas_B_notes | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=182.6; group_top1=0.429; calls=58; unusable=0 |
| 2026-10-19 18:45:31 | bevideas_B_notes | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=56.7 |
| 2026-10-19 18:53:54 | bevideas_B_notes | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=494.8; group_top1=0.804; calls=135; unusable=0; bev_ideas={"notes": {"calls": 1, "failed": 0, "rejected": 0, "used": 1}} |
| 2026-10-19 18:54:27 | bevideas_B_notes | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=57.1 |
| 2026-10-19 18:57:45 | bevideas_B_notes | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=190.6; group_top1=0.939; calls=56; unusable=0; bev_ideas={"notes": {"calls": 1, "failed": 0, "rejected": 0, "used": 1}} |
| 2026-10-19 18:58:18 | bevideas_B_notes | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=56.7 |
| 2026-10-19 18:58:33 | bevideas_B_notes | episode_done | episode=dev_N01_normal; run=1; wall_s=7.0; calls=0; unusable=0 |
| 2026-10-19 18:58:46 | bevideas_B_notes | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=54.4 |
| 2026-10-19 18:59:04 | bevideas_B_notes | episode_done | episode=dev_N02_normal; run=1; wall_s=10.0; calls=1; unusable=0 |
| 2026-10-19 18:59:05 | bevideas_B_notes | batch_end | status=all episodes done |
| 2026-10-19 18:59:06 | bevideas_B_skip | batch_start | command=scripts/benchmark.sh bevideas_B_skip dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --bev clear_skip=on; git={"commit": "41e2bd0", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev": "clear_skip=on", "bev_device": "npu"} |
| 2026-10-19 18:59:24 | bevideas_B_skip | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=53.5 |
| 2026-10-19 19:01:22 | bevideas_B_skip | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=110.6; group_top1=0.614; calls=31; unusable=0 |
| 2026-10-19 19:01:55 | bevideas_B_skip | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=54.0 |
| 2026-10-19 19:04:19 | bevideas_B_skip | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=136.1; group_top1=0.625; calls=46; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 7}} |
| 2026-10-19 19:04:52 | bevideas_B_skip | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=55.2 |
| 2026-10-19 19:08:08 | bevideas_B_skip | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=188.1; group_top1=0.953; calls=60; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 11}} |
| 2026-10-19 19:08:41 | bevideas_B_skip | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=56.3 |
| 2026-10-19 19:09:49 | bevideas_B_skip | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=60.5; group_top1=1.0; calls=19; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 16}} |
| 2026-10-19 19:10:22 | bevideas_B_skip | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=54.8 |
| 2026-10-19 19:12:06 | bevideas_B_skip | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=95.5; group_top1=0.471; calls=25; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 2}} |
| 2026-10-19 19:12:39 | bevideas_B_skip | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=54.4 |
| 2026-10-19 19:15:51 | bevideas_B_skip | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=184.6; group_top1=0.429; calls=58; unusable=0 |
| 2026-10-19 19:16:24 | bevideas_B_skip | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=56.3 |
| 2026-10-19 19:22:35 | bevideas_B_skip | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=362.8; group_top1=0.804; calls=99; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 52}} |
| 2026-10-19 19:23:08 | bevideas_B_skip | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=56.7 |
| 2026-10-19 19:25:51 | bevideas_B_skip | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=156.1; group_top1=0.939; calls=45; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 30}} |
| 2026-10-19 19:26:24 | bevideas_B_skip | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=56.7 |
| 2026-10-19 19:26:39 | bevideas_B_skip | episode_done | episode=dev_N01_normal; run=1; wall_s=6.5; calls=0; unusable=0 |
| 2026-10-19 19:26:52 | bevideas_B_skip | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=54.3 |
| 2026-10-19 19:27:10 | bevideas_B_skip | episode_done | episode=dev_N02_normal; run=1; wall_s=10.0; calls=1; unusable=0 |
| 2026-10-19 19:27:11 | bevideas_B_skip | batch_end | status=all episodes done |
| 2026-10-19 19:27:12 | bevideas_A2 | batch_start | command=scripts/benchmark.sh bevideas_A2 dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml; git={"commit": "41e2bd0", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-10-19 19:27:29 | bevideas_A2 | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=53.6 |
| 2026-10-19 19:29:24 | bevideas_A2 | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=106.6; group_top1=0.561; calls=31; unusable=0 |
| 2026-10-19 19:29:54 | bevideas_A2 | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=55.2 |
| 2026-10-19 19:32:35 | bevideas_A2 | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=152.6; group_top1=0.625; calls=51; unusable=0 |
| 2026-10-19 19:33:07 | bevideas_A2 | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=57.4 |
| 2026-10-19 19:36:40 | bevideas_A2 | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=205.6; group_top1=0.953; calls=65; unusable=0 |
| 2026-10-19 19:37:13 | bevideas_A2 | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=57.5 |
| 2026-10-19 19:38:38 | bevideas_A2 | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=77.0; group_top1=1.0; calls=24; unusable=0 |
| 2026-10-19 19:39:11 | bevideas_A2 | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=56.0 |
| 2026-10-19 19:41:05 | bevideas_A2 | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=105.5; group_top1=0.51; calls=27; unusable=0 |
| 2026-10-19 19:41:38 | bevideas_A2 | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=56.7 |
| 2026-10-19 19:44:54 | bevideas_A2 | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=189.1; group_top1=0.429; calls=58; unusable=0 |
| 2026-10-19 19:45:27 | bevideas_A2 | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=57.9 |
| 2026-10-19 19:54:09 | bevideas_A2 | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=513.3; group_top1=0.804; calls=134; unusable=0 |
| 2026-10-19 19:55:01 | bevideas_A2 | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=56.3 |
| 2026-10-19 19:58:25 | bevideas_A2 | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=196.1; group_top1=0.939; calls=56; unusable=0 |
| 2026-10-19 19:58:58 | bevideas_A2 | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=58.3 |
| 2026-10-19 19:59:13 | bevideas_A2 | episode_done | episode=dev_N01_normal; run=1; wall_s=7.0; calls=0; unusable=0 |
| 2026-10-19 19:59:27 | bevideas_A2 | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=56.0 |
| 2026-10-19 19:59:44 | bevideas_A2 | episode_done | episode=dev_N02_normal; run=1; wall_s=10.0; calls=1; unusable=0 |
| 2026-10-19 19:59:46 | bevideas_A2 | batch_end | status=all episodes done |
| 2026-10-21 00:23:05 | bevideas_C_combo_r1 | batch_start | command=scripts/benchmark.sh bevideas_C_combo_r1 dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --bev explain=on,clear_skip=on,verifier=on --plain; git={"commit": "4c527f8", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev": "explain=on,clear_skip=on,verifier=on", "bev_device": "npu"} |
| 2026-10-21 00:23:23 | bevideas_C_combo_r1 | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=46.1 |
| 2026-10-21 00:24:35 | bevideas_C_combo_r1 | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=63.5; group_top1=0.509; calls=62; unusable=0; bev_ideas={"explain": {"calls": 31, "failed": 0, "rejected": 0, "used": 31}} |
| 2026-10-21 00:25:06 | bevideas_C_combo_r1 | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=48.6 |
| 2026-10-21 00:26:36 | bevideas_C_combo_r1 | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=81.5; group_top1=0.625; calls=105; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 4}, "explain": {"calls": 36, "failed": 0, "rejected": 0, "used": 36}, "verifier": {"calls": 22, "failed": 0, "rejected": 0, "used": 11}} |
| 2026-10-21 00:27:06 | bevideas_C_combo_r1 | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=49.0 |
| 2026-10-21 00:29:00 | bevideas_C_combo_r1 | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=105.5; group_top1=0.953; calls=120; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 11}, "explain": {"calls": 53, "failed": 0, "rejected": 0, "used": 53}, "verifier": {"calls": 7, "failed": 0, "rejected": 0, "used": 7}} |
| 2026-10-21 00:29:50 | bevideas_C_combo_r1 | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=47.8 |
| 2026-10-21 00:30:33 | bevideas_C_combo_r1 | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=35.5; group_top1=1.0; calls=39; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 15}, "explain": {"calls": 19, "failed": 0, "rejected": 0, "used": 19}} |
| 2026-10-21 00:31:04 | bevideas_C_combo_r1 | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=48.2 |
| 2026-10-21 00:32:09 | bevideas_C_combo_r1 | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=57.5; group_top1=0.549; calls=50; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 2}, "explain": {"calls": 25, "failed": 0, "rejected": 0, "used": 25}} |
| 2026-10-21 00:32:40 | bevideas_C_combo_r1 | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=49.0 |
| 2026-10-21 00:34:19 | bevideas_C_combo_r1 | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=90.5; group_top1=0.597; calls=117; unusable=0; bev_ideas={"explain": {"calls": 42, "failed": 0, "rejected": 0, "used": 42}, "verifier": {"calls": 21, "failed": 0, "rejected": 0, "used": 12}} |
| 2026-10-21 00:35:09 | bevideas_C_combo_r1 | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=49.0 |
| 2026-10-21 00:39:31 | bevideas_C_combo_r1 | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=253.6; group_top1=0.804; calls=227; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 36}, "explain": {"calls": 105, "failed": 0, "rejected": 0, "used": 105}, "verifier": {"calls": 9, "failed": 0, "rejected": 0, "used": 7}} |
| 2026-10-21 00:40:40 | bevideas_C_combo_r1 | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=50.5 |
| 2026-10-21 00:42:31 | bevideas_C_combo_r1 | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=102.6; group_top1=0.939; calls=90; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 31}, "explain": {"calls": 45, "failed": 0, "rejected": 0, "used": 45}} |
| 2026-10-21 00:43:40 | bevideas_C_combo_r1 | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=50.5 |
| 2026-10-21 00:43:55 | bevideas_C_combo_r1 | episode_done | episode=dev_N01_normal; run=1; wall_s=7.0; calls=0; unusable=0 |
| 2026-10-21 00:44:07 | bevideas_C_combo_r1 | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=50.5 |
| 2026-10-21 00:44:24 | bevideas_C_combo_r1 | episode_done | episode=dev_N02_normal; run=1; wall_s=8.5; calls=2; unusable=0; bev_ideas={"explain": {"calls": 1, "failed": 0, "rejected": 0, "used": 1}} |
| 2026-10-21 00:44:25 | bevideas_C_combo_r1 | batch_end | status=all episodes done |
| 2026-10-21 00:54:46 | bevideas_B_explain_bevcpu | batch_start | command=scripts/benchmark.sh bevideas_B_explain_bevcpu dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --bev explain=on --bev-device cpu --plain; git={"commit": "4c527f8", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev": "explain=on", "bev_device": "cpu"} |
| 2026-10-21 00:55:11 | bevideas_B_explain_bevcpu | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=38.2 |
| 2026-10-21 00:56:48 | bevideas_B_explain_bevcpu | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=90.0; group_top1=0.509; calls=62; unusable=0; bev_ideas={"explain": {"calls": 31, "failed": 0, "rejected": 0, "used": 31}} |
| 2026-10-21 00:58:56 | bevideas_B_explain_bevcpu | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=41.1 |
| 2026-10-21 01:01:49 | bevideas_B_explain_bevcpu | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=165.1; group_top1=0.625; calls=91; unusable=0; bev_ideas={"explain": {"calls": 40, "failed": 0, "rejected": 0, "used": 40}} |
| 2026-10-21 01:06:13 | bevideas_B_explain_bevcpu | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=41.3 |
| 2026-10-21 01:09:12 | bevideas_B_explain_bevcpu | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=171.6; group_top1=0.945; calls=124; unusable=0; bev_ideas={"explain": {"calls": 58, "failed": 0, "rejected": 0, "used": 58}} |
| 2026-10-21 01:13:16 | bevideas_B_explain_bevcpu | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=41.1 |
| 2026-10-21 01:14:13 | bevideas_B_explain_bevcpu | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=48.5; group_top1=1.0; calls=47; unusable=0; bev_ideas={"explain": {"calls": 23, "failed": 0, "rejected": 0, "used": 23}} |
| 2026-10-21 01:16:21 | bevideas_B_explain_bevcpu | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=40.9 |
| 2026-10-21 01:18:03 | bevideas_B_explain_bevcpu | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=94.0; group_top1=0.569; calls=54; unusable=0; bev_ideas={"explain": {"calls": 27, "failed": 0, "rejected": 0, "used": 27}} |
| 2026-10-21 01:21:28 | bevideas_B_explain_bevcpu | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=41.1 |
| 2026-10-21 01:24:00 | bevideas_B_explain_bevcpu | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=143.6; group_top1=0.597; calls=96; unusable=0; bev_ideas={"explain": {"calls": 42, "failed": 0, "rejected": 0, "used": 42}} |
| 2026-10-21 01:28:24 | bevideas_B_explain_bevcpu | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=41.1 |
| 2026-10-21 01:38:33 | bevideas_B_explain_bevcpu | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=601.2; group_top1=0.804; calls=261; unusable=0; bev_ideas={"explain": {"calls": 127, "failed": 0, "rejected": 0, "used": 127}} |
| 2026-10-21 01:44:52 | bevideas_B_explain_bevcpu | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=40.7 |
| 2026-10-21 01:49:00 | bevideas_B_explain_bevcpu | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=239.1; group_top1=0.939; calls=112; unusable=0; bev_ideas={"explain": {"calls": 56, "failed": 0, "rejected": 0, "used": 56}} |
| 2026-10-21 01:54:21 | bevideas_B_explain_bevcpu | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=41.3 |
| 2026-10-21 01:54:36 | bevideas_B_explain_bevcpu | episode_done | episode=dev_N01_normal; run=1; wall_s=6.5; calls=0; unusable=0 |
| 2026-10-21 01:55:07 | bevideas_B_explain_bevcpu | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=40.3 |
| 2026-10-21 01:55:23 | bevideas_B_explain_bevcpu | episode_done | episode=dev_N02_normal; run=1; wall_s=8.5; calls=2; unusable=0; bev_ideas={"explain": {"calls": 1, "failed": 0, "rejected": 0, "used": 1}} |
| 2026-10-21 01:55:26 | bevideas_B_explain_bevcpu | batch_end | status=all episodes done |
| 2026-10-21 02:05:39 | bevideas_C_combo_r2 | batch_start | command=scripts/benchmark.sh bevideas_C_combo_r2 dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --bev explain=on,clear_skip=on,verifier=on --plain; git={"commit": "4c527f8", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev": "explain=on,clear_skip=on,verifier=on", "bev_device": "npu"} |
| 2026-10-21 02:05:56 | bevideas_C_combo_r2 | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=36.8 |
| 2026-10-21 02:07:08 | bevideas_C_combo_r2 | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=64.0; group_top1=0.509; calls=62; unusable=0; bev_ideas={"explain": {"calls": 31, "failed": 0, "rejected": 0, "used": 31}} |
| 2026-10-21 02:08:18 | bevideas_C_combo_r2 | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=40.5 |
| 2026-10-21 02:09:48 | bevideas_C_combo_r2 | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=81.5; group_top1=0.625; calls=105; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 4}, "explain": {"calls": 36, "failed": 0, "rejected": 0, "used": 36}, "verifier": {"calls": 22, "failed": 0, "rejected": 0, "used": 11}} |
| 2026-10-21 02:12:14 | bevideas_C_combo_r2 | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=41.3 |
| 2026-10-21 02:14:06 | bevideas_C_combo_r2 | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=103.5; group_top1=0.953; calls=120; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 10}, "explain": {"calls": 53, "failed": 0, "rejected": 0, "used": 53}, "verifier": {"calls": 7, "failed": 0, "rejected": 0, "used": 7}} |
| 2026-10-21 02:18:08 | bevideas_C_combo_r2 | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=41.3 |
| 2026-10-21 02:18:51 | bevideas_C_combo_r2 | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=35.0; group_top1=1.0; calls=39; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 15}, "explain": {"calls": 19, "failed": 0, "rejected": 0, "used": 19}} |
| 2026-10-21 02:20:58 | bevideas_C_combo_r2 | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=41.3 |
| 2026-10-21 02:22:03 | bevideas_C_combo_r2 | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=56.5; group_top1=0.549; calls=50; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 2}, "explain": {"calls": 25, "failed": 0, "rejected": 0, "used": 25}} |
| 2026-10-21 02:24:49 | bevideas_C_combo_r2 | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=40.9 |
| 2026-10-21 02:26:25 | bevideas_C_combo_r2 | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=88.5; group_top1=0.597; calls=117; unusable=0; bev_ideas={"explain": {"calls": 42, "failed": 0, "rejected": 0, "used": 42}, "verifier": {"calls": 21, "failed": 0, "rejected": 0, "used": 12}} |
| 2026-10-21 02:29:49 | bevideas_C_combo_r2 | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=41.3 |
| 2026-10-21 02:34:07 | bevideas_C_combo_r2 | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=249.6; group_top1=0.804; calls=228; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 36}, "explain": {"calls": 106, "failed": 0, "rejected": 0, "used": 106}, "verifier": {"calls": 9, "failed": 0, "rejected": 0, "used": 7}} |
| 2026-10-21 02:39:45 | bevideas_C_combo_r2 | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=41.3 |
| 2026-10-21 02:41:31 | bevideas_C_combo_r2 | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=98.0; group_top1=0.939; calls=90; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 31}, "explain": {"calls": 45, "failed": 0, "rejected": 0, "used": 45}} |
| 2026-10-21 02:45:34 | bevideas_C_combo_r2 | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=41.3 |
| 2026-10-21 02:45:49 | bevideas_C_combo_r2 | episode_done | episode=dev_N01_normal; run=1; wall_s=6.5; calls=0; unusable=0 |
| 2026-10-21 02:46:19 | bevideas_C_combo_r2 | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=41.3 |
| 2026-10-21 02:46:36 | bevideas_C_combo_r2 | episode_done | episode=dev_N02_normal; run=1; wall_s=8.0; calls=2; unusable=0; bev_ideas={"explain": {"calls": 1, "failed": 0, "rejected": 0, "used": 1}} |
| 2026-10-21 02:46:37 | bevideas_C_combo_r2 | batch_end | status=all episodes done |
| 2026-10-21 02:56:46 | bevideas_C_combo_r3 | batch_start | command=scripts/benchmark.sh bevideas_C_combo_r3 dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --bev explain=on,clear_skip=on,verifier=on --plain; git={"commit": "4c527f8", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev": "explain=on,clear_skip=on,verifier=on", "bev_device": "npu"} |
| 2026-10-21 02:57:04 | bevideas_C_combo_r3 | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=37.6 |
| 2026-10-21 02:58:15 | bevideas_C_combo_r3 | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=63.0; group_top1=0.509; calls=62; unusable=0; bev_ideas={"explain": {"calls": 31, "failed": 0, "rejected": 0, "used": 31}} |
| 2026-10-21 02:59:24 | bevideas_C_combo_r3 | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=41.7 |
| 2026-10-21 03:00:53 | bevideas_C_combo_r3 | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=81.5; group_top1=0.625; calls=105; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 4}, "explain": {"calls": 36, "failed": 0, "rejected": 0, "used": 36}, "verifier": {"calls": 22, "failed": 0, "rejected": 0, "used": 11}} |
| 2026-10-21 03:03:00 | bevideas_C_combo_r3 | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=42.4 |
| 2026-10-21 03:04:53 | bevideas_C_combo_r3 | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=104.5; group_top1=0.953; calls=120; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 10}, "explain": {"calls": 53, "failed": 0, "rejected": 0, "used": 53}, "verifier": {"calls": 7, "failed": 0, "rejected": 0, "used": 7}} |
| 2026-10-21 03:07:58 | bevideas_C_combo_r3 | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=42.4 |
| 2026-10-21 03:08:41 | bevideas_C_combo_r3 | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=35.0; group_top1=1.0; calls=39; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 15}, "explain": {"calls": 19, "failed": 0, "rejected": 0, "used": 19}} |
| 2026-10-21 03:10:48 | bevideas_C_combo_r3 | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=42.4 |
| 2026-10-21 03:11:52 | bevideas_C_combo_r3 | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=56.5; group_top1=0.549; calls=50; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 2}, "explain": {"calls": 25, "failed": 0, "rejected": 0, "used": 25}} |
| 2026-10-21 03:13:59 | bevideas_C_combo_r3 | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=42.0 |
| 2026-10-21 03:15:35 | bevideas_C_combo_r3 | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=88.5; group_top1=0.597; calls=117; unusable=0; bev_ideas={"explain": {"calls": 42, "failed": 0, "rejected": 0, "used": 42}, "verifier": {"calls": 21, "failed": 0, "rejected": 0, "used": 12}} |
| 2026-10-21 03:18:20 | bevideas_C_combo_r3 | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=42.0 |
| 2026-10-21 03:22:34 | bevideas_C_combo_r3 | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=245.1; group_top1=0.804; calls=223; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 36}, "explain": {"calls": 103, "failed": 0, "rejected": 0, "used": 103}, "verifier": {"calls": 9, "failed": 0, "rejected": 0, "used": 7}} |
| 2026-10-21 03:27:15 | bevideas_C_combo_r3 | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=42.4 |
| 2026-10-21 03:29:01 | bevideas_C_combo_r3 | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=98.5; group_top1=0.939; calls=90; unusable=0; bev_ideas={"clear_skip": {"calls": 0, "failed": 0, "rejected": 0, "used": 31}, "explain": {"calls": 45, "failed": 0, "rejected": 0, "used": 45}} |
| 2026-10-21 03:32:08 | bevideas_C_combo_r3 | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=42.4 |
| 2026-10-21 03:32:23 | bevideas_C_combo_r3 | episode_done | episode=dev_N01_normal; run=1; wall_s=6.5; calls=0; unusable=0 |
| 2026-10-21 03:32:56 | bevideas_C_combo_r3 | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=42.0 |
| 2026-10-21 03:33:12 | bevideas_C_combo_r3 | episode_done | episode=dev_N02_normal; run=1; wall_s=8.5; calls=2; unusable=0; bev_ideas={"explain": {"calls": 1, "failed": 0, "rejected": 0, "used": 1}} |
| 2026-10-21 03:33:14 | bevideas_C_combo_r3 | batch_end | status=all episodes done |
| 2026-10-21 03:43:22 | bevideas_A3 | batch_start | command=scripts/benchmark.sh bevideas_A3 dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --plain; git={"commit": "4c527f8", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-10-21 03:43:42 | bevideas_A3 | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=37.4 |
| 2026-10-21 03:45:29 | bevideas_A3 | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=98.5; group_top1=0.561; calls=31; unusable=0 |
| 2026-10-21 03:47:55 | bevideas_A3 | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=42.0 |
| 2026-10-21 03:50:23 | bevideas_A3 | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=140.1; group_top1=0.625; calls=51; unusable=0 |
| 2026-10-21 03:54:26 | bevideas_A3 | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=41.7 |
| 2026-10-21 03:57:41 | bevideas_A3 | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=187.1; group_top1=0.953; calls=65; unusable=0 |
| 2026-10-21 04:02:41 | bevideas_A3 | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=41.8 |
| 2026-10-21 04:03:58 | bevideas_A3 | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=68.5; group_top1=1.0; calls=24; unusable=0 |
| 2026-10-21 04:06:44 | bevideas_A3 | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=42.0 |
| 2026-10-21 04:08:25 | bevideas_A3 | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=93.5; group_top1=0.471; calls=27; unusable=0 |
| 2026-10-21 04:11:49 | bevideas_A3 | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=42.0 |
| 2026-10-21 04:14:52 | bevideas_A3 | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=174.1; group_top1=0.429; calls=58; unusable=0 |
| 2026-10-21 04:19:52 | bevideas_A3 | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=41.7 |
| 2026-10-21 04:28:01 | bevideas_A3 | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=480.2; group_top1=0.804; calls=134; unusable=0 |
| 2026-10-21 04:33:59 | bevideas_A3 | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=42.0 |
| 2026-10-21 04:37:04 | bevideas_A3 | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=177.1; group_top1=0.939; calls=56; unusable=0 |
| 2026-10-21 04:42:24 | bevideas_A3 | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=41.7 |
| 2026-10-21 04:42:38 | bevideas_A3 | episode_done | episode=dev_N01_normal; run=1; wall_s=6.5; calls=0; unusable=0 |
| 2026-10-21 04:43:09 | bevideas_A3 | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=42.0 |
| 2026-10-21 04:43:26 | bevideas_A3 | episode_done | episode=dev_N02_normal; run=1; wall_s=9.5; calls=1; unusable=0 |
| 2026-10-21 04:43:27 | bevideas_A3 | batch_end | status=all episodes done |
| 2026-10-21 04:53:36 | bevideas_A_soak | batch_start | command=scripts/benchmark.sh bevideas_A_soak dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --cool-max 0 --plain; git={"commit": "4c527f8", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-10-21 04:53:54 | bevideas_A_soak | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=37.8 |
| 2026-10-21 04:55:40 | bevideas_A_soak | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=98.0; group_top1=0.561; calls=31; unusable=0 |
| 2026-10-21 04:55:52 | bevideas_A_soak | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=54.0 |
| 2026-10-21 04:58:24 | bevideas_A_soak | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=144.1; group_top1=0.625; calls=51; unusable=0 |
| 2026-10-21 04:58:35 | bevideas_A_soak | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=59.8 |
| 2026-10-21 05:02:05 | bevideas_A_soak | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=202.1; group_top1=0.953; calls=65; unusable=0 |
| 2026-10-21 05:02:19 | bevideas_A_soak | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=63.3 |
| 2026-10-21 05:03:46 | bevideas_A_soak | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=79.0; group_top1=1.0; calls=24; unusable=0 |
| 2026-10-21 05:04:00 | bevideas_A_soak | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=62.9 |
| 2026-10-21 05:05:55 | bevideas_A_soak | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=106.5; group_top1=0.451; calls=27; unusable=0 |
| 2026-10-21 05:06:08 | bevideas_A_soak | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=63.3 |
| 2026-10-21 05:09:31 | bevideas_A_soak | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=195.1; group_top1=0.429; calls=58; unusable=0 |
| 2026-10-21 05:09:43 | bevideas_A_soak | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=64.8 |
| 2026-10-21 05:18:33 | bevideas_A_soak | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=522.2; group_top1=0.804; calls=134; unusable=0 |
| 2026-10-21 05:18:47 | bevideas_A_soak | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=64.8 |
| 2026-10-21 05:22:17 | bevideas_A_soak | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=202.1; group_top1=0.939; calls=56; unusable=0 |
| 2026-10-21 05:22:30 | bevideas_A_soak | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=64.8 |
| 2026-10-21 05:22:45 | bevideas_A_soak | episode_done | episode=dev_N01_normal; run=1; wall_s=6.5; calls=0; unusable=0 |
| 2026-10-21 05:22:59 | bevideas_A_soak | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=59.8 |
| 2026-10-21 05:23:15 | bevideas_A_soak | episode_done | episode=dev_N02_normal; run=1; wall_s=9.5; calls=1; unusable=0 |
| 2026-10-21 05:23:16 | bevideas_A_soak | batch_end | status=all episodes done |
| 2026-10-21 05:50:44 | bevideas_A_meas | batch_start | command=scripts/benchmark.sh bevideas_A_meas dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --plain; git={"commit": "4c527f8", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-10-21 05:51:01 | bevideas_A_meas | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=36.8 |
| 2026-10-21 05:52:47 | bevideas_A_meas | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=98.0; group_top1=0.561; calls=31; unusable=0 |
| 2026-10-21 05:55:13 | bevideas_A_meas | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=40.5 |
| 2026-10-21 05:57:40 | bevideas_A_meas | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=139.6; group_top1=0.625; calls=51; unusable=0 |
| 2026-10-21 06:03:02 | bevideas_A_meas | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=40.9 |
| 2026-10-21 06:06:15 | bevideas_A_meas | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=185.6; group_top1=0.953; calls=65; unusable=0 |
| 2026-10-21 06:11:55 | bevideas_A_meas | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=40.1 |
| 2026-10-21 06:13:13 | bevideas_A_meas | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=69.0; group_top1=1.0; calls=24; unusable=0 |
| 2026-10-21 06:16:37 | bevideas_A_meas | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=40.9 |
| 2026-10-21 06:18:20 | bevideas_A_meas | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=95.5; group_top1=0.471; calls=27; unusable=0 |
| 2026-10-21 06:22:02 | bevideas_A_meas | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=40.9 |
| 2026-10-21 06:25:02 | bevideas_A_meas | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=171.6; group_top1=0.429; calls=58; unusable=0 |
| 2026-10-21 06:30:02 | bevideas_A_meas | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=40.9 |
| 2026-10-21 06:38:03 | bevideas_A_meas | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=472.2; group_top1=0.804; calls=134; unusable=0 |
| 2026-10-21 06:44:20 | bevideas_A_meas | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=40.9 |
| 2026-10-21 06:47:21 | bevideas_A_meas | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=173.1; group_top1=0.939; calls=56; unusable=0 |
| 2026-10-21 06:52:21 | bevideas_A_meas | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=40.5 |
| 2026-10-21 06:52:36 | bevideas_A_meas | episode_done | episode=dev_N01_normal; run=1; wall_s=6.5; calls=0; unusable=0 |
| 2026-10-21 06:53:25 | bevideas_A_meas | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=40.9 |
| 2026-10-21 06:53:42 | bevideas_A_meas | episode_done | episode=dev_N02_normal; run=1; wall_s=9.5; calls=1; unusable=0 |
| 2026-10-21 06:53:43 | bevideas_A_meas | batch_end | status=all episodes done |
| 2026-10-21 07:03:52 | bevideas_B_explain_meas | batch_start | command=scripts/benchmark.sh bevideas_B_explain_meas dev_A01_fcv_seize dev_A02_fcv_seize_fast dev_B01_tube_leak dev_B02_tube_leak_fast dev_C01_wet_coal dev_C02_feeder_trip dev_D01_high_cv_coal dev_D03_high_cv_severe dev_N01_normal dev_N02_normal --overlay configs/bev_ideas.yaml --bev explain=on --plain; git={"commit": "4c527f8", "branch": "bev-ideas", "uncommitted_changes": false}; episodes=10; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev": "explain=on", "bev_device": "npu"} |
| 2026-10-21 07:04:10 | bevideas_B_explain_meas | episode_start | episode=dev_A01_fcv_seize; run=1; stem=dev_A01_fcv_seize_multi; chip_c=36.8 |
| 2026-10-21 07:05:21 | bevideas_B_explain_meas | episode_done | episode=dev_A01_fcv_seize; run=1; wall_s=63.0; group_top1=0.509; calls=62; unusable=0; bev_ideas={"explain": {"calls": 31, "failed": 0, "rejected": 0, "used": 31}} |
| 2026-10-21 07:06:30 | bevideas_B_explain_meas | episode_start | episode=dev_A02_fcv_seize_fast; run=1; stem=dev_A02_fcv_seize_fast_multi; chip_c=40.9 |
| 2026-10-21 07:08:18 | bevideas_B_explain_meas | episode_done | episode=dev_A02_fcv_seize_fast; run=1; wall_s=100.0; group_top1=0.625; calls=91; unusable=0; bev_ideas={"explain": {"calls": 40, "failed": 0, "rejected": 0, "used": 40}} |
| 2026-10-21 07:12:21 | bevideas_B_explain_meas | episode_start | episode=dev_B01_tube_leak; run=1; stem=dev_B01_tube_leak_multi; chip_c=40.5 |
| 2026-10-21 07:14:34 | bevideas_B_explain_meas | episode_done | episode=dev_B01_tube_leak; run=1; wall_s=124.6; group_top1=0.945; calls=124; unusable=0; bev_ideas={"explain": {"calls": 58, "failed": 0, "rejected": 0, "used": 58}} |
| 2026-10-21 07:18:55 | bevideas_B_explain_meas | episode_start | episode=dev_B02_tube_leak_fast; run=1; stem=dev_B02_tube_leak_fast_multi; chip_c=40.9 |
| 2026-10-21 07:19:43 | bevideas_B_explain_meas | episode_done | episode=dev_B02_tube_leak_fast; run=1; wall_s=40.5; group_top1=1.0; calls=47; unusable=0; bev_ideas={"explain": {"calls": 23, "failed": 0, "rejected": 0, "used": 23}} |
| 2026-10-21 07:22:11 | bevideas_B_explain_meas | episode_start | episode=dev_C01_wet_coal; run=1; stem=dev_C01_wet_coal_multi; chip_c=40.9 |
| 2026-10-21 07:23:19 | bevideas_B_explain_meas | episode_done | episode=dev_C01_wet_coal; run=1; wall_s=60.0; group_top1=0.549; calls=54; unusable=0; bev_ideas={"explain": {"calls": 27, "failed": 0, "rejected": 0, "used": 27}} |
| 2026-10-21 07:26:43 | bevideas_B_explain_meas | episode_start | episode=dev_C02_feeder_trip; run=1; stem=dev_C02_feeder_trip_multi; chip_c=40.1 |
| 2026-10-21 07:28:34 | bevideas_B_explain_meas | episode_done | episode=dev_C02_feeder_trip; run=1; wall_s=102.5; group_top1=0.597; calls=96; unusable=0; bev_ideas={"explain": {"calls": 42, "failed": 0, "rejected": 0, "used": 42}} |
| 2026-10-21 07:32:36 | bevideas_B_explain_meas | episode_start | episode=dev_D01_high_cv_coal; run=1; stem=dev_D01_high_cv_coal_multi; chip_c=40.9 |
| 2026-10-21 07:37:52 | bevideas_B_explain_meas | episode_done | episode=dev_D01_high_cv_coal; run=1; wall_s=307.1; group_top1=0.804; calls=261; unusable=0; bev_ideas={"explain": {"calls": 127, "failed": 0, "rejected": 0, "used": 127}} |
| 2026-10-21 07:43:50 | bevideas_B_explain_meas | episode_start | episode=dev_D03_high_cv_severe; run=1; stem=dev_D03_high_cv_severe_multi; chip_c=40.9 |
| 2026-10-21 07:46:00 | bevideas_B_explain_meas | episode_done | episode=dev_D03_high_cv_severe; run=1; wall_s=122.1; group_top1=0.939; calls=112; unusable=0; bev_ideas={"explain": {"calls": 56, "failed": 0, "rejected": 0, "used": 56}} |
| 2026-10-21 07:50:02 | bevideas_B_explain_meas | episode_start | episode=dev_N01_normal; run=1; stem=dev_N01_normal_multi; chip_c=40.9 |
| 2026-10-21 07:50:17 | bevideas_B_explain_meas | episode_done | episode=dev_N01_normal; run=1; wall_s=6.5; calls=0; unusable=0 |
| 2026-10-21 07:50:48 | bevideas_B_explain_meas | episode_start | episode=dev_N02_normal; run=1; stem=dev_N02_normal_multi; chip_c=40.9 |
| 2026-10-21 07:51:04 | bevideas_B_explain_meas | episode_done | episode=dev_N02_normal; run=1; wall_s=8.0; calls=2; unusable=0; bev_ideas={"explain": {"calls": 1, "failed": 0, "rejected": 0, "used": 1}} |
| 2026-10-21 07:51:05 | bevideas_B_explain_meas | batch_end | status=all episodes done |
| 2026-11-12 14:23:42 | m6_new_r1 | batch_start | command=scripts/benchmark.sh m6_new_r1 dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "5a13cdd", "branch": "nd-paper", "uncommitted_changes": false}; episodes=18; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-12 14:24:05 | m6_new_r1 | episode_start | episode=dev_A03_bfp_suction; run=1; stem=dev_A03_bfp_suction_multi; chip_c=38.2 |
| 2026-11-12 14:27:03 | m6_new_r1 | episode_done | episode=dev_A03_bfp_suction; run=1; wall_s=169.8; group_top1=0.452; calls=68; unusable=0 |
| 2026-11-12 14:29:10 | m6_new_r1 | episode_start | episode=dev_A04_strainer_choke; run=1; stem=dev_A04_strainer_choke_multi; chip_c=40.9 |
| 2026-11-12 14:31:44 | m6_new_r1 | episode_done | episode=dev_A04_strainer_choke; run=1; wall_s=145.6; calls=49; unusable=0 |
| 2026-11-12 14:34:30 | m6_new_r1 | episode_start | episode=dev_A05_fcv_caught; run=1; stem=dev_A05_fcv_caught_multi; chip_c=40.9 |
| 2026-11-12 14:36:01 | m6_new_r1 | episode_done | episode=dev_A05_fcv_caught; run=1; wall_s=83.1; group_top1=0.0; calls=29; unusable=0 |
| 2026-11-12 14:38:08 | m6_new_r1 | episode_start | episode=dev_A06_fcv_seize_repeat; run=1; stem=dev_A06_fcv_seize_repeat_multi; chip_c=40.3 |
| 2026-11-12 14:39:21 | m6_new_r1 | episode_done | episode=dev_A06_fcv_seize_repeat; run=1; wall_s=65.0; group_top1=0.034; calls=23; unusable=0 |
| 2026-11-12 14:41:28 | m6_new_r1 | episode_start | episode=dev_B03_tube_leak_slow; run=1; stem=dev_B03_tube_leak_slow_multi; chip_c=40.1 |
| 2026-11-12 14:47:22 | m6_new_r1 | episode_done | episode=dev_B03_tube_leak_slow; run=1; wall_s=345.5; group_top1=0.676; calls=111; unusable=0 |
| 2026-11-12 14:51:25 | m6_new_r1 | episode_start | episode=dev_B04_cbd_left_open; run=1; stem=dev_B04_cbd_left_open_multi; chip_c=40.9 |
| 2026-11-12 14:53:05 | m6_new_r1 | episode_done | episode=dev_B04_cbd_left_open; run=1; wall_s=92.7; calls=32; unusable=0 |
| 2026-11-12 14:55:12 | m6_new_r1 | episode_start | episode=dev_B05_tube_leak_repeat; run=1; stem=dev_B05_tube_leak_repeat_multi; chip_c=40.1 |
| 2026-11-12 14:58:18 | m6_new_r1 | episode_done | episode=dev_B05_tube_leak_repeat; run=1; wall_s=178.2; group_top1=1.0; calls=62; unusable=0 |
| 2026-11-12 15:01:23 | m6_new_r1 | episode_start | episode=dev_C03_wet_coal_mild; run=1; stem=dev_C03_wet_coal_mild_multi; chip_c=40.1 |
| 2026-11-12 15:02:41 | m6_new_r1 | episode_done | episode=dev_C03_wet_coal_mild; run=1; wall_s=69.5; group_top1=0.867; calls=19; unusable=0 |
| 2026-11-12 15:04:09 | m6_new_r1 | episode_start | episode=dev_C04_feeder_trip_caught; run=1; stem=dev_C04_feeder_trip_caught_multi; chip_c=40.9 |
| 2026-11-12 15:07:12 | m6_new_r1 | episode_done | episode=dev_C04_feeder_trip_caught; run=1; wall_s=174.8; group_top1=0.767; calls=58; unusable=0 |
| 2026-11-12 15:09:58 | m6_new_r1 | episode_start | episode=dev_C05_low_cv_coal; run=1; stem=dev_C05_low_cv_coal_multi; chip_c=39.9 |
| 2026-11-12 15:14:15 | m6_new_r1 | episode_done | episode=dev_C05_low_cv_coal; run=1; wall_s=248.9; group_top1=0.194; calls=80; unusable=0 |
| 2026-11-12 15:17:58 | m6_new_r1 | episode_start | episode=dev_C06_wet_coal_repeat; run=1; stem=dev_C06_wet_coal_repeat_multi; chip_c=40.1 |
| 2026-11-12 15:19:39 | m6_new_r1 | episode_done | episode=dev_C06_wet_coal_repeat; run=1; wall_s=92.2; group_top1=0.302; calls=27; unusable=0 |
| 2026-11-12 15:22:24 | m6_new_r1 | episode_start | episode=dev_D02_low_primary_air; run=1; stem=dev_D02_low_primary_air_multi; chip_c=40.1 |
| 2026-11-12 15:27:22 | m6_new_r1 | episode_done | episode=dev_D02_low_primary_air; run=1; wall_s=289.1; calls=85; unusable=0 |
| 2026-11-12 15:30:27 | m6_new_r1 | episode_start | episode=dev_D04_low_pa_caught; run=1; stem=dev_D04_low_pa_caught_multi; chip_c=40.5 |
| 2026-11-12 15:31:29 | m6_new_r1 | episode_done | episode=dev_D04_low_pa_caught; run=1; wall_s=54.2; calls=16; unusable=0 |
| 2026-11-12 15:33:36 | m6_new_r1 | episode_start | episode=dev_E01_fouling_drift; run=1; stem=dev_E01_fouling_drift_multi; chip_c=40.1 |
| 2026-11-12 15:33:52 | m6_new_r1 | episode_done | episode=dev_E01_fouling_drift; run=1; wall_s=7.1; calls=0; unusable=0 |
| 2026-11-12 15:34:03 | m6_new_r1 | episode_start | episode=dev_E02_fouling_drift; run=1; stem=dev_E02_fouling_drift_multi; chip_c=40.7 |
| 2026-11-12 15:34:19 | m6_new_r1 | episode_done | episode=dev_E02_fouling_drift; run=1; wall_s=7.1; calls=0; unusable=0 |
| 2026-11-12 15:34:31 | m6_new_r1 | episode_start | episode=dev_E03_fouling_drift; run=1; stem=dev_E03_fouling_drift_multi; chip_c=40.7 |
| 2026-11-12 15:34:49 | m6_new_r1 | episode_done | episode=dev_E03_fouling_drift; run=1; wall_s=10.1; calls=1; unusable=0 |
| 2026-11-12 15:35:20 | m6_new_r1 | episode_start | episode=dev_N03_normal; run=1; stem=dev_N03_normal_multi; chip_c=39.9 |
| 2026-11-12 15:35:34 | m6_new_r1 | episode_done | episode=dev_N03_normal; run=1; wall_s=6.5; calls=0; unusable=0 |
| 2026-11-12 15:35:46 | m6_new_r1 | episode_start | episode=dev_N04_normal; run=1; stem=dev_N04_normal_multi; chip_c=40.9 |
| 2026-11-12 15:36:07 | m6_new_r1 | episode_done | episode=dev_N04_normal; run=1; wall_s=12.6; calls=2; unusable=0 |
| 2026-11-12 15:36:10 | m6_new_r1 | batch_end | status=all episodes done |
| 2026-11-12 15:36:10 | m6_new_r2 | batch_start | command=scripts/benchmark.sh m6_new_r2 dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "c5b9cdd", "branch": "nd-paper", "uncommitted_changes": false}; episodes=18; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-12 15:36:33 | m6_new_r2 | episode_start | episode=dev_A03_bfp_suction; run=1; stem=dev_A03_bfp_suction_multi; chip_c=41.5 |
| 2026-11-12 15:39:38 | m6_new_r2 | episode_done | episode=dev_A03_bfp_suction; run=1; wall_s=176.7; group_top1=0.452; calls=68; unusable=0 |
| 2026-11-12 15:41:26 | m6_new_r2 | episode_start | episode=dev_A04_strainer_choke; run=1; stem=dev_A04_strainer_choke_multi; chip_c=44.0 |
| 2026-11-12 15:44:06 | m6_new_r2 | episode_done | episode=dev_A04_strainer_choke; run=1; wall_s=151.1; calls=49; unusable=0 |
| 2026-11-12 15:45:54 | m6_new_r2 | episode_start | episode=dev_A05_fcv_caught; run=1; stem=dev_A05_fcv_caught_multi; chip_c=44.8 |
| 2026-11-12 15:47:28 | m6_new_r2 | episode_done | episode=dev_A05_fcv_caught; run=1; wall_s=86.1; group_top1=0.0; calls=29; unusable=0 |
| 2026-11-12 15:48:57 | m6_new_r2 | episode_start | episode=dev_A06_fcv_seize_repeat; run=1; stem=dev_A06_fcv_seize_repeat_multi; chip_c=44.4 |
| 2026-11-12 15:50:11 | m6_new_r2 | episode_done | episode=dev_A06_fcv_seize_repeat; run=1; wall_s=66.5; group_top1=0.034; calls=23; unusable=0 |
| 2026-11-12 15:51:21 | m6_new_r2 | episode_start | episode=dev_B03_tube_leak_slow; run=1; stem=dev_B03_tube_leak_slow_multi; chip_c=44.6 |
| 2026-11-12 15:57:25 | m6_new_r2 | episode_done | episode=dev_B03_tube_leak_slow; run=1; wall_s=356.3; group_top1=0.676; calls=111; unusable=0 |
| 2026-11-12 15:59:52 | m6_new_r2 | episode_start | episode=dev_B04_cbd_left_open; run=1; stem=dev_B04_cbd_left_open_multi; chip_c=45.1 |
| 2026-11-12 16:01:37 | m6_new_r2 | episode_done | episode=dev_B04_cbd_left_open; run=1; wall_s=96.8; calls=32; unusable=0 |
| 2026-11-12 16:03:25 | m6_new_r2 | episode_start | episode=dev_B05_tube_leak_repeat; run=1; stem=dev_B05_tube_leak_repeat_multi; chip_c=44.6 |
| 2026-11-12 16:06:36 | m6_new_r2 | episode_done | episode=dev_B05_tube_leak_repeat; run=1; wall_s=183.0; group_top1=1.0; calls=62; unusable=0 |
| 2026-11-12 16:08:43 | m6_new_r2 | episode_start | episode=dev_C03_wet_coal_mild; run=1; stem=dev_C03_wet_coal_mild_multi; chip_c=44.8 |
| 2026-11-12 16:10:02 | m6_new_r2 | episode_done | episode=dev_C03_wet_coal_mild; run=1; wall_s=70.6; group_top1=0.867; calls=19; unusable=0 |
| 2026-11-12 16:11:11 | m6_new_r2 | episode_start | episode=dev_C04_feeder_trip_caught; run=1; stem=dev_C04_feeder_trip_caught_multi; chip_c=45.3 |
| 2026-11-12 16:14:20 | m6_new_r2 | episode_done | episode=dev_C04_feeder_trip_caught; run=1; wall_s=180.8; group_top1=0.767; calls=58; unusable=0 |
| 2026-11-12 16:16:28 | m6_new_r2 | episode_start | episode=dev_C05_low_cv_coal; run=1; stem=dev_C05_low_cv_coal_multi; chip_c=44.4 |
| 2026-11-12 16:20:55 | m6_new_r2 | episode_done | episode=dev_C05_low_cv_coal; run=1; wall_s=258.6; group_top1=0.194; calls=81; unusable=0 |
| 2026-11-12 16:23:22 | m6_new_r2 | episode_start | episode=dev_C06_wet_coal_repeat; run=1; stem=dev_C06_wet_coal_repeat_multi; chip_c=44.4 |
| 2026-11-12 16:25:07 | m6_new_r2 | episode_done | episode=dev_C06_wet_coal_repeat; run=1; wall_s=96.3; group_top1=0.302; calls=27; unusable=0 |
| 2026-11-12 16:26:38 | m6_new_r2 | episode_start | episode=dev_D02_low_primary_air; run=1; stem=dev_D02_low_primary_air_multi; chip_c=44.8 |
| 2026-11-12 16:31:54 | m6_new_r2 | episode_done | episode=dev_D02_low_primary_air; run=1; wall_s=308.9; calls=85; unusable=0 |
| 2026-11-12 16:34:20 | m6_new_r2 | episode_start | episode=dev_D04_low_pa_caught; run=1; stem=dev_D04_low_pa_caught_multi; chip_c=44.6 |
| 2026-11-12 16:35:26 | m6_new_r2 | episode_done | episode=dev_D04_low_pa_caught; run=1; wall_s=57.4; calls=16; unusable=0 |
| 2026-11-12 16:36:55 | m6_new_r2 | episode_start | episode=dev_E01_fouling_drift; run=1; stem=dev_E01_fouling_drift_multi; chip_c=44.0 |
| 2026-11-12 16:37:12 | m6_new_r2 | episode_done | episode=dev_E01_fouling_drift; run=1; wall_s=8.6; calls=0; unusable=0 |
| 2026-11-12 16:37:24 | m6_new_r2 | episode_start | episode=dev_E02_fouling_drift; run=1; stem=dev_E02_fouling_drift_multi; chip_c=44.4 |
| 2026-11-12 16:37:40 | m6_new_r2 | episode_done | episode=dev_E02_fouling_drift; run=1; wall_s=8.1; calls=0; unusable=0 |
| 2026-11-12 16:37:52 | m6_new_r2 | episode_start | episode=dev_E03_fouling_drift; run=1; stem=dev_E03_fouling_drift_multi; chip_c=44.2 |
| 2026-11-12 16:38:13 | m6_new_r2 | episode_done | episode=dev_E03_fouling_drift; run=1; wall_s=13.1; calls=1; unusable=0 |
| 2026-11-12 16:38:25 | m6_new_r2 | episode_start | episode=dev_N03_normal; run=1; stem=dev_N03_normal_multi; chip_c=44.4 |
| 2026-11-12 16:38:40 | m6_new_r2 | episode_done | episode=dev_N03_normal; run=1; wall_s=7.1; calls=0; unusable=0 |
| 2026-11-12 16:38:52 | m6_new_r2 | episode_start | episode=dev_N04_normal; run=1; stem=dev_N04_normal_multi; chip_c=43.2 |
| 2026-11-12 16:39:14 | m6_new_r2 | episode_done | episode=dev_N04_normal; run=1; wall_s=14.6; calls=2; unusable=0 |
| 2026-11-12 16:39:17 | m6_new_r2 | batch_end | status=all episodes done |
| 2026-11-12 16:41:21 | m6_new_r3 | batch_start | command=scripts/benchmark.sh m6_new_r3 dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "8b073f3", "branch": "nd-paper", "uncommitted_changes": false}; episodes=18; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-12 16:41:44 | m6_new_r3 | episode_start | episode=dev_A03_bfp_suction; run=1; stem=dev_A03_bfp_suction_multi; chip_c=39.5 |
| 2026-11-12 16:44:51 | m6_new_r3 | episode_done | episode=dev_A03_bfp_suction; run=1; wall_s=179.0; group_top1=0.452; calls=68; unusable=0 |
| 2026-11-12 16:47:56 | m6_new_r3 | episode_start | episode=dev_A04_strainer_choke; run=1; stem=dev_A04_strainer_choke_multi; chip_c=41.8 |
| 2026-11-12 16:50:41 | m6_new_r3 | episode_done | episode=dev_A04_strainer_choke; run=1; wall_s=156.7; calls=49; unusable=0 |
| 2026-11-12 16:53:46 | m6_new_r3 | episode_start | episode=dev_A05_fcv_caught; run=1; stem=dev_A05_fcv_caught_multi; chip_c=41.7 |
| 2026-11-12 16:55:21 | m6_new_r3 | episode_done | episode=dev_A05_fcv_caught; run=1; wall_s=86.7; group_top1=0.0; calls=29; unusable=0 |
| 2026-11-12 16:57:28 | m6_new_r3 | episode_start | episode=dev_A06_fcv_seize_repeat; run=1; stem=dev_A06_fcv_seize_repeat_multi; chip_c=41.3 |
| 2026-11-12 16:58:45 | m6_new_r3 | episode_done | episode=dev_A06_fcv_seize_repeat; run=1; wall_s=68.6; group_top1=0.034; calls=23; unusable=0 |
| 2026-11-12 17:00:14 | m6_new_r3 | episode_start | episode=dev_B03_tube_leak_slow; run=1; stem=dev_B03_tube_leak_slow_multi; chip_c=41.3 |
| 2026-11-12 17:02:22 | m6_new_r3 | episode_done | episode=dev_B03_tube_leak_slow; run=1; wall_s=125.1; group_top1=0.375; calls=241; unusable=241 |
| 2026-11-12 17:02:22 | m6_new_r3 | board_lost | episode=dev_B04_cbd_left_open |
| 2026-11-12 17:13:22 | m6_new_r3 | board_back | episode=dev_B04_cbd_left_open; waited_s=60 |
| 2026-11-12 17:14:02 | m6_new_r3 | episode_start | episode=dev_B04_cbd_left_open; run=1; stem=dev_B04_cbd_left_open_multi; chip_c=36.8 |
| 2026-11-12 17:15:41 | m6_new_r3 | episode_done | episode=dev_B04_cbd_left_open; run=1; wall_s=90.2; calls=32; unusable=0 |
| 2026-11-12 17:16:50 | m6_new_r3 | episode_start | episode=dev_B05_tube_leak_repeat; run=1; stem=dev_B05_tube_leak_repeat_multi; chip_c=41.3 |
| 2026-11-12 17:19:53 | m6_new_r3 | episode_done | episode=dev_B05_tube_leak_repeat; run=1; wall_s=174.9; group_top1=1.0; calls=62; unusable=0 |
| 2026-11-12 17:22:39 | m6_new_r3 | episode_start | episode=dev_C03_wet_coal_mild; run=1; stem=dev_C03_wet_coal_mild_multi; chip_c=41.3 |
| 2026-11-12 17:23:54 | m6_new_r3 | episode_done | episode=dev_C03_wet_coal_mild; run=1; wall_s=68.0; group_top1=0.867; calls=19; unusable=0 |
| 2026-11-12 17:25:42 | m6_new_r3 | episode_start | episode=dev_C04_feeder_trip_caught; run=1; stem=dev_C04_feeder_trip_caught_multi; chip_c=41.3 |
| 2026-11-12 17:28:45 | m6_new_r3 | episode_done | episode=dev_C04_feeder_trip_caught; run=1; wall_s=175.0; group_top1=0.767; calls=58; unusable=0 |
| 2026-11-12 17:31:12 | m6_new_r3 | episode_start | episode=dev_C05_low_cv_coal; run=1; stem=dev_C05_low_cv_coal_multi; chip_c=42.0 |
| 2026-11-12 17:35:25 | m6_new_r3 | episode_done | episode=dev_C05_low_cv_coal; run=1; wall_s=244.5; group_top1=0.194; calls=80; unusable=0 |
| 2026-11-12 17:38:49 | m6_new_r3 | episode_start | episode=dev_C06_wet_coal_repeat; run=1; stem=dev_C06_wet_coal_repeat_multi; chip_c=41.3 |
| 2026-11-12 17:40:27 | m6_new_r3 | episode_done | episode=dev_C06_wet_coal_repeat; run=1; wall_s=89.7; group_top1=0.302; calls=27; unusable=0 |
| 2026-11-12 17:42:15 | m6_new_r3 | episode_start | episode=dev_D02_low_primary_air; run=1; stem=dev_D02_low_primary_air_multi; chip_c=42.0 |
| 2026-11-12 17:47:14 | m6_new_r3 | episode_done | episode=dev_D02_low_primary_air; run=1; wall_s=290.3; calls=85; unusable=0 |
| 2026-11-12 17:50:38 | m6_new_r3 | episode_start | episode=dev_D04_low_pa_caught; run=1; stem=dev_D04_low_pa_caught_multi; chip_c=41.3 |
| 2026-11-12 17:51:39 | m6_new_r3 | episode_done | episode=dev_D04_low_pa_caught; run=1; wall_s=52.9; calls=16; unusable=0 |
| 2026-11-12 17:53:08 | m6_new_r3 | episode_start | episode=dev_E01_fouling_drift; run=1; stem=dev_E01_fouling_drift_multi; chip_c=42.0 |
| 2026-11-12 17:53:23 | m6_new_r3 | episode_done | episode=dev_E01_fouling_drift; run=1; wall_s=7.1; calls=0; unusable=0 |
| 2026-11-12 17:53:35 | m6_new_r3 | episode_start | episode=dev_E02_fouling_drift; run=1; stem=dev_E02_fouling_drift_multi; chip_c=41.7 |
| 2026-11-12 17:53:50 | m6_new_r3 | episode_done | episode=dev_E02_fouling_drift; run=1; wall_s=7.1; calls=0; unusable=0 |
| 2026-11-12 17:54:02 | m6_new_r3 | episode_start | episode=dev_E03_fouling_drift; run=1; stem=dev_E03_fouling_drift_multi; chip_c=41.5 |
| 2026-11-12 17:54:21 | m6_new_r3 | episode_done | episode=dev_E03_fouling_drift; run=1; wall_s=10.6; calls=1; unusable=0 |
| 2026-11-12 17:54:32 | m6_new_r3 | episode_start | episode=dev_N03_normal; run=1; stem=dev_N03_normal_multi; chip_c=42.0 |
| 2026-11-12 17:54:47 | m6_new_r3 | episode_done | episode=dev_N03_normal; run=1; wall_s=6.1; calls=0; unusable=0 |
| 2026-11-12 17:54:58 | m6_new_r3 | episode_start | episode=dev_N04_normal; run=1; stem=dev_N04_normal_multi; chip_c=42.0 |
| 2026-11-12 17:55:19 | m6_new_r3 | episode_done | episode=dev_N04_normal; run=1; wall_s=12.6; calls=2; unusable=0 |
| 2026-11-12 17:55:22 | m6_new_r3 | batch_end | status=all episodes done |
| 2026-11-12 17:55:23 | m6_new_r3 | batch_start | command=scripts/benchmark.sh m6_new_r3 dev_B03_tube_leak_slow --again --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "faeaead", "branch": "nd-paper", "uncommitted_changes": false}; episodes=1; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-12 17:55:34 | m6_new_r3 | round | round=1; done=[]; of=1 |
| 2026-11-12 17:55:46 | m6_new_r3 | episode_start | episode=dev_B03_tube_leak_slow; run=2; stem=dev_B03_tube_leak_slow_multi_r2; chip_c=41.8 |
| 2026-11-12 18:01:31 | m6_new_r3 | episode_done | episode=dev_B03_tube_leak_slow; run=2; wall_s=337.1; group_top1=0.676; calls=111; unusable=0 |
| 2026-11-12 18:01:33 | m6_new_r3 | batch_end | status=all episodes done |
| 2026-11-19 12:09:28 | m9s93_D_a | batch_start | command=scripts/benchmark.sh m9s93_D_a dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "8f88884d", "branch": "nd-paper", "uncommitted_changes": true}; episodes=18; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-19 12:09:53 | m9s93_D_a | episode_start | episode=dev_A03_bfp_suction; run=1; stem=dev_A03_bfp_suction_multi; chip_c=35.9 |
| 2026-11-19 12:13:04 | m9s93_D_a | episode_done | episode=dev_A03_bfp_suction; run=1; wall_s=181.4; group_top1=0.452; calls=68; unusable=0 |
| 2026-11-19 12:14:54 | m9s93_D_a | episode_start | episode=dev_A04_strainer_choke; run=1; stem=dev_A04_strainer_choke_multi; chip_c=39.3 |
| 2026-11-19 12:17:42 | m9s93_D_a | episode_done | episode=dev_A04_strainer_choke; run=1; wall_s=160.8; calls=49; unusable=0 |
| 2026-11-19 12:19:32 | m9s93_D_a | episode_start | episode=dev_A05_fcv_caught; run=1; stem=dev_A05_fcv_caught_multi; chip_c=39.3 |
| 2026-11-19 12:21:12 | m9s93_D_a | episode_done | episode=dev_A05_fcv_caught; run=1; wall_s=90.7; group_top1=0.0; calls=29; unusable=0 |
| 2026-11-19 12:22:44 | m9s93_D_a | episode_start | episode=dev_A06_fcv_seize_repeat; run=1; stem=dev_A06_fcv_seize_repeat_multi; chip_c=39.3 |
| 2026-11-19 12:24:12 | m9s93_D_a | episode_done | episode=dev_A06_fcv_seize_repeat; run=1; wall_s=76.1; group_top1=0.034; calls=23; unusable=0 |
| 2026-11-19 12:25:25 | m9s93_D_a | episode_start | episode=dev_B03_tube_leak_slow; run=1; stem=dev_B03_tube_leak_slow_multi; chip_c=38.6 |
| 2026-11-19 12:31:40 | m9s93_D_a | episode_done | episode=dev_B03_tube_leak_slow; run=1; wall_s=366.3; group_top1=0.676; calls=111; unusable=0 |
| 2026-11-19 12:34:08 | m9s93_D_a | episode_start | episode=dev_B04_cbd_left_open; run=1; stem=dev_B04_cbd_left_open_multi; chip_c=38.6 |
| 2026-11-19 12:35:59 | m9s93_D_a | episode_done | episode=dev_B04_cbd_left_open; run=1; wall_s=101.8; calls=32; unusable=0 |
| 2026-11-19 12:37:29 | m9s93_D_a | episode_start | episode=dev_B05_tube_leak_repeat; run=1; stem=dev_B05_tube_leak_repeat_multi; chip_c=39.3 |
| 2026-11-19 12:40:47 | m9s93_D_a | episode_done | episode=dev_B05_tube_leak_repeat; run=1; wall_s=189.3; group_top1=1.0; calls=62; unusable=0 |
| 2026-11-19 12:43:15 | m9s93_D_a | episode_start | episode=dev_C03_wet_coal_mild; run=1; stem=dev_C03_wet_coal_mild_multi; chip_c=38.6 |
| 2026-11-19 12:44:39 | m9s93_D_a | episode_done | episode=dev_C03_wet_coal_mild; run=1; wall_s=76.0; group_top1=0.867; calls=19; unusable=0 |
| 2026-11-19 12:46:31 | m9s93_D_a | episode_start | episode=dev_C04_feeder_trip_caught; run=1; stem=dev_C04_feeder_trip_caught_multi; chip_c=38.7 |
| 2026-11-19 12:49:45 | m9s93_D_a | episode_done | episode=dev_C04_feeder_trip_caught; run=1; wall_s=185.9; group_top1=0.767; calls=58; unusable=0 |
| 2026-11-19 12:52:13 | m9s93_D_a | episode_start | episode=dev_C05_low_cv_coal; run=1; stem=dev_C05_low_cv_coal_multi; chip_c=39.0 |
| 2026-11-19 12:56:40 | m9s93_D_a | episode_done | episode=dev_C05_low_cv_coal; run=1; wall_s=258.2; group_top1=0.194; calls=80; unusable=0 |
| 2026-11-19 12:59:46 | m9s93_D_a | episode_start | episode=dev_C06_wet_coal_repeat; run=1; stem=dev_C06_wet_coal_repeat_multi; chip_c=39.0 |
| 2026-11-19 13:01:34 | m9s93_D_a | episode_done | episode=dev_C06_wet_coal_repeat; run=1; wall_s=99.5; group_top1=0.302; calls=27; unusable=0 |
| 2026-11-19 13:03:43 | m9s93_D_a | episode_start | episode=dev_D02_low_primary_air; run=1; stem=dev_D02_low_primary_air_multi; chip_c=39.0 |
| 2026-11-19 13:08:59 | m9s93_D_a | episode_done | episode=dev_D02_low_primary_air; run=1; wall_s=307.7; calls=85; unusable=0 |
| 2026-11-19 13:12:06 | m9s93_D_a | episode_start | episode=dev_D04_low_pa_caught; run=1; stem=dev_D04_low_pa_caught_multi; chip_c=39.0 |
| 2026-11-19 13:13:12 | m9s93_D_a | episode_done | episode=dev_D04_low_pa_caught; run=1; wall_s=57.4; calls=16; unusable=0 |
| 2026-11-19 13:15:01 | m9s93_D_a | episode_start | episode=dev_E01_fouling_drift; run=1; stem=dev_E01_fouling_drift_multi; chip_c=38.4 |
| 2026-11-19 13:15:17 | m9s93_D_a | episode_done | episode=dev_E01_fouling_drift; run=1; wall_s=7.6; calls=0; unusable=0 |
| 2026-11-19 13:15:29 | m9s93_D_a | episode_start | episode=dev_E02_fouling_drift; run=1; stem=dev_E02_fouling_drift_multi; chip_c=38.4 |
| 2026-11-19 13:15:45 | m9s93_D_a | episode_done | episode=dev_E02_fouling_drift; run=1; wall_s=7.1; calls=0; unusable=0 |
| 2026-11-19 13:15:57 | m9s93_D_a | episode_start | episode=dev_E03_fouling_drift; run=1; stem=dev_E03_fouling_drift_multi; chip_c=38.7 |
| 2026-11-19 13:16:17 | m9s93_D_a | episode_done | episode=dev_E03_fouling_drift; run=1; wall_s=11.7; calls=1; unusable=0 |
| 2026-11-19 13:16:29 | m9s93_D_a | episode_start | episode=dev_N03_normal; run=1; stem=dev_N03_normal_multi; chip_c=38.7 |
| 2026-11-19 13:16:44 | m9s93_D_a | episode_done | episode=dev_N03_normal; run=1; wall_s=6.6; calls=0; unusable=0 |
| 2026-11-19 13:16:56 | m9s93_D_a | episode_start | episode=dev_N04_normal; run=1; stem=dev_N04_normal_multi; chip_c=38.0 |
| 2026-11-19 13:17:17 | m9s93_D_a | episode_done | episode=dev_N04_normal; run=1; wall_s=13.7; calls=2; unusable=0 |
| 2026-11-19 13:17:20 | m9s93_D_a | batch_end | status=all episodes done |
| 2026-11-19 13:27:24 | m9s93_F_a | batch_start | command=scripts/benchmark.sh m9s93_F_a dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "8f88884d", "branch": "nd-paper", "uncommitted_changes": true}; episodes=18; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-19 13:27:50 | m9s93_F_a | episode_start | episode=dev_A03_bfp_suction; run=1; stem=dev_A03_bfp_suction_multi; chip_c=32.5 |
| 2026-11-19 13:33:13 | m9s93_F_a | episode_done | episode=dev_A03_bfp_suction; run=1; wall_s=315.1; group_top1=0.452; calls=68; unusable=0 |
| 2026-11-19 13:38:18 | m9s93_F_a | episode_start | episode=dev_A04_strainer_choke; run=1; stem=dev_A04_strainer_choke_multi; chip_c=35.5 |
| 2026-11-19 13:43:27 | m9s93_F_a | episode_done | episode=dev_A04_strainer_choke; run=1; wall_s=300.1; calls=49; unusable=0 |
| 2026-11-19 13:47:53 | m9s93_F_a | episode_start | episode=dev_A05_fcv_caught; run=1; stem=dev_A05_fcv_caught_multi; chip_c=35.6 |
| 2026-11-19 13:50:41 | m9s93_F_a | episode_done | episode=dev_A05_fcv_caught; run=1; wall_s=159.0; group_top1=0.0; calls=29; unusable=0 |
| 2026-11-19 18:17:46 | m9s93_D_a | batch_start | command=scripts/benchmark.sh m9s93_D_a dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "88a84dcd", "branch": "nd-paper", "uncommitted_changes": true}; episodes=18; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-19 18:18:09 | m9s93_D_a | episode_start | episode=dev_A03_bfp_suction; run=1; stem=dev_A03_bfp_suction_multi; chip_c=33.3 |
| 2026-11-19 18:21:03 | m9s93_D_a | episode_done | episode=dev_A03_bfp_suction; run=1; wall_s=165.9; group_top1=0.452; calls=68; unusable=0 |
| 2026-11-19 18:23:30 | m9s93_D_a | episode_start | episode=dev_A04_strainer_choke; run=1; stem=dev_A04_strainer_choke_multi; chip_c=36.6 |
| 2026-11-19 18:26:01 | m9s93_D_a | episode_done | episode=dev_A04_strainer_choke; run=1; wall_s=143.1; calls=49; unusable=0 |
| 2026-11-19 18:28:48 | m9s93_D_a | episode_start | episode=dev_A05_fcv_caught; run=1; stem=dev_A05_fcv_caught_multi; chip_c=36.8 |
| 2026-11-19 18:30:19 | m9s93_D_a | episode_done | episode=dev_A05_fcv_caught; run=1; wall_s=82.6; group_top1=0.0; calls=29; unusable=0 |
| 2026-11-19 18:32:26 | m9s93_D_a | episode_start | episode=dev_A06_fcv_seize_repeat; run=1; stem=dev_A06_fcv_seize_repeat_multi; chip_c=36.6 |
| 2026-11-19 18:33:39 | m9s93_D_a | episode_done | episode=dev_A06_fcv_seize_repeat; run=1; wall_s=65.6; group_top1=0.034; calls=23; unusable=0 |
| 2026-11-19 18:37:03 | m9s93_D_a | episode_start | episode=dev_B03_tube_leak_slow; run=1; stem=dev_B03_tube_leak_slow_multi; chip_c=36.4 |
| 2026-11-19 18:42:55 | m9s93_D_a | episode_done | episode=dev_B03_tube_leak_slow; run=1; wall_s=343.4; group_top1=0.676; calls=111; unusable=0 |
| 2026-11-19 18:47:56 | m9s93_D_a | episode_start | episode=dev_B04_cbd_left_open; run=1; stem=dev_B04_cbd_left_open_multi; chip_c=36.6 |
| 2026-11-19 18:49:38 | m9s93_D_a | episode_done | episode=dev_B04_cbd_left_open; run=1; wall_s=94.5; calls=32; unusable=0 |
| 2026-11-19 18:52:43 | m9s93_D_a | episode_start | episode=dev_B05_tube_leak_repeat; run=1; stem=dev_B05_tube_leak_repeat_multi; chip_c=36.6 |
| 2026-11-19 18:55:49 | m9s93_D_a | episode_done | episode=dev_B05_tube_leak_repeat; run=1; wall_s=177.7; group_top1=1.0; calls=62; unusable=0 |
| 2026-11-19 18:59:52 | m9s93_D_a | episode_start | episode=dev_C03_wet_coal_mild; run=1; stem=dev_C03_wet_coal_mild_multi; chip_c=36.8 |
| 2026-11-19 19:01:10 | m9s93_D_a | episode_done | episode=dev_C03_wet_coal_mild; run=1; wall_s=69.6; group_top1=0.867; calls=19; unusable=0 |
| 2026-11-19 19:03:37 | m9s93_D_a | episode_start | episode=dev_C04_feeder_trip_caught; run=1; stem=dev_C04_feeder_trip_caught_multi; chip_c=36.6 |
| 2026-11-19 19:06:37 | m9s93_D_a | episode_done | episode=dev_C04_feeder_trip_caught; run=1; wall_s=172.5; group_top1=0.767; calls=58; unusable=0 |
| 2026-11-19 19:12:55 | m9s93_D_a | episode_start | episode=dev_C05_low_cv_coal; run=1; stem=dev_C05_low_cv_coal_multi; chip_c=36.6 |
| 2026-11-19 19:17:11 | m9s93_D_a | episode_done | episode=dev_C05_low_cv_coal; run=1; wall_s=246.9; group_top1=0.194; calls=80; unusable=0 |
| 2026-11-19 19:25:05 | m9s93_D_a | episode_start | episode=dev_C06_wet_coal_repeat; run=1; stem=dev_C06_wet_coal_repeat_multi; chip_c=36.4 |
| 2026-11-19 19:26:47 | m9s93_D_a | episode_done | episode=dev_C06_wet_coal_repeat; run=1; wall_s=94.0; group_top1=0.302; calls=27; unusable=0 |
| 2026-11-19 19:33:24 | m9s93_D_a | episode_start | episode=dev_D02_low_primary_air; run=1; stem=dev_D02_low_primary_air_multi; chip_c=36.4 |
| 2026-11-19 19:38:27 | m9s93_D_a | episode_done | episode=dev_D02_low_primary_air; run=1; wall_s=295.6; calls=85; unusable=0 |
| 2026-11-19 19:48:16 | m9s93_D_a | episode_start | episode=dev_D04_low_pa_caught; run=1; stem=dev_D04_low_pa_caught_multi; chip_c=36.6 |
| 2026-11-19 19:49:19 | m9s93_D_a | episode_done | episode=dev_D04_low_pa_caught; run=1; wall_s=54.4; calls=16; unusable=0 |
| 2026-11-19 19:54:19 | m9s93_D_a | episode_start | episode=dev_E01_fouling_drift; run=1; stem=dev_E01_fouling_drift_multi; chip_c=36.3 |
| 2026-11-19 19:54:35 | m9s93_D_a | episode_done | episode=dev_E01_fouling_drift; run=1; wall_s=7.6; calls=0; unusable=0 |
| 2026-11-19 19:55:06 | m9s93_D_a | episode_start | episode=dev_E02_fouling_drift; run=1; stem=dev_E02_fouling_drift_multi; chip_c=36.8 |
| 2026-11-19 19:55:22 | m9s93_D_a | episode_done | episode=dev_E02_fouling_drift; run=1; wall_s=7.6; calls=0; unusable=0 |
| 2026-11-19 19:55:53 | m9s93_D_a | episode_start | episode=dev_E03_fouling_drift; run=1; stem=dev_E03_fouling_drift_multi; chip_c=36.6 |
| 2026-11-19 19:56:13 | m9s93_D_a | episode_done | episode=dev_E03_fouling_drift; run=1; wall_s=11.7; calls=1; unusable=0 |
| 2026-11-19 19:57:04 | m9s93_D_a | episode_start | episode=dev_N03_normal; run=1; stem=dev_N03_normal_multi; chip_c=36.3 |
| 2026-11-19 19:57:19 | m9s93_D_a | episode_done | episode=dev_N03_normal; run=1; wall_s=6.6; calls=0; unusable=0 |
| 2026-11-19 19:58:09 | m9s93_D_a | episode_start | episode=dev_N04_normal; run=1; stem=dev_N04_normal_multi; chip_c=36.3 |
| 2026-11-19 19:58:30 | m9s93_D_a | episode_done | episode=dev_N04_normal; run=1; wall_s=13.2; calls=2; unusable=0 |
| 2026-11-19 19:58:33 | m9s93_D_a | batch_end | status=all episodes done |
| 2026-11-19 20:09:08 | m9s93_F_a | batch_start | command=scripts/benchmark.sh m9s93_F_a dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "e0f6f617", "branch": "nd-paper", "uncommitted_changes": true}; episodes=18; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-19 20:09:33 | m9s93_F_a | episode_start | episode=dev_A03_bfp_suction; run=1; stem=dev_A03_bfp_suction_multi; chip_c=33.3 |
| 2026-11-19 20:14:55 | m9s93_F_a | episode_done | episode=dev_A03_bfp_suction; run=1; wall_s=313.9; group_top1=0.452; calls=68; unusable=0 |
| 2026-11-19 20:22:13 | m9s93_F_a | episode_start | episode=dev_A04_strainer_choke; run=1; stem=dev_A04_strainer_choke_multi; chip_c=36.3 |
| 2026-11-19 20:27:20 | m9s93_F_a | episode_done | episode=dev_A04_strainer_choke; run=1; wall_s=298.7; calls=49; unusable=0 |
| 2026-11-19 20:35:55 | m9s93_F_a | episode_start | episode=dev_A05_fcv_caught; run=1; stem=dev_A05_fcv_caught_multi; chip_c=36.3 |
| 2026-11-19 20:38:40 | m9s93_F_a | episode_done | episode=dev_A05_fcv_caught; run=1; wall_s=158.0; group_top1=0.0; calls=29; unusable=0 |
| 2026-11-19 20:44:43 | m9s93_F_a | episode_start | episode=dev_A06_fcv_seize_repeat; run=1; stem=dev_A06_fcv_seize_repeat_multi; chip_c=36.3 |
| 2026-11-19 20:47:04 | m9s93_F_a | episode_done | episode=dev_A06_fcv_seize_repeat; run=1; wall_s=132.6; group_top1=0.034; calls=23; unusable=0 |
| 2026-11-20 00:52:28 | m9s93_F_a | batch_start | command=scripts/benchmark.sh m9s93_F_a dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "acba24ae", "branch": "nd-paper", "uncommitted_changes": true}; episodes=18; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-20 00:52:48 | m9s93_F_a | episode_start | episode=dev_A03_bfp_suction; run=1; stem=dev_A03_bfp_suction_multi; chip_c=36.0 |
| 2026-11-20 00:58:10 | m9s93_F_a | episode_done | episode=dev_A03_bfp_suction; run=1; wall_s=313.2; group_top1=0.452; calls=68; unusable=0 |
| 2026-11-20 00:59:59 | m9s93_F_a | episode_start | episode=dev_A04_strainer_choke; run=1; stem=dev_A04_strainer_choke_multi; chip_c=38.7 |
| 2026-11-20 01:05:06 | m9s93_F_a | episode_done | episode=dev_A04_strainer_choke; run=1; wall_s=298.9; calls=49; unusable=0 |
| 2026-11-20 01:06:37 | m9s93_F_a | episode_start | episode=dev_A05_fcv_caught; run=1; stem=dev_A05_fcv_caught_multi; chip_c=39.0 |
| 2026-11-20 01:09:23 | m9s93_F_a | episode_done | episode=dev_A05_fcv_caught; run=1; wall_s=157.3; group_top1=0.0; calls=29; unusable=0 |
| 2026-11-20 01:10:35 | m9s93_F_a | episode_start | episode=dev_A06_fcv_seize_repeat; run=1; stem=dev_A06_fcv_seize_repeat_multi; chip_c=39.1 |
| 2026-11-20 01:12:55 | m9s93_F_a | episode_done | episode=dev_A06_fcv_seize_repeat; run=1; wall_s=132.6; group_top1=0.034; calls=23; unusable=0 |
| 2026-11-20 01:14:06 | m9s93_F_a | episode_start | episode=dev_B03_tube_leak_slow; run=1; stem=dev_B03_tube_leak_slow_multi; chip_c=39.3 |
| 2026-11-20 01:24:54 | m9s93_F_a | episode_done | episode=dev_B03_tube_leak_slow; run=1; wall_s=639.7; group_top1=0.676; calls=111; unusable=0 |
| 2026-11-20 01:26:43 | m9s93_F_a | episode_start | episode=dev_B04_cbd_left_open; run=1; stem=dev_B04_cbd_left_open_multi; chip_c=39.0 |
| 2026-11-20 01:30:00 | m9s93_F_a | episode_done | episode=dev_B04_cbd_left_open; run=1; wall_s=188.6; calls=32; unusable=0 |
| 2026-11-20 01:31:51 | m9s93_F_a | episode_start | episode=dev_B05_tube_leak_repeat; run=1; stem=dev_B05_tube_leak_repeat_multi; chip_c=39.5 |
| 2026-11-20 01:37:54 | m9s93_F_a | episode_done | episode=dev_B05_tube_leak_repeat; run=1; wall_s=354.9; group_top1=1.0; calls=62; unusable=0 |
| 2026-11-20 01:41:19 | m9s93_F_a | episode_start | episode=dev_C03_wet_coal_mild; run=1; stem=dev_C03_wet_coal_mild_multi; chip_c=39.1 |
| 2026-11-20 01:43:53 | m9s93_F_a | episode_done | episode=dev_C03_wet_coal_mild; run=1; wall_s=145.2; group_top1=0.867; calls=19; unusable=0 |
| 2026-11-20 01:45:23 | m9s93_F_a | episode_start | episode=dev_C04_feeder_trip_caught; run=1; stem=dev_C04_feeder_trip_caught_multi; chip_c=39.0 |
| 2026-11-20 01:51:20 | m9s93_F_a | episode_done | episode=dev_C04_feeder_trip_caught; run=1; wall_s=349.9; group_top1=0.767; calls=58; unusable=0 |
| 2026-11-20 01:53:11 | m9s93_F_a | episode_start | episode=dev_C05_low_cv_coal; run=1; stem=dev_C05_low_cv_coal_multi; chip_c=39.7 |
| 2026-11-20 02:01:20 | m9s93_F_a | episode_done | episode=dev_C05_low_cv_coal; run=1; wall_s=480.7; group_top1=0.194; calls=80; unusable=0 |
| 2026-11-20 02:02:50 | m9s93_F_a | episode_start | episode=dev_C06_wet_coal_repeat; run=1; stem=dev_C06_wet_coal_repeat_multi; chip_c=39.7 |
| 2026-11-20 02:06:12 | m9s93_F_a | episode_done | episode=dev_C06_wet_coal_repeat; run=1; wall_s=193.1; group_top1=0.302; calls=27; unusable=0 |
| 2026-11-20 02:07:23 | m9s93_F_a | episode_start | episode=dev_D02_low_primary_air; run=1; stem=dev_D02_low_primary_air_multi; chip_c=39.5 |
| 2026-11-20 02:17:31 | m9s93_F_a | episode_done | episode=dev_D02_low_primary_air; run=1; wall_s=600.1; calls=85; unusable=0 |
| 2026-11-20 02:18:43 | m9s93_F_a | episode_start | episode=dev_D04_low_pa_caught; run=1; stem=dev_D04_low_pa_caught_multi; chip_c=39.5 |
| 2026-11-20 02:20:41 | m9s93_F_a | episode_done | episode=dev_D04_low_pa_caught; run=1; wall_s=109.8; calls=16; unusable=0 |
| 2026-11-20 02:21:33 | m9s93_F_a | episode_start | episode=dev_E01_fouling_drift; run=1; stem=dev_E01_fouling_drift_multi; chip_c=39.5 |
| 2026-11-20 02:21:49 | m9s93_F_a | episode_done | episode=dev_E01_fouling_drift; run=1; wall_s=7.6; calls=0; unusable=0 |
| 2026-11-20 02:22:03 | m9s93_F_a | episode_start | episode=dev_E02_fouling_drift; run=1; stem=dev_E02_fouling_drift_multi; chip_c=39.5 |
| 2026-11-20 02:22:19 | m9s93_F_a | episode_done | episode=dev_E02_fouling_drift; run=1; wall_s=7.6; calls=0; unusable=0 |
| 2026-11-20 02:22:33 | m9s93_F_a | episode_start | episode=dev_E03_fouling_drift; run=1; stem=dev_E03_fouling_drift_multi; chip_c=39.0 |
| 2026-11-20 02:22:55 | m9s93_F_a | episode_done | episode=dev_E03_fouling_drift; run=1; wall_s=14.1; calls=1; unusable=0 |
| 2026-11-20 02:23:08 | m9s93_F_a | episode_start | episode=dev_N03_normal; run=1; stem=dev_N03_normal_multi; chip_c=39.3 |
| 2026-11-20 02:23:23 | m9s93_F_a | episode_done | episode=dev_N03_normal; run=1; wall_s=7.1; calls=0; unusable=0 |
| 2026-11-20 02:23:37 | m9s93_F_a | episode_start | episode=dev_N04_normal; run=1; stem=dev_N04_normal_multi; chip_c=38.4 |
| 2026-11-20 02:24:07 | m9s93_F_a | episode_done | episode=dev_N04_normal; run=1; wall_s=21.7; calls=2; unusable=0 |
| 2026-11-20 02:24:08 | m9s93_F_a | batch_end | status=all episodes done |
| 2026-11-20 06:22:48 | m9s93_F_b | batch_start | command=scripts/benchmark.sh m9s93_F_b dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "5fb5b1c1", "branch": "nd-paper", "uncommitted_changes": true}; episodes=18; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-20 06:23:13 | m9s93_F_b | episode_start | episode=dev_A03_bfp_suction; run=1; stem=dev_A03_bfp_suction_multi; chip_c=36.3 |
| 2026-11-20 06:28:35 | m9s93_F_b | episode_done | episode=dev_A03_bfp_suction; run=1; wall_s=314.3; group_top1=0.452; calls=68; unusable=0 |
| 2026-11-20 06:31:42 | m9s93_F_b | episode_start | episode=dev_A04_strainer_choke; run=1; stem=dev_A04_strainer_choke_multi; chip_c=38.6 |
| 2026-11-20 06:36:48 | m9s93_F_b | episode_done | episode=dev_A04_strainer_choke; run=1; wall_s=297.6; calls=49; unusable=0 |
| 2026-11-20 06:39:16 | m9s93_F_b | episode_start | episode=dev_A05_fcv_caught; run=1; stem=dev_A05_fcv_caught_multi; chip_c=39.3 |
| 2026-11-20 06:42:02 | m9s93_F_b | episode_done | episode=dev_A05_fcv_caught; run=1; wall_s=157.5; group_top1=0.0; calls=29; unusable=0 |
| 2026-11-20 06:43:52 | m9s93_F_b | episode_start | episode=dev_A06_fcv_seize_repeat; run=1; stem=dev_A06_fcv_seize_repeat_multi; chip_c=39.3 |
| 2026-11-20 06:46:12 | m9s93_F_b | episode_done | episode=dev_A06_fcv_seize_repeat; run=1; wall_s=132.4; group_top1=0.034; calls=23; unusable=0 |
| 2026-11-20 06:48:02 | m9s93_F_b | episode_start | episode=dev_B03_tube_leak_slow; run=1; stem=dev_B03_tube_leak_slow_multi; chip_c=39.0 |
| 2026-11-20 06:58:52 | m9s93_F_b | episode_done | episode=dev_B03_tube_leak_slow; run=1; wall_s=641.3; group_top1=0.676; calls=111; unusable=0 |
| 2026-11-20 07:02:17 | m9s93_F_b | episode_start | episode=dev_B04_cbd_left_open; run=1; stem=dev_B04_cbd_left_open_multi; chip_c=39.0 |
| 2026-11-20 07:05:33 | m9s93_F_b | episode_done | episode=dev_B04_cbd_left_open; run=1; wall_s=188.9; calls=32; unusable=0 |
| 2026-11-20 07:07:47 | m9s93_F_b | episode_start | episode=dev_B05_tube_leak_repeat; run=1; stem=dev_B05_tube_leak_repeat_multi; chip_c=39.1 |
| 2026-11-20 07:13:53 | m9s93_F_b | episode_done | episode=dev_B05_tube_leak_repeat; run=1; wall_s=356.9; group_top1=1.0; calls=62; unusable=0 |
| 2026-11-20 07:16:01 | m9s93_F_b | episode_start | episode=dev_C03_wet_coal_mild; run=1; stem=dev_C03_wet_coal_mild_multi; chip_c=39.3 |
| 2026-11-20 07:18:35 | m9s93_F_b | episode_done | episode=dev_C03_wet_coal_mild; run=1; wall_s=145.7; group_top1=0.867; calls=19; unusable=0 |
| 2026-11-20 07:20:05 | m9s93_F_b | episode_start | episode=dev_C04_feeder_trip_caught; run=1; stem=dev_C04_feeder_trip_caught_multi; chip_c=38.7 |
| 2026-11-20 07:26:02 | m9s93_F_b | episode_done | episode=dev_C04_feeder_trip_caught; run=1; wall_s=350.3; group_top1=0.767; calls=58; unusable=0 |
| 2026-11-20 07:28:50 | m9s93_F_b | episode_start | episode=dev_C05_low_cv_coal; run=1; stem=dev_C05_low_cv_coal_multi; chip_c=38.6 |
| 2026-11-20 07:36:59 | m9s93_F_b | episode_done | episode=dev_C05_low_cv_coal; run=1; wall_s=480.3; group_top1=0.194; calls=80; unusable=0 |
| 2026-11-20 07:40:24 | m9s93_F_b | episode_start | episode=dev_C06_wet_coal_repeat; run=1; stem=dev_C06_wet_coal_repeat_multi; chip_c=38.6 |
| 2026-11-20 07:43:46 | m9s93_F_b | episode_done | episode=dev_C06_wet_coal_repeat; run=1; wall_s=193.5; group_top1=0.302; calls=27; unusable=0 |
| 2026-11-20 07:45:34 | m9s93_F_b | episode_start | episode=dev_D02_low_primary_air; run=1; stem=dev_D02_low_primary_air_multi; chip_c=39.0 |
| 2026-11-20 07:55:42 | m9s93_F_b | episode_done | episode=dev_D02_low_primary_air; run=1; wall_s=599.6; calls=85; unusable=0 |
| 2026-11-20 07:58:48 | m9s93_F_b | episode_start | episode=dev_D04_low_pa_caught; run=1; stem=dev_D04_low_pa_caught_multi; chip_c=38.6 |
| 2026-11-20 08:00:47 | m9s93_F_b | episode_done | episode=dev_D04_low_pa_caught; run=1; wall_s=110.1; calls=16; unusable=0 |
| 2026-11-20 08:02:36 | m9s93_F_b | episode_start | episode=dev_E01_fouling_drift; run=1; stem=dev_E01_fouling_drift_multi; chip_c=38.0 |
| 2026-11-20 08:02:52 | m9s93_F_b | episode_done | episode=dev_E01_fouling_drift; run=1; wall_s=7.6; calls=0; unusable=0 |
| 2026-11-20 08:03:05 | m9s93_F_b | episode_start | episode=dev_E02_fouling_drift; run=1; stem=dev_E02_fouling_drift_multi; chip_c=38.6 |
| 2026-11-20 08:03:21 | m9s93_F_b | episode_done | episode=dev_E02_fouling_drift; run=1; wall_s=7.1; calls=0; unusable=0 |
| 2026-11-20 08:03:34 | m9s93_F_b | episode_start | episode=dev_E03_fouling_drift; run=1; stem=dev_E03_fouling_drift_multi; chip_c=38.7 |
| 2026-11-20 08:03:57 | m9s93_F_b | episode_done | episode=dev_E03_fouling_drift; run=1; wall_s=13.7; calls=1; unusable=0 |
| 2026-11-20 08:04:10 | m9s93_F_b | episode_start | episode=dev_N03_normal; run=1; stem=dev_N03_normal_multi; chip_c=38.7 |
| 2026-11-20 08:04:24 | m9s93_F_b | episode_done | episode=dev_N03_normal; run=1; wall_s=6.6; calls=0; unusable=0 |
| 2026-11-20 08:04:38 | m9s93_F_b | episode_start | episode=dev_N04_normal; run=1; stem=dev_N04_normal_multi; chip_c=38.0 |
| 2026-11-20 08:05:07 | m9s93_F_b | episode_done | episode=dev_N04_normal; run=1; wall_s=21.3; calls=2; unusable=0 |
| 2026-11-20 08:05:09 | m9s93_F_b | batch_end | status=all episodes done |
| 2026-11-20 11:22:55 | m9s93_D_b | batch_start | command=scripts/benchmark.sh m9s93_D_b dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain; git={"commit": "5fb5b1c1", "branch": "nd-paper", "uncommitted_changes": true}; episodes=18; params={"arch": "multi", "mode": "lockstep", "tick_s": null, "overlay": "configs/bev_ideas.yaml", "overlay_sha256": "194387069d0771ef", "merge_rule": "hybrid", "backend": "llamaserver", "models": {"npu": "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf", "cpu": "gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", "bev": "bev-decider-0.4B-backbone-Q8_0.gguf"}, "prompts_saved": true, "bev_device": "npu"} |
| 2026-11-20 11:23:19 | m9s93_D_b | episode_start | episode=dev_A03_bfp_suction; run=1; stem=dev_A03_bfp_suction_multi; chip_c=37.8 |
| 2026-11-20 11:26:23 | m9s93_D_b | episode_done | episode=dev_A03_bfp_suction; run=1; wall_s=176.6; group_top1=0.452; calls=68; unusable=0 |
| 2026-11-20 11:29:11 | m9s93_D_b | episode_start | episode=dev_A04_strainer_choke; run=1; stem=dev_A04_strainer_choke_multi; chip_c=38.6 |
| 2026-11-20 11:31:53 | m9s93_D_b | episode_done | episode=dev_A04_strainer_choke; run=1; wall_s=153.3; calls=49; unusable=0 |
| 2026-11-20 11:34:40 | m9s93_D_b | episode_start | episode=dev_A05_fcv_caught; run=1; stem=dev_A05_fcv_caught_multi; chip_c=38.4 |
| 2026-11-20 11:36:15 | m9s93_D_b | episode_done | episode=dev_A05_fcv_caught; run=1; wall_s=86.9; group_top1=0.0; calls=29; unusable=0 |
| 2026-11-20 11:38:43 | m9s93_D_b | episode_start | episode=dev_A06_fcv_seize_repeat; run=1; stem=dev_A06_fcv_seize_repeat_multi; chip_c=38.2 |
| 2026-11-20 11:39:59 | m9s93_D_b | episode_done | episode=dev_A06_fcv_seize_repeat; run=1; wall_s=68.6; group_top1=0.034; calls=23; unusable=0 |
| 2026-11-20 11:42:06 | m9s93_D_b | episode_start | episode=dev_B03_tube_leak_slow; run=1; stem=dev_B03_tube_leak_slow_multi; chip_c=38.6 |
| 2026-11-20 11:48:03 | m9s93_D_b | episode_done | episode=dev_B03_tube_leak_slow; run=1; wall_s=349.3; group_top1=0.676; calls=111; unusable=0 |
| 2026-11-20 11:52:06 | m9s93_D_b | episode_start | episode=dev_B04_cbd_left_open; run=1; stem=dev_B04_cbd_left_open_multi; chip_c=38.2 |
| 2026-11-20 11:53:51 | m9s93_D_b | episode_done | episode=dev_B04_cbd_left_open; run=1; wall_s=97.6; calls=32; unusable=0 |
| 2026-11-20 11:56:36 | m9s93_D_b | episode_start | episode=dev_B05_tube_leak_repeat; run=1; stem=dev_B05_tube_leak_repeat_multi; chip_c=38.6 |
| 2026-11-20 11:59:49 | m9s93_D_b | episode_done | episode=dev_B05_tube_leak_repeat; run=1; wall_s=184.8; group_top1=1.0; calls=62; unusable=0 |
| 2026-11-20 12:03:34 | m9s93_D_b | episode_start | episode=dev_C03_wet_coal_mild; run=1; stem=dev_C03_wet_coal_mild_multi; chip_c=39.0 |
| 2026-11-20 12:04:56 | m9s93_D_b | episode_done | episode=dev_C03_wet_coal_mild; run=1; wall_s=73.1; group_top1=0.867; calls=19; unusable=0 |
| 2026-11-20 12:07:04 | m9s93_D_b | episode_start | episode=dev_C04_feeder_trip_caught; run=1; stem=dev_C04_feeder_trip_caught_multi; chip_c=39.0 |
| 2026-11-20 12:10:13 | m9s93_D_b | episode_done | episode=dev_C04_feeder_trip_caught; run=1; wall_s=181.6; group_top1=0.767; calls=58; unusable=0 |
| 2026-11-20 12:13:40 | m9s93_D_b | episode_start | episode=dev_C05_low_cv_coal; run=1; stem=dev_C05_low_cv_coal_multi; chip_c=38.6 |
| 2026-11-20 12:18:02 | m9s93_D_b | episode_done | episode=dev_C05_low_cv_coal; run=1; wall_s=254.9; group_top1=0.194; calls=80; unusable=0 |
| 2026-11-20 12:22:04 | m9s93_D_b | episode_start | episode=dev_C06_wet_coal_repeat; run=1; stem=dev_C06_wet_coal_repeat_multi; chip_c=39.0 |
| 2026-11-20 12:23:50 | m9s93_D_b | episode_done | episode=dev_C06_wet_coal_repeat; run=1; wall_s=97.4; group_top1=0.302; calls=27; unusable=0 |
| 2026-11-20 12:26:35 | m9s93_D_b | episode_start | episode=dev_D02_low_primary_air; run=1; stem=dev_D02_low_primary_air_multi; chip_c=39.0 |
| 2026-11-20 12:31:48 | m9s93_D_b | episode_done | episode=dev_D02_low_primary_air; run=1; wall_s=305.0; calls=85; unusable=0 |
| 2026-11-20 12:35:33 | m9s93_D_b | episode_start | episode=dev_D04_low_pa_caught; run=1; stem=dev_D04_low_pa_caught_multi; chip_c=38.2 |
| 2026-11-20 12:36:37 | m9s93_D_b | episode_done | episode=dev_D04_low_pa_caught; run=1; wall_s=56.3; calls=16; unusable=0 |
| 2026-11-20 12:38:07 | m9s93_D_b | episode_start | episode=dev_E01_fouling_drift; run=1; stem=dev_E01_fouling_drift_multi; chip_c=39.1 |
| 2026-11-20 12:38:22 | m9s93_D_b | episode_done | episode=dev_E01_fouling_drift; run=1; wall_s=7.1; calls=0; unusable=0 |
| 2026-11-20 12:38:56 | m9s93_D_b | episode_start | episode=dev_E02_fouling_drift; run=1; stem=dev_E02_fouling_drift_multi; chip_c=38.2 |
| 2026-11-20 12:39:10 | m9s93_D_b | episode_done | episode=dev_E02_fouling_drift; run=1; wall_s=7.1; calls=0; unusable=0 |
| 2026-11-20 12:39:41 | m9s93_D_b | episode_start | episode=dev_E03_fouling_drift; run=1; stem=dev_E03_fouling_drift_multi; chip_c=37.4 |
| 2026-11-20 12:40:01 | m9s93_D_b | episode_done | episode=dev_E03_fouling_drift; run=1; wall_s=11.6; calls=1; unusable=0 |
| 2026-11-20 12:40:15 | m9s93_D_b | episode_start | episode=dev_N03_normal; run=1; stem=dev_N03_normal_multi; chip_c=39.0 |
| 2026-11-20 12:40:30 | m9s93_D_b | episode_done | episode=dev_N03_normal; run=1; wall_s=6.6; calls=0; unusable=0 |
| 2026-11-20 12:41:04 | m9s93_D_b | episode_start | episode=dev_N04_normal; run=1; stem=dev_N04_normal_multi; chip_c=37.4 |
| 2026-11-20 12:41:25 | m9s93_D_b | episode_done | episode=dev_N04_normal; run=1; wall_s=13.2; calls=2; unusable=0 |
| 2026-11-20 12:41:28 | m9s93_D_b | batch_end | status=all episodes done |
