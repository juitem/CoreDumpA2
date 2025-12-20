#!/usr/bin/env bash
set -euo pipefail
make crash_tlv_guard_nodwarf
./crash_tlv_guard_nodwarf
