#!/usr/bin/env bash
# Cleans up analysis reports and core dumps

REPORT_DIR="coredump_analyzer/reports"
CORE_FILE="core.dump"

echo "[*] Cleaning up analysis reports..."
if [ -d "$REPORT_DIR" ]; then
    rm -rf "$REPORT_DIR"/*
    echo "[+] Removed all reports in $REPORT_DIR"
else
    echo "[!] Report directory not found: $REPORT_DIR"
fi

if [ -f "$CORE_FILE" ]; then
    rm -f "$CORE_FILE"
    echo "[+] Removed legacy core dump: $CORE_FILE"
fi

echo "[+] Cleanup complete."
