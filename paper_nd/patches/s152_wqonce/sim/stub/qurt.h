#pragma once
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
typedef pthread_t qurt_thread_t;
typedef struct { int dummy; } qurt_thread_attr_t;
static inline void qurt_thread_attr_init(qurt_thread_attr_t *a) { (void) a; }
static inline void qurt_thread_attr_set_stack_addr(qurt_thread_attr_t *a, void *p) { (void) a; (void) p; }
static inline void qurt_thread_attr_set_stack_size(qurt_thread_attr_t *a, unsigned s) { (void) a; (void) s; }
static inline void qurt_thread_attr_set_name(qurt_thread_attr_t *a, const char *n) { (void) a; (void) n; }
static inline void qurt_thread_attr_set_priority(qurt_thread_attr_t *a, int p) { (void) a; (void) p; }
static inline int qurt_thread_get_priority(qurt_thread_t t) { (void) t; return 100; }
static inline qurt_thread_t qurt_thread_get_id(void) { return pthread_self(); }
static inline int qurt_thread_create(qurt_thread_t *t, qurt_thread_attr_t *a, void (*fn)(void *), void *arg) {
    (void) a; return pthread_create(t, 0, (void *(*)(void *)) fn, arg); }
static inline int qurt_thread_join(qurt_thread_t t, int *st) { (void) st; return pthread_join(t, 0); }
static inline void qurt_futex_wait(void *addr, int v) { while (atomic_load((atomic_uint *) addr) == (unsigned) v) sched_yield(); }
static inline void qurt_futex_wake(void *addr, int n) { (void) addr; (void) n; }
