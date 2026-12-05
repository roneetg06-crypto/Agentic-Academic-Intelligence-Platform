# File-by-File Guide — Agentic Academic Intelligence Platform

This guide explains every non-ignored file in the repository, what it does, how it connects to other files, and its key classes or functions.

---

## Root & Infrastructure

| File | Purpose |
| --- | --- |
| `README.md` | Main project documentation, setup guide, architecture overview, and usage instructions. |
| `.gitignore` | Excludes `.env`, `.venv`, `node_modules`, `__pycache__`, `dist`, and `.pytest_cache` from Git. |
| `docker-compose.yml` | Defines the `backend` Docker service building `./backend` with `backend/.env` on port `8000`. |

---

## `backend/api/` — FastAPI Application

### `backend/api/main.py`
Creates the FastAPI app (`RRR AI`), runs the startup Groq LLM health check in `lifespan`, configures CORS (`settings.cors_origins`), adds request-logging and security-headers middleware, registers all `/api/v1` routers, and disables `/docs` in production.

### `backend/api/core/`
| File | Purpose | Key Symbols |
| --- | --- | --- |
| `backend/api/core/__init__.py` | Package marker. | — |
| `backend/api/core/config.py` | Loads and validates environment variables with `pydantic-settings`; enforces production rules. | `Settings`, `get_settings()` |
| `backend/api/core/database.py` | Creates the SQLAlchemy engine, `SessionLocal`, `Base`, and `get_db()` dependency. | `engine`, `SessionLocal`, `Base`, `get_db()` |
| `backend/api/core/security.py` | Password hashing (`passlib` bcrypt) and JWT creation/decoding (`python-jose`, HS256). | `hash_password()`, `verify_password()`, `create_access_token()`, `create_refresh_token()`, `decode_token()` |
| `backend/api/core/deps.py` | FastAPI dependency that decodes the Bearer access token and loads the active `User`. | `get_current_user()` |
| `backend/api/core/rbac.py` | Role-based access control dependencies and ownership/subject assertions with audit logging. | `require_roles()`, `require_student`, `require_faculty`, `require_hod`, `assert_student_access()`, `assert_subject_access()` |

### `backend/api/models/`
| File | Purpose | Key Symbols |
| --- | --- | --- |
| `backend/api/models/__init__.py` | Exports all ORM models and enums for Alembic and services. | `__all__` |
| `backend/api/models/user.py` | `users` table (UUID PK, email, `password_hash`, `full_name`, `role`, `is_active`). | `User`, `UserRole` |
| `backend/api/models/student.py` | `students` table linked 1-to-1 with `users` (`roll_number`, `department`, `semester`, `section`). | `Student` |
| `backend/api/models/subject.py` | `subjects` table (`code`, `name`, `department`, `semester`, `faculty_id`). | `Subject` |
| `backend/api/models/attendance_record.py` | `attendance_records` table (`student_id`, `subject_id`, `date`, `status`). | `AttendanceRecord`, `AttendanceStatus` |
| `backend/api/models/internal_mark.py` | `internal_marks` table (`student_id`, `subject_id`, `assessment_name`, `marks_obtained`, `max_marks`). | `InternalMark` |
| `backend/api/models/intervention.py` | `interventions` table (`risk_reason`, `plan_json` JSONB, `status`, `reviewed_by`, `reviewed_at`). | `Intervention`, `InterventionStatus` |
| `backend/api/models/policy_chunk.py` | `policy_chunks` table storing PDF text chunks and 384-dim `pgvector` embeddings with HNSW index. | `PolicyChunk` |
| `backend/api/models/audit_log.py` | `audit_logs` table storing security and AI usage events (`action`, `resource`, `details`, `ip_address`). | `AuditLog` |

