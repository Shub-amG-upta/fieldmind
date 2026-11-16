# #24 chained multiplies (Shubham's side): `MUL_MAT_CHAIN` test case for `test-backend-ops`

`0001-test-backend-ops-MUL_MAT_CHAIN.patch` applies to llama.cpp 99b95488c (`tests/test-backend-ops.cpp` only). It adds
`test_mul_mat_chain`: 2 or 3 Q4_0 matrix multiplies run as one graph at Llama 3.2 3B layer sizes (3072 → 8192 → 3072),
`dep=1` (each output feeds the next, like ffn_up → ffn_down) or `dep=0` (back to back on the same input, outputs added),
n = 4 (HVX-only control) / 5 / 8 / 64 / 512 rows: 20 eval cases, op name `MUL_MAT_CHAIN` (`-o MUL_MAT_CHAIN`).

Checked on S's Mac (2026-11-17, host build with Metal + BLAS, `test-backend-ops test -o MUL_MAT_CHAIN`):
- Metal vs CPU: **20 / 20 pass** (errors 1.4e-5 to 7.2e-5 against the 5e-4 limit used for MUL_MAT).
- Mutation check: tolerance set to 1e-30 → **0 / 4 pass** (n=64 cases), restored → 4 / 4.

Still to do before a board run: hook the cases into G's repeat mode (after G's `6a_repeat` patch arrives), the
pre-registration, then G builds on the 24 GB Mac.
