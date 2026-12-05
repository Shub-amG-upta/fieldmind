#pragma once
#include <stdint.h>
#include <stddef.h>
#include <sched.h>
#define HEX_L2_LINE_SIZE 64
extern void nd_sim_pause(void);
static inline void hex_pause(void) { nd_sim_pause(); }
static inline uint32_t hex_ceil_pow2(uint32_t x) { uint32_t p = 1; while (p < x) p <<= 1; return p; }
static inline size_t hex_align_up(size_t v, size_t a) { return (v + a - 1) / a * a; }
extern void nd_sim_window(void);
