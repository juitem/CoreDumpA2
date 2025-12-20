# coredump_demo_plus

## Programs
- `crash_demo.c`: threads + heap/mmap markers + SIGSEGV crash
- `core_target.c`: long-running; use `gdb gcore`
- `crash_tlv_guard.c`: TLV ring buffer + JSON/CBOR TLVs + guard pages + stack corruption pattern + threads + SIGSEGV crash
- `crash_tlv_guard_nodwarf`: stripped/no-DWARF build (see Makefile)

## Build
```bash
make
```

## Run
```bash
./crash_demo
./crash_tlv_guard
./crash_tlv_guard_nodwarf
```

## gcore
```bash
./run_gcore.sh
```

## Search markers in core
- `CORE_DEMO_v1`
- `HEAP_BLOCK:`
- `THREAD_HEAP_TAG:`
- `MMAP_DEMO_v1`
- `MMAP_PAYLOAD:`
- `TLV_RING:HELLO`
- `JSON_DEMO_v1`
- `STACK_MARKER:TLV_GUARD`
- `GUARD_PAGE_REGION:`
