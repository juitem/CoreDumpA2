// crash_demo.c
// Purpose: Generate a deterministic core dump with:
// - Global magic struct
// - Heap blocks with recognizable patterns
// - mmap region with a header + payload
// - Multiple threads
// - Deliberate crash (SIGSEGV)
//
// Build: gcc -g -O0 -fno-omit-frame-pointer -pthread -o crash_demo crash_demo.c
// Run:   ./crash_demo  (will crash intentionally)

#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

typedef struct CrashHeader {
    char     magic[16];        // "CORE_DEMO_v1\0"
    uint32_t version;          // 1
    uint32_t pid;
    uint64_t unix_time;
    uint64_t heap_ptr;         // address of a heap block (for easy searching)
    uint64_t mmap_ptr;         // address of mmap region
    uint64_t reserved[8];
} CrashHeader;

static CrashHeader g_hdr = {
    .magic   = "CORE_DEMO_v1",
    .version = 1,
    .pid     = 0,
    .unix_time = 0,
    .heap_ptr  = 0,
    .mmap_ptr  = 0,
};

static volatile int g_keep_running = 1;

static void set_core_unlimited(void) {
    struct rlimit rl;
    rl.rlim_cur = RLIM_INFINITY;
    rl.rlim_max = RLIM_INFINITY;
    if (setrlimit(RLIMIT_CORE, &rl) != 0) {
        // Not fatal; environment may still allow core dumps.
        fprintf(stderr, "setrlimit(RLIMIT_CORE) failed: %s\n", strerror(errno));
    }
}

static void *worker_thread(void *arg) {
    long idx = (long)arg;

    // Allocate a distinctive heap block for each thread.
    size_t sz = (size_t)(256 * 1024 + idx * 4096);
    uint8_t *buf = (uint8_t *)malloc(sz);
    if (buf) {
        // Fill with a pattern: 0xA0 + idx, plus a short ASCII tag.
        memset(buf, (int)(0xA0 + (idx & 0x1F)), sz);
        const char *tag = "THREAD_HEAP_TAG:";
        memcpy(buf, tag, strlen(tag));
        // Put an index marker.
        snprintf((char *)buf + 64, 64, "thread_index=%ld size=%zu", idx, sz);
    }

    // Spin so threads show up in core.
    while (g_keep_running) {
        usleep(10 * 1000);
    }
    return NULL;
}

static void *make_heap_block(size_t sz, const char *name) {
    uint8_t *p = (uint8_t *)malloc(sz);
    if (!p) return NULL;

    memset(p, 0x5A, sz);
    // Add a searchable ASCII marker at the beginning.
    snprintf((char *)p, sz < 256 ? sz : 256, "HEAP_BLOCK:%s size=%zu pid=%d", name, sz, getpid());

    // Add a repeating 64-bit magic pattern after the header.
    uint64_t *q = (uint64_t *)(p + 256);
    size_t n = (sz > 256) ? (sz - 256) / 8 : 0;
    for (size_t i = 0; i < n; i++) {
        q[i] = 0x1122334455667788ULL ^ (uint64_t)i;
    }
    return p;
}

static void *make_mmap_region(size_t sz, const char *path) {
    int fd = open(path, O_RDWR | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) {
        fprintf(stderr, "open(%s) failed: %s\n", path, strerror(errno));
        return NULL;
    }
    if (ftruncate(fd, (off_t)sz) != 0) {
        fprintf(stderr, "ftruncate failed: %s\n", strerror(errno));
        close(fd);
        return NULL;
    }

    void *m = mmap(NULL, sz, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    close(fd);
    if (m == MAP_FAILED) {
        fprintf(stderr, "mmap failed: %s\n", strerror(errno));
        return NULL;
    }

    // Put a header and some payload into the mapping.
    CrashHeader *h = (CrashHeader *)m;
    memcpy(h->magic, "MMAP_DEMO_v1", 12);
    h->version = 1;
    h->pid = (uint32_t)getpid();
    h->unix_time = (uint64_t)time(NULL);

    uint8_t *payload = (uint8_t *)m + 4096;
    snprintf((char *)payload, 256, "MMAP_PAYLOAD:%s pid=%d", path, getpid());
    for (size_t i = 0; i < 4096; i++) {
        payload[256 + i] = (uint8_t)(i & 0xFF);
    }

    msync(m, sz, MS_SYNC);
    return m;
}

static void crash_now(void) {
    fprintf(stderr, "About to crash (SIGSEGV)...\n");
    fflush(stderr);

    // Deliberate crash:
    volatile uint64_t *p = (uint64_t *)0x0;
    *p = 0xDEADBEEFCAFEBABEULL;
}

int main(int argc, char **argv) {
    (void)argc; (void)argv;

    set_core_unlimited();

    g_hdr.pid = (uint32_t)getpid();
    g_hdr.unix_time = (uint64_t)time(NULL);

    // Create a normal file so there's a predictable file artifact too.
    FILE *nf = fopen("normal_output.txt", "w");
    if (nf) {
        fprintf(nf, "Hello from crash_demo. pid=%d\n", getpid());
        fclose(nf);
    }

    // Heap blocks with markers.
    void *heap1 = make_heap_block(1024 * 1024, "MAIN_HEAP_1MB");
    void *heap2 = make_heap_block(2 * 1024 * 1024, "MAIN_HEAP_2MB");
    g_hdr.heap_ptr = (uint64_t)(uintptr_t)heap1;

    // mmap region with markers.
    void *mm = make_mmap_region(4 * 1024 * 1024, "demo_mmap.bin");
    g_hdr.mmap_ptr = (uint64_t)(uintptr_t)mm;

    // Spawn threads.
    pthread_t th[4];
    for (long i = 0; i < 4; i++) {
        if (pthread_create(&th[i], NULL, worker_thread, (void *)i) != 0) {
            fprintf(stderr, "pthread_create failed\n");
        }
    }

    fprintf(stderr, "Running... pid=%d\n", getpid());
    fflush(stderr);
    sleep(1);

    // Avoid optimizing away pointers.
    if (!heap1 || !heap2 || !mm) {
        fprintf(stderr, "Allocation/mmap failed; still crashing for core.\n");
    }

    crash_now();

    // Unreachable
    g_keep_running = 0;
    for (int i = 0; i < 4; i++) pthread_join(th[i], NULL);
    if (mm) munmap(mm, 4 * 1024 * 1024);
    free(heap1);
    free(heap2);
    return 0;
}
