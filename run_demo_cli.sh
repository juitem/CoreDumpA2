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

# Detect OS
OS_NAME=$(uname -s)

# Add Homebrew to PATH just in case
export PATH="/opt/homebrew/bin:$PATH"

# Detect GDB
GDB_CMD="gdb"
if command -v gdb-multiarch &> /dev/null; then
    GDB_CMD="gdb-multiarch"
elif command -v gdb &> /dev/null; then
    GDB_CMD="gdb"
else
    # Only fail if not on macOS (on macOS we strictly need GDB for analysis, but maybe we can warn later)
    echo "[!] GDB not found in PATH."
    # Try one last guess
    if [ -f "/opt/homebrew/bin/gdb" ]; then
        GDB_CMD="/opt/homebrew/bin/gdb"
        echo "[*] Found GDB at $GDB_CMD"
    else
         echo "Please install it: brew install gdb"
         exit 1
    fi
fi

# Strategy for obtaining Core Dump
if [ "$OS_NAME" == "Darwin" ]; then
    echo "[*] macOS detected. Using LLDB to generate core dump..."
    
    # Check for LLDB
    if ! command -v lldb &> /dev/null; then
        echo "[!] LLDB not found. Cannot generate core dump."
        exit 1
    fi
    
    # Run LLDB: Load binary -> Run -> (On Crash, use -k) -> Save Core -> Quit
    # -o: Run immediately
    # -k: Run on crash
    
    lldb --batch \
        -o "target create $TARGET_BIN" \
        -o "run" \
        -k "process save-core \"$CORE_FILE\"" \
        -k "quit" \
        > /dev/null 2>&1
        
    echo "[*] LLDB execution finished."

else
    # LINUX / WSL Strategy (GDB Generation)
    echo "[*] Linux/WSL detected. Running $DEMO_NAME under GDB ($GDB_CMD)..."
    $GDB_CMD -batch \
        -ex "file $TARGET_BIN" \
        -ex "run" \
        -ex "generate-core-file $CORE_FILE" \
        -ex "quit" \
        > /dev/null 2>&1
fi

# 4. Check core existence (Generic)
if [ -f "$CORE_FILE" ]; then
    echo "[+] Target core Dump: $CORE_FILE"
else
    echo "[!] Failed to locate core dump at $CORE_FILE."
    if [ "$OS_NAME" != "Darwin" ]; then
        echo "    (Linux/WSL: GDB failed to generate it.)"
    else
        echo "    (macOS: Check /cores directory permissions.)"
    fi
    exit 1
fi

# 5. Run Analyzer
echo "[*] Starting Analyzer..."
echo "------------------------------------------"
# Use python3 directly if venv not found
PYTHON_CMD="python3"
if [ -f "./venv/bin/python3" ]; then
    PYTHON_CMD="./venv/bin/python3"
fi

$PYTHON_CMD coredump_analyzer/analyze_core.py --core "$CORE_FILE" --exec "$TARGET_BIN" --gdb-path "$GDB_CMD"
echo "------------------------------------------"
echo "[+] Demo Complete."
