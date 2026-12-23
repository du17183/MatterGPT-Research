/* Single-thread native topology telemetry. Calls leave ABI and arithmetic intact. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdint.h>
#include <stdlib.h>
#include <time.h>

struct timings {
    uint64_t calls;
    uint64_t ns;
    uint64_t max_n;
};

static _Thread_local struct timings totals[3];
static void *library; /* initialized on the first call in the single-thread recorder */

static uint64_t stamp(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000u + (uint64_t)t.tv_nsec;
}

static void *symbol(const char *name) {
    if (library == NULL) {
        const char *path = getenv("P353_OBSERVE_LAPACK");
        if (path == NULL) abort();
        library = dlopen(path, RTLD_NOLOAD | RTLD_LAZY);
        if (library == NULL) abort();
    }
    void *ptr = dlsym(library, name);
    if (ptr == NULL) abort();
    return ptr;
}

static void add(int code, int n, uint64_t elapsed) {
    struct timings *out = &totals[code];
    out->calls++;
    out->ns += elapsed;
    if (n > 0 && (uint64_t)n > out->max_n) out->max_n = (uint64_t)n;
}

struct timings p353_read_slot(int i) {
    struct timings out = totals[i];
    totals[i] = (struct timings){0};
    return out;
}

void dsyev_(char *job, char *uplo, int *n, double *a, int *lda, double *w,
            double *work, int *lwork, int *info, size_t joblen, size_t uplolen) {
    typedef void (*driver)(char *, char *, int *, double *, int *, double *, double *,
                           int *, int *, size_t, size_t);
    static _Thread_local driver real;
    if (real == NULL) real = (driver)symbol("dsyev_");
    uint64_t start = stamp();
    real(job, uplo, n, a, lda, w, work, lwork, info, joblen, uplolen);
    add(0, *n, stamp() - start);
}

void dsytrf_(char *uplo, int *n, double *a, int *lda, int *piv,
             double *work, int *lwork, int *info, size_t uplolen) {
    typedef void (*driver)(char *, int *, double *, int *, int *, double *, int *, int *, size_t);
    static _Thread_local driver real;
    if (real == NULL) real = (driver)symbol("dsytrf_");
    uint64_t start = stamp();
    real(uplo, n, a, lda, piv, work, lwork, info, uplolen);
    add(1, *n, stamp() - start);
}

void ssytrf_(char *uplo, int *n, float *a, int *lda, int *piv,
             float *work, int *lwork, int *info, size_t uplolen) {
    typedef void (*driver)(char *, int *, float *, int *, int *, float *, int *, int *, size_t);
    static _Thread_local driver real;
    if (real == NULL) real = (driver)symbol("ssytrf_");
    uint64_t start = stamp();
    real(uplo, n, a, lda, piv, work, lwork, info, uplolen);
    add(2, *n, stamp() - start);
}
