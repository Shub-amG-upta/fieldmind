/* Task #3 (paper_nd/TASKS.md): the pinned llama.cpp HMX chunk solver, compiled on the laptop.
 *
 * Includes the pinned (99b95488c) ggml/src/ggml-hexagon/htp/matmul-ops.h unchanged and calls the same function the
 * backend calls for a 2-D HMX matmul (ggml-hexagon.cpp, ggml_hexagon_precompute_hmx_mm_params, simple 2-D path):
 *   htp_mm_hmx_solve_2d_params(wtype, K, 0, N_pad, M_pad, M, n_threads, htp_mm_hmx_pipeline(M), false,
 *                              htp_mm_get_weight_aligned_tile_size(wtype), 0, vtcm_budget, ...)
 * Build: clang -O0 -w -I$SRC/ggml/src/ggml-hexagon/htp -I$SRC/ggml/src/ggml-hexagon -I$SRC/ggml/include \
 *              -o nd_shape_probe bench/nd_shape_probe.c
 * Usage: nd_shape_probe wtype K N M n_threads vtcm_bytes  ->  "ok m_chunk n_chunk act_threads vtcm_size pipeline"
 */
#include <stdio.h>
#include <stdlib.h>
#include "matmul-ops.h"

int main(int argc, char **argv) {
    if (argc != 7) { fprintf(stderr, "usage: %s wtype K N M n_threads vtcm_bytes\n", argv[0]); return 2; }
    int wtype = atoi(argv[1]);
    uint32_t k = (uint32_t) atoi(argv[2]), n = (uint32_t) atoi(argv[3]), m = (uint32_t) atoi(argv[4]);
    int nt = atoi(argv[5]);
    size_t budget = (size_t) strtoull(argv[6], 0, 10);
    uint32_t m_pad = (m + 31) / 32 * 32, n_pad = (n + 31) / 32 * 32;
    size_t mc = 0, nc = 0, vs = 0;
    int at = 0;
    bool pipe = htp_mm_hmx_pipeline(m);
    bool ok = htp_mm_hmx_solve_2d_params(wtype, k, 0, n_pad, m_pad, m, nt, pipe, false,
                                         htp_mm_get_weight_aligned_tile_size(wtype), 0, budget, &mc, &nc, &at, &vs);
    printf("%d %zu %zu %d %zu %d\n", ok, mc, nc, at, vs, pipe);
    return 0;
}
