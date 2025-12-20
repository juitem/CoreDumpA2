#!/usr/bin/env bash
set -u

# Script to generate core dumps in WSL environment using GDB workaround
# because WSL intercepts kernel core dumps.

BASE_DIR="$(dirname "$0")/.."
BIN_DIR="$BASE_DIR/build/bin"
CORES_DIR="$BASE_DIR/build/cores"

# Demos to run
DEMOS=("demo_stackoverflow" "demo_doublefree" "demo_useafterfree" "demo_bufferoverflow" "demo_divzero" "demo_abort")

echo "=========================================="
echo "   WSL Core Dump Generator (via GDB)"
echo "=========================================="

# Ensure directories exist
mkdir -p "$CORES_DIR"
rm -f "$CORES_DIR"/core_*

# Check build
if [ ! -d "$BIN_DIR" ]; then
    echo "[!] Binaries not found in $BIN_DIR. Running make..."
    make -C "$BASE_DIR" > /dev/null
fi

for demo in "${DEMOS[@]}"; do
    TARGET="$BIN_DIR/$demo"
    CORE_NAME="core_$demo"
    CORE_PATH="$CORES_DIR/$CORE_NAME"
    
    if [ ! -x "$TARGET" ]; then
        echo "[!] Skipping $demo (binary not found)"
        continue
    fi
    
    echo "[*] Running $demo..."
    
    # Run under GDB and force core generation on crash/exit
    # For some demos (like abort), 'run' triggers the signal, and we catch it.
    gdb -q -batch \
        -ex "file $TARGET" \
        -ex "run" \
        -ex "generate-core-file $CORE_PATH" \
        -ex "quit" \
        > /dev/null 2>&1
        
    if [ -f "$CORE_PATH" ]; then
        echo "    -> Generated: $CORE_NAME"
    else
        echo "    -> FAILED to generate core for $demo"
    fi
done

echo "=========================================="
echo "Generation complete. Cores saved in $CORES_DIR"
ls -lh "$CORES_DIR"
