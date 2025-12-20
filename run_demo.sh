#!/bin/bash

# Wrapper script to run demos easily

echo "=========================================="
echo "   Core Dump Analysis Demo Runner"
echo "=========================================="
echo "Usage: ./run_demo.sh [demo_name]"
echo "Available demos:"
echo "  - demo_doublefree (default)"
echo "  - demo_deadlock"
echo "  - demo_null_pointer"
echo "  - demo_stack_overflow"
echo "=========================================="

DEMO_NAME=${1:-demo_doublefree}

echo "[*] Running: $DEMO_NAME"
./run_demo_cli.sh "$DEMO_NAME"
