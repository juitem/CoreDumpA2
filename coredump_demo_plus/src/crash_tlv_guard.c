// crash_tlv_guard.c
// Purpose: Generate a core dump containing:
// - Fixed-format TLV ring buffer (global)
// - JSON and CBOR payload examples inside TLVs
// - Guard pages (PROT_NONE) to force a deterministic crash via illegal access
// - Intentional stack corruption pattern (overflow into canaries)
// - Multiple threads
//
// Build (debug):   gcc -g -O0 -fno-omit-frame-pointer -pthread -o crash_tlv_guard crash_tlv_guard.c
// Build (no DWARF): gcc -O0 -fno-omit-frame-pointer -pthread -o crash_tlv_guard_nodwarf crash_tlv_guard.c && strip --strip-all crash_tlv_guard_nodwarf
// Run:             ./crash_tlv_guard  (will crash intentionally)

#define _GNU_SOURCE
#include <errno.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>

enum {
    TLV_TEXT = 1,
    TLV_JSON = 2,
    TLV_CBOR = 3,
    TLV_BIN  = 4,
};

typedef struct __attribute__((packed)) TlvHdr {
    uint16_t type;
    uint16_t len;
    uint32_t seq;
    uint64_t ts_ns;
} TlvHdr;

#define RING_BYTES (256 * 1024)
static uint8_t g_ring[RING_BYTES];
static uint32_t g_ring_wr = 0;
static uint32_t g_ring_seq = 0;

static void set_core_unlimited(void) {
    struct rlimit rl;
    rl.rlim_cur = RLIM_INFINITY;
    rl.rlim_max = RLIM_INFINITY;
    if (setrlimit(RLIMIT_CORE, &rl) != 0) {
        fprintf(stderr, "setrlimit(RLIMIT_CORE) failed: %s\n", strerror(errno));
    }
}

static uint64_t now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static void ring_write(uint16_t type, const void *payload, uint16_t len) {
    TlvHdr h;
    h.type = type;
    h.len  = len;
    h.seq  = ++g_ring_seq;
    h.ts_ns = now_ns();

    const size_t total = sizeof(TlvHdr) + (size_t)len;
    if (total > RING_BYTES) return;

    if (g_ring_wr + total > RING_BYTES) {
        g_ring_wr = 0;
    }

    memcpy(&g_ring[g_ring_wr], &h, sizeof(h));
    memcpy(&g_ring[g_ring_wr + sizeof(h)], payload, len);
    g_ring_wr += (uint32_t)total;
}

static size_t cbor_encode_demo(uint8_t *out, size_t cap, int pid) {
    // Minimal CBOR: {"pid": <pid>, "msg":"hello"}
    uint8_t tmp[64];
    size_t n = 0;

    tmp[n++] = 0xA2;
    tmp[n++] = 0x63; tmp[n++] = 'p'; tmp[n++] = 'i'; tmp[n++] = 'd';
    if (pid < 24) {
        tmp[n++] = (uint8_t)pid;
    } else {
        tmp[n++] = 0x18;
        tmp[n++] = (uint8_t)pid;
    }
    tmp[n++] = 0x63; tmp[n++] = 'm'; tmp[n++] = 's'; tmp[n++] = 'g';
    tmp[n++] = 0x65; tmp[n++] = 'h'; tmp[n++] = 'e'; tmp[n++] = 'l'; tmp[n++] = 'l'; tmp[n++] = 'o';

    if (n > cap) return 0;
    memcpy(out, tmp, n);
    return n;
}

static void *worker(void *arg) {
    long idx = (long)arg;

    char msg[128];
    snprintf(msg, sizeof(msg), "WORKER thread=%ld pid=%d", idx, getpid());
    ring_write(TLV_TEXT, msg, (uint16_t)strlen(msg) + 1);

    while (1) usleep(10 * 1000);
    return NULL;
}

static void *make_guarded_region(size_t page_sz, uint8_t **rw_page_out) {
    const size_t total = page_sz * 3;
    void *base = mmap(NULL, total, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (base == MAP_FAILED) {
        fprintf(stderr, "mmap failed: %s\n", strerror(errno));
        return NULL;
    }

    if (mprotect(base, page_sz, PROT_NONE) != 0) {
        fprintf(stderr, "mprotect(guard1) failed: %s\n", strerror(errno));
    }
    if (mprotect((uint8_t*)base + 2 * page_sz, page_sz, PROT_NONE) != 0) {
        fprintf(stderr, "mprotect(guard2) failed: %s\n", strerror(errno));
    }

    uint8_t *rw = (uint8_t *)base + page_sz;
    *rw_page_out = rw;

    snprintf((char*)rw, 256, "GUARD_PAGE_REGION: pid=%d page_sz=%zu", getpid(), page_sz);

    for (size_t i = 256; i < page_sz; i++) {
        rw[i] = (uint8_t)(i & 0xFF);
    }

    return base;
}

static void make_stack_corruption_pattern(void) {
    volatile uint64_t canary1 = 0x1111111122222222ULL;
    volatile uint64_t canary2 = 0x3333333344444444ULL;

    volatile char marker[32];
    memcpy((void*)marker, "STACK_MARKER:TLV_GUARD", 22);

    volatile uint8_t buf[16];
    for (int i = 0; i < 16; i++) buf[i] = (uint8_t)(0xD0 + i);

    for (int i = 0; i < 64; i++) {
        ((volatile uint8_t*)buf)[i] = (uint8_t)(0xE0 + (i & 0x1F));
    }

    if (canary1 == 0 || canary2 == 0) {
        fprintf(stderr, "canary values: %llx %llx\n",
                (unsigned long long)canary1, (unsigned long long)canary2);
    }
}

static void crash_by_guard_page(void *guard_base) {
    fprintf(stderr, "About to crash by touching a guard page (SIGSEGV)...\n");
    fflush(stderr);

    volatile uint8_t *p = (volatile uint8_t *)guard_base;
    *p = 0xAA;
}

int main(void) {
    set_core_unlimited();

    const char *hello = "TLV_RING:HELLO";
    ring_write(TLV_TEXT, hello, (uint16_t)strlen(hello) + 1);

    char json[256];
    snprintf(json, sizeof(json),
             "{\"magic\":\"JSON_DEMO_v1\",\"pid\":%d,\"note\":\"search this in core\"}",
             getpid());
    ring_write(TLV_JSON, json, (uint16_t)strlen(json) + 1);

    uint8_t cbor[64];
    size_t cbor_n = cbor_encode_demo(cbor, sizeof(cbor), getpid() & 0xFF);
    if (cbor_n > 0) {
        ring_write(TLV_CBOR, cbor, (uint16_t)cbor_n);
    }

    size_t page_sz = (size_t)sysconf(_SC_PAGESIZE);
    uint8_t *rw_page = NULL;
    void *guard_base = make_guarded_region(page_sz, &rw_page);

    char ptrmsg[128];
    snprintf(ptrmsg, sizeof(ptrmsg), "PTRS rw_page=%p guard_base=%p", (void*)rw_page, guard_base);
    ring_write(TLV_TEXT, ptrmsg, (uint16_t)strlen(ptrmsg) + 1);

    pthread_t th[3];
    for (long i = 0; i < 3; i++) {
        pthread_create(&th[i], NULL, worker, (void*)i);
    }

    make_stack_corruption_pattern();

    usleep(5000 * 1000);
    crash_by_guard_page(guard_base);
    return 0;
}
