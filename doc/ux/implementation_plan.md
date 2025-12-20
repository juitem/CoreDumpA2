# CLI Demo Script Implementation Plan

## Goal Description
Create a shell script `run_demo_cli.sh` that automates the core dump analysis workflow without a GUI.
It should:
1.  Build the demo binaries.
2.  Run a selected demo binary to generate a core dump.
3.  Have a strategy to bypass system core dump restrictions (WSL/ptrace) by using GDB directly if possible.
4.  Run the `analyze_core.py` script on the generated core.
5.  Display the report.

## User Review Required
> [!NOTE]
> I will attempt to use `gdb -batch -ex run -ex "generate-core-file"` to generate core dumps. This bypasses the kernel's `core_pattern` which is often intercepted in WSL/container environments.

## Proposed Changes

### Root Directory

#### [NEW] [run_demo_cli.sh](file:///home/juitem/CoreDumpA2/run_demo_cli.sh)
- **Permissions**: Executable (`chmod +x`).
- **Logic**:
    - **Step 1**: Run `make` in `coredump_demo_plus/`.
    - **Step 2**: Select a demo (e.g., `demo_doublefree`).
    - **Step 3**: Execute demo under GDB to capture core:
        ```bash
        gdb -batch -ex "run" -ex "generate-core-file core.dump" ./build/bin/demo_doublefree
        ```
    - **Step 4**: Check if `core.dump` exists.
    - `integrity.py`: `BitFlipDetectorPlugin`
    - `smart_crash.py`: `SmartCrashAnalysisPlugin` (New)
- **Analysis Logic**:
    1.  **Phase 1: Hydration**: Load core, load symbols, gather registers, threads, and stack.
    2.  **Phase 2: Basic Analysis**: Run default plugins to detect general state (e.g., "Segfault in `malloc`?").
    3.  **Phase 3: Conditional Analysis**:
        -   If specific patterns (e.g., specific function names in stack, bad pointers) are found, trigger specialized plugins.
        -   Example: If `HEAP_BLOCK` detected in memory -> Trigger `HeapIntegrityPlugin`.
        -   Example: If suspecting bit-flip -> Trigger `BitFlipDetectorPlugin`.
        -   **[NEW] Smart Analysis**:
            - Check `RIP` for instruction causing crash.
            - Check faulting address in `CR2` (or via signal info).
            - Heuristics:
                - `addr < 0x1000`: Null Pointer Dereference.
                - `addr` near Stack Pointer: Stack Overflow.
                - `instruction == call` && `SP` invalid: Stack Corruption.
    - **Step 5**: Run analyzer:
        ```bash
        python3 coredump_analyzer/analyze_core.py --core core.dump --exec build/bin/demo_doublefree
        ```

### Refactoring: Multi-Architecture Support
- **Goal**: Support x86_64, ARMv7l (Tizen 32-bit), AArch64 (Tizen 64-bit).
- **Design Pattern**: Strategy Pattern (`plugins/arch.py`).
- **Interfaces**:
    - `get_register_names()`: Returns `['rax', 'rbx']` or `['r0', 'pc']`.
    - `parse_instruction(inst_str)`: Handles `mov [rax]` vs `str r1, [r0]`.
    - `is_null_pointer(inst, regs)`: Arch-specific heuristic.
- **Implementation**:
    - `plugins/arch.py`: Defines `ArchStrategy`, `X86_64Strategy`, `ARMv7Strategy`, `AArch64Strategy`.
    - `plugins/arch.py`: Defines `ArchStrategy`, `X86_64Strategy`, `ARMv7Strategy`, `AArch64Strategy`.
    - `plugins/smart_crash.py`: Selects strategy based on `show architecture` output.

### Deadlock Detection Plugin
- **Goal**: Detect deadlocks in multi-threaded applications.
- **Mechanism**:
    1.  Iterate over all threads.
    2.  Check if a thread is blocked in `pthread_mutex_lock` (or similar).
    3.  Extract the mutex address from the function arguments (usually `$rdi` or `$r0`).
    4.  Inspect the `pthread_mutex_t` structure at that address to find the **owner** thread ID.
    5.  Build a "Wait-For" graph (Thread A waits for Mutex M held by Thread B).
    6.  Detect cycles in the graph (A -> B -> A).
