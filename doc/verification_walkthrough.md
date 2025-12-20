# Core Dump Analysis Tool Walkthrough

This document details the features, changes, and verification of the Python-based Core Dump Analysis Tool.

## 1. Features Implemented

### Modular Architecture
- **Controller**: `GDBController` controls GDB processing via MI2 interface.
- **Context**: `AnalysisContext` holds state (stack, threads, findings).
- **Plugins**: Extensible system in `coredump_analyzer/plugins/`.
    - `BasicInfoPlugin`: Core/Exec paths.
    - `StackAnalysisPlugin`: Stack trace extraction.
    - `ScanMemoryPlugin`: Scans heap for specific patterns.
    - `BitFlipDetectorPlugin`: Checks registers for bit flips.
    - `HeapIntegrityPlugin`: Verifies heap consistency.
    - **[NEW] LocalVariablesPlugin**: Extracts local variables from stack frames.

### Reporting & Logging
- **Report Generation**: Saved to `reports/<core>_<timestamp>/analysis_report.txt`.
- **Log Archiving**: Full execution logs (including raw GDB MI output) saved to `analysis.log` in the same folder.
- **Detailed Content**: Reports include full stack traces with resolved symbols and local variables.

## 2. Verification Steps

### Mock Mode
Verified the logic without GDB using `--mock`.
- Confirmed plugins trigger correctly.
- Confirmed report structure and file creation.

### Real GDB Execution
Verified with a custom `crash_demo` C program.

#### Initial Issues & Fixes
1.  **Missing Symbols (`??`)**:
    - **Issue**: GDB could not resolve function names because the default PIE (Position Independent Executable) build confused GDB in the customized container environment (path mismatch warnings).
    - **Fix**: Recompiled `crash_demo` with `-no-pie` to use absolute addresses.
    - **Fix**: Updated `analyze_core.py` to use absolute paths for core and exec files.

2.  **Missing Local Variables**:
    - **Issue**: `LocalVariablesPlugin` failed to parse GDB output because GDB MI structure (`locals=[{...}]`) was not fully parsed by the lightweight controller, and the regex failed on the `type` field.
    - **Fix**: Enhanced `GDBController` to capture raw `locals=[...]` text.
    - **Fix**: Updated `LocalVariablesPlugin` regex to handle `name="..." ... value="..."` robustly.

### Final Verification Result
Running the tool on `crash_demo`:

```bash
python3 analyze_core.py --core ../coredump_demo/core --exec ../coredump_demo/crash_demo
```

**Output Excerpt:**
```
[STACK TRACE]
#0 0x0000000000401380 in crash_now at crash_demo.c:139
#1 0x000000000040158c in main at crash_demo.c:183

[ANALYSIS FINDINGS]
...
4. Local Variables: Frame 0: p = 0x0
5. Local Variables: Frame 1: nf = 0xc5d32a0, heap1 = ..., heap2 = ..., mm = ...
```

## 3. How to Use

1.  **Generate Core**:
    ```bash
    cd coredump_demo
    make clean && make  # Builds with -no-pie
    ./crash_demo        # Generates 'core'
    ```

2.  **Run Analysis**:
    ```bash
    cd ../coredump_analyzer
    python3 analyze_core.py --core ../coredump_demo/core --exec ../coredump_demo/crash_demo
    ```

3.  **Check Report**:
    - Open `reports/<date_time>/analysis_report.txt` for the summary.
    - Open `reports/<date_time>/analysis.log` for debug details.
