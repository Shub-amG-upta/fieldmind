Model build records (copied 6 Dec 2026 from ~/fieldmind-build/gguf on Shubham's laptop; the GGUF files themselves are not in git).
RUNLOG_q8_builds.txt, RUNLOG_sweep_builds.txt, RUNLOG_s168_builds.txt: Hugging Face source repo and revision, llama.cpp commit,
commands and sha256 of each build. s200/, s226/, s233/: convert / quantize / check logs of those builds.
To rebuild: bench/build_candidate_gguf.sh (Q4_0 recipe), bench/build_sweep_models.sh, bench/build_f16_s226.sh, at llama.cpp 99b95488c;
compare the result with the sha256 in bench/board.py CANDIDATES. MOVED_TO_PENDRIVE.txt: where the archived files are and how to restore them.