- **Implementation**:
    - `plugins/deadlock.py`: `DeadlockDetectorPlugin`.
    - Requires parsing `pthread_mutex_t` (opaque struct, might need `gdb` offset heuristics or symbols).

## Verification Plan

### Automated Tests
- Run `./run_demo_cli.sh` and verify:
    - Core file is created.
    - Analysis report is printed to stdout.

## UI Enhancements Implementation

### Goal Description
Transform `coredump_ui` from a simple file uploader into a rich, interactive analysis dashboard.

### Proposed Changes

#### 1. Real-Time Log Streaming
- **Mechanism**: Server-Sent Events (SSE).
- **Backend (`app.py`)**:
    - Refactor `/analyze` to start background thread.
    - Add `/api/stream/<job_id>` endpoint to yield `stdout/stderr` from `analyze_core.py`.
    - Use `queue` or direct process pipe reading to stream data.
- **Frontend (`index.html`)**:
    - Use `EventSource` to consume stream.
    - Auto-scroll log window.

#### 2. Structured Reporting
- **Backend**:
    - Modify `analyze_core.py` to produce `analysis_report.json` alongside text report.
    - JSON structure: `{ core, exec, stack_frames: [...], findings: [{message, severity}, ...] }`.
- **Frontend**:
    - on `done` event, fetch `/api/report/<job_id>`.
    - Render `findings` as visual cards (Green/Red/Yellow based on keywords).

#### 3. Deadlock Visualization
- **Library**: Mermaid.js (ESM import).
- **Trigger**: IF finding contains "DEADLOCK DETECTED" AND cycle string "Threads: A -> B -> A".
- **Logic**:
    - Parse cycle string in JS.
    - Generate Mermaid graph definition (`graph LR; A-->B; B-->A;`).
    - Render into the finding card.

#### 4. Source Code Integration
- **Backend**:
    - New endpoint `/api/source?file=...&line=...`.
    - Security: Validate path is within source root or explicitly allowed user input.
- **Frontend**:
    - Make stack trace frames clickable.
    - Open modal with source snippet.
    - Add "Source Root Path" input for custom source locations.

## Tizen Support Implementation

### Goal Description
Enable analysis of Tizen Crash Report packages (`.tar.gz`), which contain both an ELF core dump and text logs.

### Analysis Strategy: Hybrid Approach
The analyzer will support two modes determined by input file type:

1.  **ELF Core Mode (`.dump`)**:
    - Current behavior.
    - Uses GDB exclusively.

2.  **Tizen Bundle Mode (`.tar.gz`)**:
    - **Step 1: Extraction**: Unpack archive to a temp directory.
    - **Step 2: Component Detection**: Look for `core`, `coredump_info`, `logs/`.
    - **Step 3: GDB Analysis (Best Effort)**:
        - If `core` exists and is a valid ELF, attempt GDB analysis.
        - **Critical**: Must handle invalid/dummy cores gracefully (log warning, skip GDB).
    - **Step 4: Log Analysis**:
        - Parse `coredump_info` for metadata (PID, Signal, Executable).
        - Parse `logs/syslog` and `logs/dlog_main` for keywords ("Crash", "Exception").
        - Parse `logs/syslog` and `logs/dlog_main` for keywords ("Crash", "Exception").
        - **[NEW] Log-Guided Hints**:
            - If "Out of memory" found -> Hint: `CHECK_HEAP`
            - If "Deadlock detected" found -> Hint: `CHECK_LOCKS`
    - **Step 5: GDB Analysis (Guided)**:
        - Provide `hints` to the GDB analyzer context.
        - Plugins can prioritize analysis based on hints.
    - **Step 6: Merging**: Combine GDB findings (if any) with Log findings into a unified report.

### Refactoring `analyze_core.py`
- Abstract the `AnalysisContext` initialization.
- Add `hints` dictionary to `AnalysisContext`.
- Introduce `AnalyzerStrategy` interface.
- `GDBAnalyzerStrategy`: Wraps current logic.
- `TizenBundleStrategy`: Implements the hybrid extraction + log parsing + guided GDB logic.