### `backend/api/schemas/`
| File | Purpose | Key Symbols |
| --- | --- | --- |
| `backend/api/schemas/__init__.py` | Package marker. | — |
| `backend/api/schemas/auth.py` | Request/response models for registration, login, token refresh, and user profile. | `RegisterRequest`, `LoginRequest`, `TokenResponse`, `RefreshRequest`, `UserOut` |
| `backend/api/schemas/academic.py` | Response models for student profiles, attendance, marks, flags, subjects, and HOD overview. | `StudentOut`, `AttendanceSummaryOut`, `MarksSummaryOut`, `SupportFlagOut`, `SubjectOut`, `HodOverviewOut` |
| `backend/api/schemas/interventions.py` | Response and update/reject request models for interventions. | `InterventionOut`, `InterventionUpdateRequest`, `InterventionRejectRequest` |
| `backend/api/schemas/chat.py` | Request/response models for `/api/v1/chat`. | `ChatRequest`, `ChatResponse` |

### `backend/api/routers/`
| File | Purpose | Key Endpoints |
| --- | --- | --- |
| `backend/api/routers/__init__.py` | Package marker. | — |
| `backend/api/routers/health.py` | Health check reporting API, database (`SELECT 1`), and startup LLM status. | `GET /api/v1/health` |
| `backend/api/routers/auth.py` | Registration (`STUDENT`/`FACULTY`), login, token refresh, and `/me`. | `/api/v1/auth/*` |
| `backend/api/routers/academic.py` | Student, subject, at-risk, approved interventions, and HOD overview endpoints. | `/api/v1/students/*`, `/api/v1/subjects/*`, `/api/v1/dashboard/hod-overview` |
| `backend/api/routers/policies.py` | Policy PDF upload (HOD), document list, and Policy RAG `/ask` endpoint. | `/api/v1/policies/*` |
| `backend/api/routers/interventions.py` | Draft generation, scanning, listing, editing, approving, and rejecting interventions. | `/api/v1/interventions/*` |
| `backend/api/routers/chat.py` | Unified AI chat endpoint with rate limiting (20/min), 45s timeout, and audit logging. | `POST /api/v1/chat` |
| `backend/api/routers/audit.py` | HOD-only paginated audit log viewer with filters. | `GET /api/v1/audit-logs` |

### `backend/api/services/`
| File | Purpose | Key Functions |
| --- | --- | --- |
| `backend/api/services/__init__.py` | Package marker. | — |
| `backend/api/services/audit.py` | Non-throwing audit logger that auto-redacts sensitive keys and extracts client IP. | `log_action()`, `get_client_ip()` |
| `backend/api/services/rules_engine.py` | Deterministic SQL `GROUP BY` engine for attendance, marks, and support flags (no LLM). | `get_attendance_summary()`, `get_marks_summary()`, `evaluate_support_flags()`, `get_at_risk_students()`, `get_class_below_threshold()` |
| `backend/api/services/embeddings.py` | Lazy singleton for `all-MiniLM-L6-v2` (384-dim normalized embeddings). | `embed_texts()`, `embed_query()` |
| `backend/api/services/ingestion.py` | Extracts PDF pages, chunks text (800 chars, 150 overlap), embeds in batches of 32, and bulk-inserts. | `extract_pages()`, `chunk_page()`, `ingest_pdf()` |

---

## `backend/agents/` — Multi-Agent AI Layer

