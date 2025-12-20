// core_target.c
// Purpose: A long-running process that keeps deterministic data in memory.
// Useful to generate core without crashing via gdb "gcore".
//
// Build: gcc -g -O0 -fno-omit-frame-pointer -o core_target core_target.c
// Run:   ./core_target

#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <unistd.h>

static void set_core_unlimited(void) {
    struct rlimit rl;
    rl.rlim_cur = RLIM_INFINITY;
    rl.rlim_max = RLIM_INFINITY;
    if (setrlimit(RLIMIT_CORE, &rl) != 0) {
        fprintf(stderr, "setrlimit(RLIMIT_CORE) failed: %s\n", strerror(errno));
    }
}

int main(void) {
    set_core_unlimited();

    size_t sz = 8 * 1024 * 1024;
    uint8_t *buf = (uint8_t *)malloc(sz);
    if (!buf) return 1;

    memset(buf, 0xCC, sz);
    snprintf((char *)buf, 256,
             "CORE_TARGET: pid=%d size=%zu MAGIC=0x%llx",
             getpid(), sz, (unsigned long long)0xAABBCCDDEEFF0011ULL);

    printf("core_target running. pid=%d\n", getpid());
    fflush(stdout);

    while (1) {
        sleep(1);
    }
    return 0;
}
