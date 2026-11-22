// Laptop driver for the patched llama.cpp work queue (work-queue.c at nd-wqonce, compiled unchanged except one hook).
// Pattern of the HMX matmul: a task with fewer threads than the pool (activation conversion / output copy) followed by a task
// with all threads (dequantization). Hook: with probability P a worker is delayed D us between reading seqn and the indices.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <stdatomic.h>
#include <pthread.h>
#include <stdatomic.h>
#include "work-queue.h"
extern atomic_uint nd_wq_once, nd_wq_dup_run, nd_wq_dup_any;   // defined by the patched file, or by shim.c for the pinned one
static double P = 0; static int D = 0; static __thread unsigned rs = 12345;
static unsigned rnd(void) { rs = rs * 1103515245u + 12345u; return (rs >> 8) & 0xffffff; }
void nd_sim_window(void) { if (P > 0 && rnd() < P * 0x1000000) usleep(D); }
void nd_sim_pause(void) { }
typedef struct { atomic_int exec[16]; atomic_int running; int work; } tdata;
static void func(unsigned n, unsigned i, void *p) {
    tdata *d = p; (void) n; atomic_fetch_add(&d->running, 1); atomic_fetch_add(&d->exec[i], 1);
    volatile double x = 0; for (int k = 0; k < d->work * (1 + (int) i); k++) x += k * 1e-9;
    atomic_fetch_sub(&d->running, 1);
}
static atomic_long done = 0;
static void *watch(void *a) { long last = -1; for (;;) { sleep(2); long c = atomic_load(&done); if (c == last) { printf("HANG after %ld tasks\n", c); fflush(stdout); _exit(3); } last = c; } return a; }
int main(int argc, char **argv) {
    int once = atoi(argv[1]); P = atof(argv[2]); D = atoi(argv[3]); long N = atol(argv[4]); unsigned nt = atoi(argv[5]);
    size_t sz = work_queue_sizeof(nt, 16, 1 << 16); void *mem = aligned_alloc(work_queue_alignof(), (sz + 4095) / 4096 * 4096);
    work_queue_t q = work_queue_init(mem, nt, 16, 1 << 16); work_queue_wakeup(q);
    atomic_store(&nd_wq_once, (unsigned) once);
    tdata *T = calloc(N, sizeof(tdata)); pthread_t w; pthread_create(&w, 0, watch, 0);
    long early = 0;
    for (long t = 0; t < N; t++) {
        unsigned n = (argc > 6 && atoi(argv[6]) == 1) ? nt : ((t % 2 == 0) ? 2 : nt); T[t].work = 200;
        work_queue_run(q, func, &T[t], n);
        if (atomic_load(&T[t].running) != 0) early++;          // main continued while a thread was still inside the task
        for (unsigned i = 0; i < n; i++) if (atomic_load(&T[t].exec[i]) == 0) { early++; break; }   // or had not started it
        atomic_fetch_add(&done, 1);
    }
    usleep(200000);
    long twice = 0, tasks_twice = 0;
    for (long t = 0; t < N; t++) { int any = 0; for (int i = 0; i < 16; i++) if (atomic_load(&T[t].exec[i]) > 1) { twice += atomic_load(&T[t].exec[i]) - 1; any = 1; } tasks_twice += any; }
    printf("once=%d P=%g D=%dus tasks=%ld threads=%u | second runs seen by the task: %ld (in %ld tasks) | main early: %ld | "
           "counters dup_run %u dup_any %u\n", once, P, D, N, nt, twice, tasks_twice, early,
           atomic_load(&nd_wq_dup_run), atomic_load(&nd_wq_dup_any));
    return 0;
}