| File | Purpose | Key Symbols |
| --- | --- | --- |
| `backend/agents/__init__.py` | Package marker. | — |
| `backend/agents/state.py` | `TypedDict` state passed through the LangGraph supervisor. | `RouterState` |
| `backend/agents/schemas.py` | Pydantic schema for structured intervention plans. | `InterventionPlan` |
| `backend/agents/llm_client.py` | Reusable Groq SDK client with base URL normalization, `tenacity` retries, and JSON repair. | `GroqClient`, `LLMError`, `LLMValidationError` |
| `backend/agents/mcp_client.py` | In-process FastMCP client used when `USE_MCP=true`. | `McpToolClient` |
| `backend/agents/policy_agent.py` | Agent 2: Policy & Syllabus RAG Agent with citation verification and Unicode `%` normalization. | `PolicyAgent`, `PolicyAnswer`, `Citation` |
| `backend/agents/academic_agent.py` | Agent 3: Live Academic Query Agent that routes to read-only tools and formats JSON results. | `AcademicAgent`, `AcademicAnswer`, `QueryPlan` |
| `backend/agents/early_warning_agent.py` | Agent 1: Early-Warning & Intervention Agent that drafts `PENDING_APPROVAL` plans. | `EarlyWarningAgent` |
| `backend/agents/router.py` | LangGraph `StateGraph` supervisor with LLM classification, keyword fallback, and deterministic role gate. | `build_graph()`, `run_router()`, `RouterDecision` |
| `backend/agents/prompts/__init__.py` | Package marker. | — |
| `backend/agents/prompts/policy_prompt.py` | System prompt enforcing context-only answers and `[Document, p.X]` citations. | `POLICY_SYSTEM_PROMPT` |
| `backend/agents/prompts/router_prompt.py` | System prompt for intent classification with prompt-injection resistance. | `ROUTER_SYSTEM_PROMPT` |
| `backend/agents/tools/__init__.py` | Package marker. | — |
| `backend/agents/tools/policy_tools.py` | Read-only `pgvector` cosine search and context/citation formatters. | `retrieve_policy_documents()`, `format_context()`, `format_citations()` |
| `backend/agents/tools/academic_tools.py` | Read-only RBAC-enforced wrappers around `rules_engine`. | `get_student_attendance()`, `get_student_marks()`, `get_class_below_threshold()`, `resolve_student()`, `ToolPermissionError` |
| `backend/agents/tools/intervention_tools.py` | Intervention flag evaluation, duplicate-guarded draft creation, and at-risk scanning. | `evaluate_support_flags()`, `create_draft_intervention()`, `find_students_needing_intervention()` |

---

## `backend/mcp_server/` — FastMCP Server

| File | Purpose | Key Symbols |
| --- | --- | --- |
| `backend/mcp_server/__init__.py` | Package marker. | — |
| `backend/mcp_server/server.py` | Standalone or in-process FastMCP server exposing 3 JWT-authenticated read-only tools. | `mcp`, `get_student_attendance()`, `get_student_marks()`, `retrieve_policy_documents()` |

---

## `backend/alembic/`, `backend/scripts/`, & Config

| File | Purpose |
| --- | --- |
| `backend/Dockerfile` | Multi-stage `python:3.11-slim` production image with CPU PyTorch and pre-downloaded `all-MiniLM-L6-v2`. |
| `backend/.dockerignore` | Excludes `.venv`, `tests/`, `.env`, and caches from the Docker build context. |
| `backend/.env.example` | Template of all backend environment variables with comments. |
| `backend/pytest.ini` | Registers `live`/`slow` markers and enforces 80% coverage on `api/` and `agents/`. |
| `backend/requirements.txt` | Pinned Python dependencies for the backend. |
| `backend/alembic.ini` | Alembic configuration file. |
| `backend/alembic/README` | Standard Alembic directory readme. |
| `backend/alembic/env.py` | Configures Alembic to read `DATABASE_URL` from `get_settings()` and `Base.metadata`. |
| `backend/alembic/script.py.mako` | Template used by Alembic when generating new migrations. |
| `backend/alembic/versions/3b8d9a0b2da8_initial_schema.py` | Initial database migration creating all 8 tables and the HNSW vector index. |
| `backend/alembic/versions/eb80b5f72ba0_initial_schema.py` | Secondary/duplicate initial migration file in `versions/`. |
| `backend/scripts/enable_pgvector.sql` | SQL command to enable the `vector` extension in Supabase. |
| `backend/scripts/check_db.py` | Verifies Postgres connectivity (`SELECT 1`) and `pgvector` extension. |
| `backend/scripts/check_llm.py` | Verifies Groq API connectivity, model list, `chat()`, and `structured_chat()`. |
| `backend/scripts/generate_secrets.py` | Generates a cryptographically strong `JWT_SECRET`. |
| `backend/scripts/seed.py` | Idempotent bulk seeder (1 HOD, 5 faculty, 100 students, 6 subjects, 24,000 attendance, 1,800 marks). |
| `backend/scripts/make_sample_policy_pdf.py` | Generates the 4-page `docs/sample_policy.pdf` using `reportlab`. |
| `backend/scripts/ingest_pdf.py` | CLI to ingest a PDF into `policy_chunks`. |
| `backend/scripts/run_demo_questions.py` | Automated runner that tests `docs/demo_questions.json` against `POST /api/v1/chat`. |
| `backend/scripts/export_openapi.py` | Exports the FastAPI OpenAPI schema to `docs/openapi.json` without DB/LLM calls. |
| `backend/scripts/start.sh` | Production startup script running `alembic upgrade head` then `uvicorn`. |

