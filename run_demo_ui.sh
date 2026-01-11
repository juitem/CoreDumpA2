#!/bin/bash

# Script to run the Core Dump UI Demo

# Ensure we are in the project root
cd "$(dirname "$0")"

# Check for venv
if [ -d "venv" ]; then
    echo "[*] Using virtual environment..."
    PYTHON="./venv/bin/python3"
else
    echo "[!] Virtual environment not found at ./venv"
    echo "    Attempting to use system python3..."
    PYTHON="python3"
fi

# Set PYTHONPATH to include the current directory so modules can be imported
export PYTHONPATH=$PYTHONPATH:$(pwd)

echo "=========================================="
echo "   Core Dump Analysis UI Demo"
echo "=========================================="
echo "[*] Starting Flask Application..."
echo "    Access the UI at: http://127.0.0.1:5000"
echo "    Press Ctrl+C to stop"
echo "=========================================="

# Run the app
$PYTHON coredump_ui/app.py
