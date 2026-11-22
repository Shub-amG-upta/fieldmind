// Task 11.24: llama.cpp's own host-side HMX parameter solver (htp/matmul-ops.h at 99b95488c, compiled unchanged).
// stdin lines "k n rows threads"; stdout "act m_chunk n_chunk ok". Q4_0 weights (GGML type 2), VTCM 8 MB (both boards' hwinfo).
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include "matmul-ops.h"
int main(void) {
    unsigned k, n, rows; int nt;
    while (scanf("%u %u %u %d", &k, &n, &rows, &nt) == 4) {
        size_t mc = 0, nc = 0, vs = 0; int act = 0; unsigned mp = (rows + 31) / 32 * 32;
        bool ok = htp_mm_hmx_solve_2d_params(2, k, 0, n, mp, rows, nt, rows > 32, false, htp_mm_get_weight_aligned_tile_size(2),
                                             0, 8u << 20, &mc, &nc, &act, &vs);
        printf("%d %zu %zu %d\n", act, mc, nc, ok ? 1 : 0);
    }
    return 0;
}
