#!/usr/bin/env bash
# Cleans up analysis reports and core dumps

REPORT_DIR="coredump_analyzer/reports"
CORE_FILE="core.dump"

echo "[*] Cleaning up analysis reports..."
if [ -d "$REPORT_DIR" ]; then
    rm -rf "$REPORT_DIR"/*
    echo "[+] Removed all reports in $REPORT_DIR"
fi

# Clean build artifacts
if [ -d "coredump_demo_plus/build" ]; then
    rm -rf "coredump_demo_plus/build"
    echo "[+] Removed build directory"
fi

# Clean logs
if [ -d "logs" ]; then
    rm -rf "logs"
    echo "[+] Removed logs directory"
fi

# Clean Python cache
find . -type d -name "__pycache__" -exec rm -rf {} +
echo "[+] Removed __pycache__ directories"

# Clean cores
rm -f *.dump
rm -f coredump_demo_plus/build/cores/*.dump
rm -rf /cores/core.* 2>/dev/null || true # Attempt to clean macOS cores if permission allows (likely won't but safe to try)
echo "[+] Cleanup core dumps"

echo "[+] Cleanup complete."
