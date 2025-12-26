#!/usr/bin/env bash
set -euo pipefail
# Build and run crash_demo
DEMO_BIN="coredump_demo_plus/build/bin/crash_demo"

# Ensure build
make -C coredump_demo_plus

echo "[*] Running crash_demo..."
"$DEMO_BIN"
