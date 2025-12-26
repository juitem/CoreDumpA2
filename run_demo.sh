#!/bin/bash

# Wrapper script to run demos easily

echo "=========================================="
echo "   Core Dump Analysis Demo Runner"
echo "=========================================="
echo "Usage: ./run_demo.sh [demo_name]"
echo "Available demos:"
echo "  - demo_doublefree (default)"
echo "  - demo_stackoverflow"
echo "  - demo_useafterfree"
echo "  - demo_bufferoverflow"
echo "  - demo_divzero"
echo "  - demo_abort"
echo "  - demo_smart_test"
echo "  - demo_deadlock"
echo "=========================================="

DEMO_NAME=${1:-demo_doublefree}

echo "[*] Running: $DEMO_NAME"
./run_demo_cli.sh "$DEMO_NAME"
