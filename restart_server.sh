#!/bin/bash


# Ensure Homebrew bin is in PATH for GDB detection
export PATH="/opt/homebrew/bin:$PATH"

echo "[*] Stopping existing Core Dump UI processes..."

# Find and kill app.py processes
PIDS_APP=$(pgrep -f "coredump_ui/app.py")
if [ -n "$PIDS_APP" ]; then
    echo "    Killing app.py (PIDs: $PIDS_APP)"
    kill -9 $PIDS_APP 2>/dev/null
fi

# Find and kill lingering analyze_core.py processes
PIDS_ANALYZER=$(pgrep -f "coredump_analyzer/analyze_core.py")
if [ -n "$PIDS_ANALYZER" ]; then
    echo "    Killing orphan analyze_core.py (PIDs: $PIDS_ANALYZER)"
    kill -9 $PIDS_ANALYZER 2>/dev/null
fi

echo "[*] Starting Core Dump UI..."
mkdir -p logs
LOG_FILE="logs/ui_$(date +%Y%m%d_%H%M%S).log"
nohup ./venv/bin/python3 coredump_ui/app.py > "$LOG_FILE" 2>&1 &
NEW_PID=$!

echo "[+] Server started with PID $NEW_PID"
echo "    Logs are being written to '$LOG_FILE'"
echo "    Access at: http://127.0.0.1:8000"
