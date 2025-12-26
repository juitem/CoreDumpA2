#!/usr/bin/env bash
set -euo pipefail
# Target binary
TARGET_NAME="crash_tlv_guard"
TARGET_BIN="coredump_demo_plus/build/bin/$TARGET_NAME"
CORE_FILE="core.gcore.$TARGET_NAME"

# Build
make -C coredump_demo_plus

echo "[*] Starting $TARGET_BIN in background..."
"$TARGET_BIN" &
PID=$!
echo "    PID=$PID"
sleep 1

OS_NAME=$(uname -s)

if [ "$OS_NAME" == "Darwin" ]; then
    echo "[*] macOS detected. Using LLDB to save core..."
    # LLDB attach and save core
    if command -v lldb &> /dev/null; then
        lldb --batch \
            -o "attach $PID" \
            -o "process save-core \"$CORE_FILE\"" \
            -o "detach" \
            -o "quit" \
            > /dev/null 2>&1
    else
        echo "[!] LLDB not found."
    fi
else
    echo "[*] Linux detected. Using GDB gcore..."
    # GDB gcore
    gdb -q -p "$PID" -batch -ex "gcore $CORE_FILE" -ex "detach" -ex "quit"
fi

echo "[*] Killing process $PID"
kill -9 "$PID" || true

if [ -f "$CORE_FILE" ]; then
    echo "[+] Core generated: $CORE_FILE"
    ls -lh "$CORE_FILE"
else
    echo "[!] Failed to generate core."
fi