---

## `backend/tests/` — Test Suite

| File | Purpose |
| --- | --- |
| `backend/tests/__init__.py` | Package marker. |
| `backend/tests/conftest.py` | Shared fixtures (`db`, `client`, `seeded_data`, token helpers, autouse `GroqClient` mock, `TEST_DATABASE_URL` guard). |
| `backend/tests/test_auth.py` | Tests registration rules, login errors, inactive users, token validation, and `/health`. |
| `backend/tests/test_rbac.py` | Parametrized `endpoint × role` (`ANON`, `STUDENT`, `FACULTY`, `HOD`) access matrix. |
| `backend/tests/test_audit.py` | Tests sensitive-key redaction, login audit logging, and HOD-only log access. |
| `backend/tests/test_config.py` | Tests production config validation and `/docs` disabled in production. |
| `backend/tests/test_rules_engine.py` | Tests attendance/marks math, 75% boundary, zero records, and `CRITICAL` severity. |
| `backend/tests/test_academic_api.py` | Tests cross-student `403`, cross-faculty subject `403`, and HOD overview access. |
| `backend/tests/test_academic_tools.py` | Tests `STUDENT` self-scoping, `ToolPermissionError`, and HOD access. |
| `backend/tests/test_intervention_tools.py` | Tests `PENDING_APPROVAL` enforcement, duplicate guard, and role denials. |
| `backend/tests/test_interventions_api.py` | Tests approval workflow, `409` state guards, and student visibility of `APPROVED` only. |
| `backend/tests/test_llm_client.py` | Tests `tenacity` retries, JSON repair, `LLMValidationError`, and live Groq call. |
| `backend/tests/test_policy_tools.py` | Tests context/citation formatting, page chunking, and live `pgvector` search. |
| `backend/tests/test_policy_agent.py` | Tests grounded citations, off-topic skip, fake citation removal, injection resistance, and live Q&A. |
| `backend/tests/test_router.py` | Tests LangGraph routing, keyword fallback, base URL normalization, and role gate. |
| `backend/tests/test_chat_api.py` | Tests `/api/v1/chat` auth, citations, denials, audit logging, and `429` rate limit. |
| `backend/tests/test_mcp_server.py` | Tests FastMCP tool listing, token validation, and student scoping. |
| `backend/tests/test_mcp_integration.py` | Tests `USE_MCP=true` vs `false` parity and execution trace. |

---

## `frontend/` — React + Vite + Tailwind

