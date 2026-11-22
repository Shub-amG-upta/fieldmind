// llama.cpp's flash-attention block-size search (htp/flash-attn-ops.h at the pin, compiled unchanged).
// stdin "qo_len kv_len n_threads"; stdout "Br Bc ok". Llama 3.2 3B: G = 3, DK = DV = 128, 24 heads, Q in F32, no sinks, VTCM 8 MB.
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include "flash-attn-ops.h"
int main(void) {
    size_t q, kv, nt;
    while (scanf("%zu %zu %zu", &q, &kv, &nt) == 3) {
        size_t Br = 0, Bc = 0;
        int r = hmx_fa_find_chunk_size(&Br, &Bc, 3, 128, 128, q, kv, 8u << 20, nt, true, false, 24);
        printf("%zu %zu %d\n", Br, Bc, r);
    }
    return 0;
}
