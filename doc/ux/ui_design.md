# Core Dump Analysis UI Design

## Architecture Overview

The `coredump_ui` is a Flask-based web application that serves as a frontend for the `coredump_analyzer`. It provides an interactive interface for uploading core dumps, initiating analysis, and visualizing results.

### Component Diagram

```mermaid
graph TD
    User[User Browser] <-->|HTTP/SSE| Flask[Flask Server (app.py)]
    Flask <-->|Subprocess| Analyzer[analyze_core.py]
    Analyzer <-->|GDB MI| GDB[GDB Instance]
    GDB -->|Read| Core[Core Dump File]
    Analyzer -->|Write| JSON[analysis_report.json]
    Flask -->|Read| JSON
```

## Interaction Flow (Analysis)

The analysis process is asynchronous to handle long-running GDB operations.

```mermaid
sequenceDiagram
    participant U as User
    participant S as Server (Flask)
    participant A as Analyzer (Subprocess)
    
    U->>S: POST /analyze (core, bin, source_path)
    S->>S: Generate Job ID
    S->>A: Spawn analyze_core.py
    S-->>U: Return {job_id}
    
    U->>S: GET /api/stream/{job_id} (SSE)
    loop Analysis
        A->>S: stdout/stderr (Log lines)
        S-->>U: SSE Event (Log line)
    end
    
    A->>A: Generate analysis_report.json
    A->>S: Exit (Done)
    S-->>U: SSE Event ("done")
    
    U->>S: GET /api/report/{job_id}
    S->>S: Read analysis_report.json
    S-->>U: Return JSON Data
    
    U->>U: Render Findings (Cards)
    U->>U: Render Deadlock Graph (Mermaid)
```

## Feature Details

### 1. Real-Time Log Streaming
- **Technology**: Server-Sent Events (SSE).
- **Endpoint**: `/api/stream/<job_id>`.
- **Purpose**: Provides immediate feedback during long analysis sessions.
- **Implementation**: `app.py` reads subprocess stdout using a generator and yields formatted SSE data.

### 2. Structured Findings & Visualization
- **Data Source**: `analysis_report.json`.
- **UI Components**:
    - **Finding Cards**: Color-coded based on severity (Red=Deadlock, Yellow=Heap, Green=Info).
    - **Deadlock Graph**: If a deadlock finding contains a cycle (e.g., "2 -> 3 -> 2"), the frontend parses this string and dynamically renders a Mermaid.js graph within the card.

### 3. Source Code Integration
- **Endpoint**: `/api/source?file={path}&line={line}&search_path={optional_root}`.
- **Flow**:
    1. User clicks a stack frame.
    2. Frontend calls API.
    3. API attempts to resolve path relative to project root or provided `search_path`.
    4. If found, returns snippet.
    5. If not found, UI prompts user for manual path input.
