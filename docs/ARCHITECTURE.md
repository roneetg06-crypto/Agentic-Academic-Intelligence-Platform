# Architecture — Agentic Academic Intelligence Platform

This document collects the visual architecture diagrams for the **Agentic Academic Intelligence Platform: Multi-Agent Student Risk Detection, Policy RAG, and Secure Records Query System** (`RRR AI`). Source `.mmd` files live in `docs/diagrams/`.

## 1. System Architecture
```mermaid
flowchart LR
    UI["Web UI (Student / Faculty / HOD)"] --> FE["React Frontend (Vercel)"]
    FE -->|HTTPS + JWT| API["FastAPI Backend (Render)<br/>Auth, RBAC, Rate Limit, Audit"]
    API --> RE["Deterministic Rules Engine<br/>(Python + SQL)"]
    API --> LG["LangGraph Router"]
    LG --> A1["Early-Warning Agent"]
    LG --> A2["Policy RAG Agent"]
    LG --> A3["Academic Query Agent"]
    A1 --> TOOLS["Agent Tools<br/>(Direct or FastMCP)"]
    A2 --> TOOLS
    A3 --> TOOLS
    TOOLS --> DB[("Supabase PostgreSQL<br/>+ pgvector")]
    A1 -.->|Structured JSON| GROQ["Groq LLM API"]
    A2 -.->|Grounded Answer| GROQ
    A3 -.->|Intent + Formatting| GROQ
    LG -.->|Classify| GROQ
```

## 2. Chat Request Sequence
```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant API as FastAPI (/api/v1/chat)
    participant LG as LangGraph Router
    participant LLM as Groq LLM
    participant T as Read-Only Tool
    participant DB as Supabase Postgres

    U->>API: POST /chat {message} + Bearer JWT
    API->>API: Verify JWT, check rate limit (20/min)
    API->>LG: run_router(db, user, message, token)
    LG->>LLM: classify(question)
    LLM-->>LG: {agent, mode, roll_number}
    LG->>LG: Deterministic Role Gate (Python)
    LG->>T: Execute tool with authenticated user
    T->>DB: RBAC-checked SQL / pgvector query
    DB-->>T: Deterministic rows / chunks
    T-->>LG: Plain JSON result
    LG->>LLM: Format grounded answer (temp=0)
    LLM-->>LG: Final answer + citations
    LG-->>API: Final state + trace
    API->>DB: Write audit_logs (no full text)
    API-->>U: {answer, agent_used, citations, data, trace_id}
```

## 3. Router Decision Flow
```mermaid
flowchart TD
    Q["User Question"] --> C["classify_node<br/>(Groq structured_chat or keyword fallback)"]
    C --> G{"Deterministic Role Gate"}
    G -->|"early_warning AND role == STUDENT"| R["reject_node<br/>'You are not allowed to use this feature.'"]
    G -->|policy| P["policy_node<br/>(PolicyAgent)"]
    G -->|academic| A["academic_node<br/>(AcademicAgent)"]
    G -->|early_warning AND FACULTY/HOD| E["early_warning_node<br/>(EarlyWarningAgent)"]
    G -->|out_of_scope| O["out_of_scope_node"]
    P --> ENDNode(["END"])
    A --> ENDNode
    E --> ENDNode
    R --> ENDNode
    O --> ENDNode
```

## 4. Policy RAG Pipeline
```mermaid
flowchart LR
    subgraph Ingestion["Offline / HOD Upload"]
        PDF["Policy PDF"] --> EXT["extract_pages (pypdf)"]
        EXT --> CHK["chunk_page (800 chars, 150 overlap)"]
        CHK --> EMB1["all-MiniLM-L6-v2 (384-dim)"]
        EMB1 --> INS["Bulk insert into policy_chunks"]
    end

    subgraph Query["Query Time"]
        UQ["User Question"] --> EMB2["embed_query (384-dim)"]
        EMB2 --> SIM["pgvector HNSW cosine search"]
        SIM -->|"empty"| NF["'Not found in official policy.'"]
        SIM -->|"chunks found"| LLM["Groq LLM (temp=0) + citation check"]
        LLM --> ANS["Grounded Answer + [Document, p.X]"]
    end
```

## 5. Intervention Lifecycle
```mermaid
stateDiagram-v2
    [*] --> PENDING_APPROVAL: EarlyWarningAgent / Faculty / HOD drafts plan
    PENDING_APPROVAL --> PENDING_APPROVAL: Faculty/HOD edits plan (PATCH)
    PENDING_APPROVAL --> APPROVED: Faculty/HOD approves (POST /approve)
    PENDING_APPROVAL --> REJECTED: Faculty/HOD rejects with reason (POST /reject)
    APPROVED --> [*]: Visible to Student (/students/me/interventions)
    REJECTED --> [*]: Hidden from Student
```

## 6. Database ER Diagram
```mermaid
erDiagram
    users ||--o| students : "has profile"
    users ||--o{ subjects : "teaches"
    users ||--o{ interventions : "creates/reviews"
    users ||--o{ audit_logs : "performs"
    students ||--o{ attendance_records : "has"
    students ||--o{ internal_marks : "has"
    students ||--o{ interventions : "receives"
    subjects ||--o{ attendance_records : "tracks"
    subjects ||--o{ internal_marks : "evaluates"
    subjects ||--o{ interventions : "relates to"
```

## 7. Deployment Architecture
```mermaid
flowchart LR
    GH["GitHub Repository"] -->|Build Dockerfile| R["Render Web Service<br/>FastAPI + LangGraph + FastMCP"]
    GH -->|Vite Build| V["Vercel Static Hosting<br/>React Frontend"]
    V -->|VITE_API_URL| R
    R -->|DATABASE_URL| SB[("Supabase PostgreSQL<br/>+ pgvector")]
    R -->|GROQ_API_KEY| GQ["Groq Cloud API"]
```
