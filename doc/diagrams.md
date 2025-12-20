# Core Dump Analysis Tool Architecture

This document provides visual diagrams of the internal architecture and logic of the `coredump_analyzer`.

## 1. Process Flowchart

High-level overview of the `analyze_core.py` execution flow.

```mermaid
flowchart TD
    Start([Start]) --> Args[Parse Arguments]
    Args --> Init[Initialize GDBController & AnalysisContext]
    Init --> StartGDB[Start GDB Process (MI2 Mode)]
    StartGDB --> Load[Load Executable & Core Dump]
    
    subgraph Hydration [Phase 1: Hydration]
        Load --> GetThreads[Get Thread List]
        GetThreads --> GetStack[Get Stack Frames]
    end
    
    Hydration --> RegPlugins[Register Plugins]
    
    subgraph Analysis [Phase 2 & 3: Analysis Loop]
        RegPlugins --> Check[Check Plugin Triggers]
        Check -->|Triggered| RunPlugin[Run Plugin]
        RunPlugin --> StoreFinding[Store Finding in Context]
        StoreFinding --> Check
        Check -->|No triggers| GenReport[Generate Report]
    end
    
    GenReport --> SaveRep[Save Report to File]
    SaveRep --> SaveLog[Save Debug Log to File]
    SaveLog --> StopGDB[Stop GDB Process]
    StopGDB --> End([End])
```

## 2. Component Interaction Sequence

Detailed sequence of how components communicate during an analysis session.

```mermaid
sequenceDiagram
    participant Main as Main Script
    participant GDB as GDBController
    participant Context as AnalysisContext
    participant Registry as PluginRegistry
    participant Plugin as Plugin Instance

    Note over Main: Initialization
    Main->>GDB: start()
    Main->>GDB: send_command("-file-exec-and-symbols ...")
    Main->>GDB: send_command("-target-select core ...")
    
    Note over Main: Hydration Phase
    Main->>Context: hydrate()
    activate Context
    Context->>GDB: send_command("-thread-info")
    GDB-->>Context: threads_info
    Context->>GDB: send_command("-stack-list-frames")
    GDB-->>Context: stack_frames
    deactivate Context
    
    Note over Main: Plugin Registration
    Main->>Registry: register(BasicInfoPlugin)
    Main->>Registry: register(StackAnalysisPlugin)
    Main->>Registry: register(ScanMemoryPlugin)
    Main->>Registry: register(...)
    
    Note over Main: Analysis Loop
    loop Until no triggers
        Main->>Registry: get_triggered_plugins(context)
        activate Registry
        Registry->>Plugin: check_condition(context)
        Plugin-->>Registry: bool
        Registry-->>Main: [Triggered Plugins]
        deactivate Registry
        
        loop For each plugin
            Main->>Plugin: run(context)
            activate Plugin
            Plugin->>GDB: send_command(...)
            GDB-->>Plugin: response
            Plugin->>Context: add_finding("...")
            deactivate Plugin
        end
    end
    
    Note over Main: Reporting
    Main->>Context: findings
    Main->>Main: Format Report
    Main->>Main: Save to File
    Main->>GDB: stop()
```
