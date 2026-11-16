# #6a repeat mode for `test-backend-ops` (for #24)

`git format-patch 55dac3750~1..63ec5dac9` from G's clone (`~/nd-m3-build/pin-repeatfix/src`), on llama.cpp 99b95488c:

- `0001` = 55dac3750: `test-backend-ops` mode `repeat` (`-r N`): one backend, inputs restored before each run, output
  compared bitwise; eval + perf cases. `tests/test-backend-ops.cpp` only.
- `0002` = 63ec5dac9: `eval_repeat` creates the member graph `gf` before `build_graph()` (fixes the segfault at the
  end of the eval list).

Checked 2026-11-17: applied with `git am` to a clean checkout of 99b95488c, the resulting tree is
`8dd8657f225d…`, identical to the tree of 63ec5dac9 (the build M9-40 ran as `pin-repeatfix`).

Apply: `git checkout 99b95488c && git am paper_nd/patches/6a_repeat/*.patch`
