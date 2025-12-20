#!/bin/bash
../generate_scenarios.sh
python3 ../coredump_analyzer/analyze_core.py --core build/cores/core_demo_stackoverflow --exec build/bin/demo_stackoverflow
