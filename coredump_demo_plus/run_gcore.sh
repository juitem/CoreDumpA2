#!/usr/bin/env bash
set -euo pipefail
make core_target
./core_target &
PID=$!
echo "PID=$PID"
sleep 1
gdb -q -p "$PID" -batch -ex "gcore ./core.gcore.$PID" -ex "detach" -ex "quit"
kill -9 "$PID" || true
ls -lh ./core.gcore."$PID"
