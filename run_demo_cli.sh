#!/usr/bin/env bash
set -u

# Configuration settings
DEMO_DIR="coredump_demo_plus"
BUILD_BIN="$DEMO_DIR/build/bin"
BUILD_BIN="$DEMO_DIR/build/bin"

# Select demo from argument or default
if [ "$#" -eq 1 ]; then
    DEMO_NAME="$1"
else
    DEMO_NAME="demo_doublefree"
fi

TARGET_BIN="$BUILD_BIN/$DEMO_NAME"
# Check if binary exists
if [ ! -f "$TARGET_BIN" ]; then
    echo "[!] Error: Demo binary '$TARGET_BIN' not found."
    echo "Available demos:"
    ls $BUILD_BIN
    exit 1
fi

# Define directories for UI integration
CORES_DIR="$DEMO_DIR/build/cores"
mkdir -p "$CORES_DIR"

# Target core file path: e.g. coredump_demo_plus/build/cores/core_demo_doublefree.dump
CORE_FILE="${CORES_DIR}/core_${DEMO_NAME}.dump"

echo "=========================================="
echo "   Core Dump Analysis CLI Demo"
echo "=========================================="

# 1. Build Demos (Only if not already built or requested?)
# For now, let's keep building to ensure freshness, but suppress output
echo "[*] Ensuring demos are built..."
make -C $DEMO_DIR > /dev/null
if [ $? -ne 0 ]; then
    echo "[!] Build failed."
    exit 1
fi
echo "[+] Build complete."

# 2. Cleanup previous runs
rm -f $CORE_FILE

# 3. specific GDB command to# Run the binary under GDB to generate a core dump
# We use -batch to run non-interactively
# -ex "run" starts the program. It should crash.
# -ex "generate-core-file core.dump" saves the core.
# Note: In a real crash scenario, the kernel handles this. Here we force it/catch it.
# For demos that don't crash immediately (like deadlock), we might need a different approach (timeout + gcore).
# But for now, let's assume they crash or we force a crash.

echo "[*] Running $DEMO_NAME under GDB..."
gdb -batch \
    -ex "file $TARGET_BIN" \
    -ex "run" \
    -ex "generate-core-file $CORE_FILE" \
    -ex "quit" \
    > /dev/null 2>&1

# 4. Check core existence
if [ -f "$CORE_FILE" ]; then
    echo "[+] Core dump captured: $CORE_FILE"
else
    echo "[!] Failed to generate core dump. GDB log:"
    # Re-run with output if failed (for debugging, but we'll just show error)
    echo "    (Try running manually: gdb ...)"
    exit 1
fi

# 5. Run Analyzer
echo "[*] Starting Analyzer..."
echo "------------------------------------------"
./venv/bin/python3 coredump_analyzer/analyze_core.py --core "$CORE_FILE" --exec "$TARGET_BIN"
echo "------------------------------------------"
echo "[+] Demo Complete."
