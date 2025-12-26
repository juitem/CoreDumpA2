#!/bin/bash
# test_all_demos.sh
# Runs all defined demos in sequence to verify macOS analysis

# List of demos from Makefile
DEMOS=(
    "demo_doublefree"
    "demo_stackoverflow"
    "demo_useafterfree"
    "demo_bufferoverflow"
    "demo_divzero"
    "demo_abort"
    # "demo_deadlock" # Deadlock doesn't crash immediately, might hang LLDB batch
    "demo_smart_test"
)

echo "========================================"
echo "    Running All Core Dump Demos"
echo "========================================"

FAILED_DEMOS=()

for DEMO in "${DEMOS[@]}"; do
    echo ""
    echo ">>> Running $DEMO ..."
    ./run_demo_cli.sh "$DEMO"
    
    RET=$?
    if [ $RET -ne 0 ]; then
        echo "[!] Demo $DEMO FAILED with exit code $RET"
        FAILED_DEMOS+=("$DEMO")
    else
        echo "[+] Demo $DEMO SUCCESS"
    fi
    
    # Small pause
    sleep 1
done

echo ""
echo "========================================"
if [ ${#FAILED_DEMOS[@]} -eq 0 ]; then
    echo "ALL DEMOS PASSED!"
    exit 0
else
    echo "SOME DEMOS FAILED:"
    for FAIL in "${FAILED_DEMOS[@]}"; do
        echo " - $FAIL"
    done
    exit 1
fi
