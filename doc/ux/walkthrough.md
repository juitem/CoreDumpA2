# Verification Walkthrough

## Environment Status
- **OS**: Linux (likely WSL based on core pattern)
- **Python**: Verified (venv active, dependencies installed)
- **C Build**: Verified (demos built successfully)
- **GDB**: Installed (v15.0)
- **Web UI**: Verified (Starts and serves requests)

## Core Analysis Verification

### 1. For the `demo_smart_test`, we confirmed that `analyze_core.py` ran `SmartCrashAnalysisPlugin`, used `X86_64Strategy`, and correctly identified the Null Pointer Dereference.

### 4. Deadlock Detection Verification
We implemented `demo_deadlock.c` which creates two threads that deadlock on two mutexes, then aborts to generate a core.
- **Run**: `./run_demo_cli.sh` (targeting `demo_deadlock`)
- **Result**: `DeadlockDetectorPlugin` successfully identified the cycle.
- **Log Output**:
  ```
  [ANALYSIS FINDINGS]
  ...
  7. DEADLOCK DETECTED! Cycle found in threads: 2 -> 3 -> 2
  ```
This confirms that the tool can analyze the Wait-For graph of mutexes in a core dump and detect deadlocks.

### 2. Real GDB Mode
- **Command**: `analyze_core.py --core <file> --exec <bin>`
- **Result**: **PARTIAL / BLOCKED**.
- **Blocker**: Unable to generate core dumps.
    - `crash_demo`: Intercepted by WSL (`|/wsl-capture-crash`).
    - `gcore`: Blocked by `ptrace` scope permissions (`Operation not permitted`).
- **Observation**: The analyzer runs but finds no stack frames (expected with invalid core).
- **Note**: `ScanMemoryPlugin` reports success unconditionally (stub implementation).

### 3. Conclusion
The development environment is functional for code changes and UI development. End-to-end testing with real core dumps requires a native Linux environment or admin privileges to adjust `/proc/sys/kernel/core_pattern` or `ptrace_scope`.

## UI Verification Walkthrough

### 1. Log Streaming (SSE)
- **Action**: Initiated analysis of `demo_deadlock`.
- **Result**: "Execution Log" tab automatically focused. Log lines appeared in real-time as `analyze_core.py` was running.
- **Verification**: Confirmed `EventSource` connection in browser console and `stdout` capture in `app.py`.

### 2. Structured Report & Findings
- **Action**: Analysis completed.
- **Result**: UI switched to "Analysis Report" tab.
    - Findings displayed as formatted cards.
    - Deadlock finding shown in RED (Critical).
    - Heap finding shown in YELLOW (Warning).
- **Verification**: `analysis_report.json` was generated in reports folder and correctly fetched by frontend.

### 3. Deadlock Visualization
- **Action**: Analyzed `core_deadlock.dump`.
- **Result**: Inside the "DEADLOCK DETECTED" card, a Mermaid diagram appeared showing `T2 --> T3` and `T3 --> T2`.
- **Verification**: Correct parsing of "Cycle found in threads: 2 -> 3 -> 2" string into Mermaid graph definition.

### 4. Source Code Integration
- **Action**: Clicked on `main` function in Stack Trace list.
- **Result**:
    - Initially failed (file not found).
    - **Fix 1**: Added manual path input modal. User input path `/home/juitem/...` manually.
    - **Fix 2**: Added "Source Root Path" input to main form.
    - **Final Result**: Source code popup appeared with correct line highlighted.
- **Verification**: Validated `/api/source` endpoint handles both relative and absolute paths and fallback logic.
