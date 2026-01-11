#!/bin/bash

# run_mac_analysis.sh
# Helper script to run CoreDump Analyzer on macOS

CORE_FILE="$1"
EXEC_FILE="$2"
SYSROOT="$3"

if [ -z "$CORE_FILE" ] || [ -z "$EXEC_FILE" ]; then
    echo "Usage: ./run_mac_analysis.sh <core_file> <executable> [sysroot]"
    exit 1
fi

# Detect GDB
GDB_PATH="gdb"
if command -v gdb-multiarch &> /dev/null; then
    GDB_PATH="gdb-multiarch"
    echo "[*] Found gdb-multiarch, using it."
elif command -v gdb &> /dev/null; then
    GDB_PATH="gdb"
    echo "[*] Found standard gdb."
else
    echo "[!] GDB not found. Please install it (e.g., brew install gdb)."
    echo "[!] Running in MOCK mode for demonstration."
    # Fail gracefully or run mock? Let's warn and fail for now unless forced.
    # exit 1
fi

# Get absolute paths
CORE_ABS=$(abspath "$CORE_FILE")
# abspath function might not be available, let's use python to get it or standard pwd
CORE_ABS=$(python3 -c "import os; print(os.path.abspath('$CORE_FILE'))")
EXEC_ABS=$(python3 -c "import os; print(os.path.abspath('$EXEC_FILE'))")

CMD="python3 coredump_analyzer/analyze_core.py --core \"$CORE_ABS\" --exec \"$EXEC_ABS\" --gdb-path \"$GDB_PATH\""

if [ ! -z "$SYSROOT" ]; then
    SYSROOT_ABS=$(python3 -c "import os; print(os.path.abspath('$SYSROOT'))")
    CMD="$CMD --sysroot \"$SYSROOT_ABS\""
fi

echo "[*] Running Command:"
echo "$CMD"
echo "---------------------------------------------------"

eval $CMD
