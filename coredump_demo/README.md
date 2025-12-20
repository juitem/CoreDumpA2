# coredump_demo

This folder contains small C programs to generate core dumps for building a coredump analyzer.

## Files
- `crash_demo.c`: spawns threads, allocates heap blocks with ASCII markers, creates an mmap region, then crashes with SIGSEGV.
- `core_target.c`: long-running target for `gdb gcore` (no crash required).
- `Makefile`: build helpers.

## Build
```bash
make
```

## Run (intentional crash)
```bash
./crash_demo
```

## Run (long-running)
```bash
./core_target
```

## Searching inside core
Useful ASCII markers to locate:
- `CORE_DEMO_v1`
- `HEAP_BLOCK:`
- `THREAD_HEAP_TAG:`
- `MMAP_DEMO_v1`
- `MMAP_PAYLOAD:`