| File | Purpose |
| --- | --- |
| `frontend/README.md` | Placeholder frontend readme. |
| `frontend/.env.example` | Development API URL template (`VITE_API_URL=http://localhost:8000/api/v1`). |
| `frontend/.env.production.example` | Production API URL template for Vercel. |
| `frontend/index.html` | HTML entry point loading `/src/main.jsx`. |
| `frontend/package.json` | Frontend dependencies (`react`, `react-router-dom`, `axios`, `lucide-react`, `@fontsource/poppins`) and scripts. |
| `frontend/package-lock.json` | Locked npm dependency tree. |
| `frontend/vite.config.js` | Vite configuration with React plugin. |
| `frontend/tailwind.config.js` | Tailwind CSS theme mapped to CSS color tokens and Poppins font. |
| `frontend/postcss.config.js` | PostCSS configuration for Tailwind and Autoprefixer. |
| `frontend/vercel.json` | Vercel SPA rewrite configuration. |
| `frontend/src/main.jsx` | React root mount rendering `App`. |
| `frontend/src/index.css` | Imports self-hosted Poppins weights, `tokens.css`, and Tailwind layers. |
| `frontend/src/styles/tokens.css` | CSS variables (`--bg`, `--surface`, `--navy-900`, `--primary`, `--accent`, etc.) and `page-fade` animation. |
| `frontend/src/lib/api.js` | Axios instance with Bearer token injection, `401` `/auth/refresh` retry, and error normalization. |
| `frontend/src/context/AuthContext.jsx` | React context managing `user`, `role`, `login()`, `logout()`, and `loading`. |
| `frontend/src/App.jsx` | Client-side router mapping `/login`, `/student`, `/faculty`, `/hod`, and `/chat`. |
| `frontend/src/pages/Login.jsx` | Split-screen institutional login page with role selector and SVG campus illustration. |
| `frontend/src/pages/StudentDashboard.jsx` | Student view of attendance, internal marks, and approved support plans. |
| `frontend/src/pages/FacultyDashboard.jsx` | Faculty view of class records, at-risk students, and pending intervention approvals. |
| `frontend/src/pages/HodDashboard.jsx` | HOD view of department overview, policy PDF upload, audit logs, and interventions. |
| `frontend/src/pages/Chat.jsx` | Full-page wrapper for `ChatPanel`. |
| `frontend/src/pages/Placeholders.jsx` | Fallback `NotFound` page. |
| `frontend/src/pages/DesignSystem.jsx` | Temporary design-system showcase component (route removed from `App.jsx`). |
| `frontend/src/components/auth/ProtectedRoute.jsx` | Route guard redirecting unauthenticated or unauthorized users. |
| `frontend/src/components/brand/Logo.jsx` | Inline SVG university-crest monogram and `RRR AI` wordmark. |
| `frontend/src/components/layout/Header.jsx` | Sticky top navigation bar with role-aware links and user dropdown. |
| `frontend/src/components/layout/Footer.jsx` | Institutional footer with tagline and links. |
| `frontend/src/components/layout/AppShell.jsx` | Page shell combining `Header`, main content container, `ChatLauncher`, and `Footer`. |
| `frontend/src/components/chat/ChatPanel.jsx` | Reusable chat UI with citations, role-aware suggestions, and markdown-lite rendering. |
| `frontend/src/components/chat/ChatLauncher.jsx` | Floating bottom-right button opening `ChatPanel` in a slide-over drawer. |
| `frontend/src/components/interventions/InterventionReviewModal.jsx` | Modal for editing, approving, or rejecting pending intervention plans. |
| `frontend/src/components/ui/index.js` | Barrel export for all UI primitives. |
| `frontend/src/components/ui/Badge.jsx` | Pill status badge (`default`, `success`, `warning`, `danger`, `accent`). |
| `frontend/src/components/ui/Button.jsx` | Button component with variants, sizes, and loading spinner. |
| `frontend/src/components/ui/Card.jsx` | `Card` and `StatCard` containers. |
| `frontend/src/components/ui/EmptyState.jsx` | Empty-state placeholder with icon, title, and description. |
| `frontend/src/components/ui/Input.jsx` | `Input`, `Select`, and `Textarea` form controls. |
| `frontend/src/components/ui/Modal.jsx` | Accessible modal dialog. |
| `frontend/src/components/ui/ProgressBar.jsx` | Thin rounded progress bar. |
| `frontend/src/components/ui/Skeleton.jsx` | Pulse loading placeholder. |
| `frontend/src/components/ui/Table.jsx` | Responsive data table with sticky header. |
| `frontend/src/components/ui/Tabs.jsx` | Tab navigation bar with orange active underline. |
| `frontend/src/components/ui/Toast.jsx` | Floating status notification banner. |

---

## `docs/` — Documentation & Artifacts

| File | Purpose |
| --- | --- |
| `docs/ARCHITECTURE.md` | Visual architecture diagrams for system, sequence, router, RAG, lifecycle, ER, and deployment. |
| `docs/FILE_GUIDE.md` | This file-by-file reference guide. |
| `docs/API.md` | Complete REST API reference generated from `docs/openapi.json`. |
| `docs/openapi.json` | Exported OpenAPI 3.1 specification of all 25 backend paths. |
| `docs/deployment_env.md` | Production environment variable table and secret-rotation checklist. |
| `docs/demo_questions.md` | Verified question bank for Student, Faculty, HOD, Hinglish, and refusals. |
| `docs/demo_questions.json` | Machine-readable test cases for `run_demo_questions.py`. |
| `docs/sample_policy.pdf` | 4-page sample academic policy handbook used for RAG ingestion. |
| `docs/diagrams/*.mmd` | Mermaid source files for all 7 architecture diagrams. |
