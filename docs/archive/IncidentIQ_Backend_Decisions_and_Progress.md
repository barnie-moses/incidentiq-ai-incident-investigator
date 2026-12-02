# IncidentIQ — Backend Decisions, Implementation, and Progress

**Project:** IncidentIQ — AI-Powered Production Incident Investigation  
**Repository:** https://github.com/barnie-moses/incidentiq-ai-incident-investigator  
**Document date:** November 12, 2026  
**Stage:** Backend implemented and locally tested; preparing to build the frontend  
**Scope:** Decisions and work completed so far, known limitations, and frontend handoff

> **Status note:** This document records the design and results discussed during development. A passing test is evidence for that test case, not proof of production readiness or incident-analysis accuracy. Some earlier planning documents describe proposed features; where appropriate, this document distinguishes implemented behavior from remaining work.

## 1. Project objective

IncidentIQ is an evidence-first AI assistant for investigating software and infrastructure incidents using logs. A user selects a dataset and asks a natural-language question, such as *“What caused a connection timeout?”* The backend retrieves relevant log records, examines surrounding context, uses an LLM to reason about possible causes, verifies whether the explanation is supported, and persists the investigation for later retrieval or safe reuse.

**Key principles:**

- **Evidence before explanation:** Do not claim a root cause that the available logs cannot support.
- **Preserve original evidence:** Keep raw log lines and source information even if parsing fails.
- **Separate responsibilities:** Parsing, persistence, retrieval, investigation, caching, and HTTP endpoints belong in different modules.
- **Reuse safely:** A cached answer must still match the question and underlying evidence.
- **Build backend first:** Establish a functioning investigation service before building React screens.
- **Read-only investigation:** The system analyzes logs; it does not automatically change production systems.

## 2. High-level architecture

```text
Loghub raw log datasets
        |
        v
Dataset-aware parsers + raw-only fallback
        |
        v
Normalized LogEvent records
        |
        v
PostgreSQL (structured logs) + pgvector (embeddings)
        |
        v
FastAPI: user question + dataset
        |
        v
Evidence fingerprint + exact/semantic cache checks
        |                         |
        |                  Eligible, current cache hit
        |                         |
        |                         v
        |                    Reused report
        v
Cache miss
        |
        v
LangGraph investigation workflow
        |
        v
Dense search + BM25 -> RRF -> reranking/relevance checks
        |
        v
Relevant events + surrounding context
        |
        v
Gemini analysis, hypotheses, and report generation
        |
        v
Deterministic evidence checks + LLM grounding verification
        |
        v
Grounded report, bounded revision, or unverified result
        |
        v
Fingerprint recheck + PostgreSQL persistence
        |
        v
Consistent FastAPI response to frontend
```

This is a conceptual flow; individual internal stages can be organized differently in code.

## 3. Main technology decisions

| Area | Selected approach | Reason |
| --- | --- | --- |
| Language | Python | Backend, data processing, and AI ecosystem |
| API framework | FastAPI | Typed request validation, API routes, and automatic OpenAPI docs |
| Data source | [Loghub](https://github.com/logpai/loghub) | Multiple reproducible log formats |
| Parsing | Custom, dataset-aware raw-log parsers | Control over normalization and fallback behavior |
| Structured storage | PostgreSQL | Durable log and investigation records |
| Vector storage | pgvector in PostgreSQL | Keep vector search close to relational evidence |
| Embeddings | `BAAI/bge-small-en-v1.5` (384 dimensions) | Compact semantic representation |
| Retrieval | Dense retrieval + BM25 | Match both meaning and exact technical terms |
| Fusion | Reciprocal Rank Fusion (RRF) | Combine rankings without adding incompatible raw scores |
| Orchestration | LangGraph | Explicit multi-stage investigation and verification |
| Generative model | Gemini via Google API | Reasoning, grounded explanations, semantic-cache equivalence |
| Persistence and reuse | Saved investigations + exact/semantic caching | Avoid redundant work while preserving evidence checks |
| Local infrastructure | Docker Compose, `pgvector/pgvector:pg16` | Reproducible local database |
| Frontend (next phase) | React + TypeScript + Vite + Tailwind CSS | Browser interface to existing FastAPI API |

The configured LLM model is controlled by `LLM_MODEL` (default in the shared configuration: `gemini-3.5-flash-lite`). The default is a configuration choice, not a guarantee that a particular provider model is always available.

## 4. Data ingestion and parsing

### 4.1 Source and download strategy

- Use the Loghub repository as the sample-data source.
- Download datasets into `data/raw/` using project scripts rather than committing large source data to the application repository.
- Earlier setup used a partial Git clone to reduce unnecessary downloads.
- Keep the data source and its license/citation requirements documented.

### 4.2 Why custom parsers?

Instead of relying exclusively on Loghub's already structured CSV files, we chose to parse raw logs ourselves. Structured CSVs are useful as validation references, but custom parsers demonstrate handling of different log formats and preserve control over the schema.

The 16 sample datasets examined were **Android, Apache, BGL, Hadoop, HDFS, HealthApp, HPC, Linux, Mac, OpenSSH, OpenStack, Proxifier, Spark, Thunderbird, Windows, and Zookeeper**.

Earlier validation results:

- **BGL:** 2,000 of 2,000 lines passed the local parser validation check.
- **Across 16 sample datasets:** 32,000 lines examined; 31,981 reported as parsed in an earlier local run.

These numbers describe specific development checks, not general parser accuracy on arbitrary production logs.

### 4.3 Shared normalized record

The `LogEvent` model includes fields such as:

```python
LogEvent(
    timestamp, original_timestamp, node, component, level,
    pid, tid, message, label, source_file, line_number,
    raw_log, dataset, parse_status, extra_fields
)
```

**Decision:** If a line cannot be fully parsed, preserve it as a raw-only record rather than silently dropping it. Keep the raw text and extra source fields so normalized values can be audited later.

### 4.4 Storage decision

Persist normalized log records in PostgreSQL instead of treating generated CSVs as the primary database. Keep Python database code and schema definitions in the backend, while runtime database contents live in a Docker volume. Raw datasets and generated artifacts remain outside Git.

## 5. PostgreSQL and vector search

- PostgreSQL stores log evidence and saved investigation records.
- pgvector stores embeddings for semantic retrieval.
- The local Docker Compose service uses `pgvector/pgvector:pg16`, database `incidentiq`, and a named `postgres_data` volume.
- Database connection configuration is read from `DATABASE_URL`.
- The previously discussed SQLAlchemy engine settings include `pool_size=5`, `max_overflow=10`, `pool_timeout=30`, `pool_pre_ping=True`, and `pool_recycle=1800`.
- A separate test database (`incidentiq_test`) was used for database integration tests. Do not run destructive tests against the development database.

**Tradeoff:** PostgreSQL and pgvector are more operationally involved than CSV files, but allow structured filtering, persistence, and semantic search within the same data platform.

## 6. Embeddings and hybrid retrieval

### 6.1 Embedding design

Embeddings represent log evidence and user questions as vectors. A question must be embedded before vector similarity search. The chosen model in the architecture is `BAAI/bge-small-en-v1.5` with 384-dimensional vectors.

### 6.2 Dense + BM25

- **Dense retrieval** finds semantically similar log messages even when wording differs.
- **BM25** helps find exact error codes, component names, identifiers, and technical phrases.
- **RRF** combines the two ranked lists without requiring their scores to share a scale.
- Reranking and relevance checks help select the strongest evidence; surrounding log context helps explain sequences rather than isolated matches.

**Decision:** Do not rely on semantic similarity alone for incident analysis. Exact technical tokens are often crucial.

**Limitation:** The retrieval pipeline has targeted functional tests, but systematic relevance benchmarks across datasets remain future work.

## 7. LangGraph investigation workflow

LangGraph coordinates the multi-stage investigation. The architectural stages include question handling/planning, evidence retrieval, contextual or timeline analysis, hypothesis/report generation, and grounding verification. Gemini supplies language reasoning, while deterministic logic handles operations better expressed as code.

**Grounding policy:** Reports must be checked against retrieved evidence. If a conclusion cannot be verified, the system should avoid presenting it as established fact. A bounded revision path may attempt to correct unsupported content, but the system must still be able to return an unverified or unknown result.

Relevant output fields include:

- `final_report`
- `grounding_verdict`, `is_grounded`, `verification_reason`
- `revision_count`
- `relevant_log_count`, `context_log_count`
- `unsupported_claims`, `missing_evidence`

**Limitation:** Passing an integration test does not establish the factual correctness of every LLM-generated root-cause claim.

## 8. Investigation persistence and caching

### 8.1 Saved investigations

Investigation results are stored in PostgreSQL and can be fetched later by ID. This supports history, inspection, and avoiding unnecessary reruns.

### 8.2 Exact caching

Check for a previously saved eligible investigation with an exact matching question and dataset before running the full workflow.

### 8.3 Semantic caching

For rephrased questions, compare question embeddings and then use a Gemini equivalence check. Vector similarity alone is not enough to establish that two incident questions ask the same thing.

### 8.4 Cache safety

- Only eligible grounded investigations should be reused.
- Use a cache-version marker to invalidate results when important investigation logic changes. The latest discussed service code uses `CACHE_VERSION = "v8"`; earlier design documents referred to older versions.
- Use dataset evidence fingerprints (SHA-256) so changed evidence does not silently reuse stale reports.
- Recheck evidence fingerprints before returning cache hits and after investigation work.
- Use PostgreSQL advisory locks to coordinate competing investigation requests and handle lock timeouts with a retryable API error.

**Important distinction:** Investigation advisory locking does **not** by itself prove safe coordination with all log-ingestion writes. Dataset-level reader/writer coordination remains an open architecture concern.

## 9. FastAPI endpoints and response contract

### 9.1 Routes

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Basic application health response |
| GET | `/api/v1/datasets` | List datasets available in PostgreSQL |
| POST | `/api/v1/investigations` | Start an investigation for a question and dataset |
| GET | `/api/v1/investigations/{investigation_id}` | Retrieve a saved investigation |

Example POST request:

```json
{
  "question": "What caused a connection timeout?",
  "dataset": "Zookeeper"
}
```

The POST and GET investigation endpoints use a shared response builder to keep output fields consistent. `cache_hit` and `cache_type` are exposed for cache-aware clients. The GET-by-ID endpoint returns the saved investigation rather than representing that retrieval as an investigation cache hit.

### 9.2 Standardized errors

Errors now use a consistent structure:

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Investigation not found",
    "details": null
  }
}
```

The API handles request validation errors (422), missing investigations (404), temporary database/pool issues (503), investigation-lock timeouts (503 with `Retry-After`), and unexpected internal errors (500). Unexpected errors are logged server-side while the HTTP response avoids exposing the internal exception text.

### 9.3 CORS

`CORSMiddleware` was added to `backend/app/main.py` using `settings.CORS_ORIGINS`. The intended local development origins are `http://localhost:5173` and `http://127.0.0.1:5173`. The configured methods are GET and POST, and credentials are not enabled in the proposed local setup. The middleware's presence was confirmed by a `grep` result; a browser-based cross-origin request has not yet been demonstrated.

## 10. Configuration and local infrastructure

### 10.1 Centralized settings

`backend/app/core/config.py` loads environment variables and defines:

| Setting | Role |
| --- | --- |
| `DATABASE_URL` | PostgreSQL connection URL; required |
| `GOOGLE_API_KEY` | Google/Gemini API credential; required |
| `LLM_MODEL` | Configurable model name |
| `LLM_MAX_RETRIES` | LLM retry count (default 2) |
| `CORS_ORIGINS` | Allowed browser origins; added for frontend integration |

The project uses `.env` for local configuration. Never publish the actual `.env` or `.env.test` contents.

### 10.2 Docker Compose

The shared `docker-compose.yml` runs a local PostgreSQL/pgvector service on port 5432 with a persistent `postgres_data` volume. The password shown in that file (`incidentiq_dev`) is **development-only** and must not be used as a public production credential. The current Compose file exposes PostgreSQL on the host and is intended for local use, not production deployment as-is.

### 10.3 Git ignore decisions

`.gitignore` excludes Python virtual environments/caches, `.env` files (except `.env.example`), raw/processed data, logs, local databases, PostgreSQL/Chroma volumes, temporary files, and local outputs. Gitignore does not remove secrets that were already committed; repository history still needs checking before publication.

### 10.4 Dependency and migration status

`requirements.txt` and `docker-compose.yml` exist. An Alembic configuration was not found in the filenames shown during the last review. That does not prove the project has no schema-management approach; formal migrations should be reviewed before deployment.

## 11. Tests and milestones completed

### 11.1 Earlier backend work

- Built ingestion and normalization for 16 Loghub sample formats.
- Established PostgreSQL and pgvector infrastructure.
- Implemented embedding and hybrid retrieval design with dense search, BM25, and RRF.
- Built a LangGraph-based investigation flow with evidence grounding.
- Added persistence, exact and semantic cache paths, evidence fingerprints, and investigation-level advisory locking.
- Verified targeted end-to-end and integration behavior during development.

### 11.2 API hardening and testing

| Milestone | Result |
| --- | --- |
| 55G.31 API errors/logging | Completed |
| 55G.32 Request and dataset validation | Completed |
| 55G.33 Centralized configuration | Completed |
| 55G.34 PostgreSQL/API integration checks | Targeted tests passed |
| 55G.35 Shared API response and standardized errors | Completed |
| 55G.36 Local backend readiness review | Reviewed; frontend integration can begin, production work remains |

The latest run of `python -m scripts.test_investigation_api` ended with:

```text
All 13 FastAPI tests passed!
```

The test suite covers health, POST investigation, invalid request validation, dataset listing, GET existing and missing investigations, lock timeout, pool timeout, unknown grounding, unexpected server error, invalid dataset, dataset-validation pool timeout, and dataset-validation operational error.

The printed stack traces during the unexpected-error and operational-error tests are **intentional simulated failures**. Those tests passed because the application returned the expected safe responses. They are not evidence of a real database outage during the test run.

Additional database integration tests previously passed for saved-investigation retrieval and missing-investigation 404 behavior. Earlier POST integration work also exercised mocked LangGraph with real test PostgreSQL, fingerprinting, and advisory locks. Not every possible concurrency or caching race was exhaustively tested.

## 12. Current limitations and remaining work

### Before public/production deployment

1. Replace development database credentials and avoid publicly exposing PostgreSQL.
2. Review authentication, authorization, abuse prevention/rate limits, and request-cost controls if the API will be public.
3. Verify all environment variables, secrets, and deployment settings in the target hosting environment.
4. Review database schema migrations, backups, and recovery.
5. Review ingestion write paths and dataset-level concurrency with fingerprint/cache checks.
6. Benchmark retrieval relevance, grounding accuracy, and semantic-cache equivalence thresholds.
7. Add monitoring, observability, retention rules, and appropriate operational limits.
8. Verify production CORS origins, HTTPS, and browser behavior.

### Not blockers for beginning a local frontend

- Production deployment setup.
- Full retrieval/grounding benchmark suite.
- Broader concurrency hardening.
- Formal migrations if the current local database already works for development.

These items should remain documented rather than silently treated as complete.

## 13. Frontend handoff

**Planned frontend:** React + TypeScript + Vite + Tailwind CSS in `frontend/`.

**Backend URLs during local development:**

- FastAPI commonly at `http://localhost:8000`
- Vite commonly at `http://localhost:5173`

**Suggested initial user flow:**

1. Load `/api/v1/datasets` and populate a dataset selector.
2. Let the user type an incident question.
3. POST the question and selected dataset to `/api/v1/investigations`.
4. Display the report, grounding status, verification reason, evidence counts, unsupported claims, and missing evidence.
5. Show investigation ID and cache metadata when present.
6. Retrieve a saved investigation through GET `/api/v1/investigations/{id}`.
7. Handle the standardized `error.code`, `error.message`, and `error.details` structure, including retry guidance for 503 errors.

**Design caution:** A report marked ungrounded or unsupported should never be styled as a verified root cause.

## 14. Project files and responsibilities

Paths below reflect files/modules discussed or shown during implementation, not an exhaustive verified directory tree.

```text
incidentiq-ai-incident-investigator/
├── backend/
│   └── app/
│       ├── main.py                       # FastAPI app, routers, error handlers, CORS
│       ├── api/v1/
│       │   ├── investigations.py         # POST and GET investigation endpoints
│       │   └── datasets.py               # Dataset listing endpoint
│       ├── core/
│       │   ├── config.py                 # Environment-based settings
│       │   └── exception_handlers.py     # Standardized HTTP errors
│       ├── db/
│       │   └── database.py               # Database engine/session configuration
│       ├── ingestion/                    # Parsers and normalization
│       └── services/                     # Investigation, dataset, locking services
├── scripts/
│   ├── download_loghub_datasets.py       # Dataset download utility
│   └── test_investigation_api.py         # 13 mocked FastAPI tests
├── tests/integration/
│   └── test_investigation_api_db.py      # Isolated PostgreSQL integration tests
├── data/raw/                             # Ignored local Loghub samples
├── docker-compose.yml                   # Local pgvector/PostgreSQL service
├── requirements.txt                     # Python dependencies
├── .gitignore
└── frontend/                           # Next phase; not yet established
```

## 15. Final backend-stage summary

IncidentIQ has progressed from raw log parsing to a working, locally tested API for AI-assisted incident investigation. Its most important decisions are **custom parsing with raw evidence retention**, **PostgreSQL + pgvector**, **dense/BM25 hybrid retrieval with RRF**, **LangGraph + Gemini reasoning**, **evidence-grounding checks**, and **fingerprint-aware exact/semantic caching**. API response consistency, validation, error handling, and CORS were addressed before starting the frontend.

**Current decision:** Proceed with local React frontend development while keeping the production-readiness and evaluation items above as tracked future work.

---

### References

- [IncidentIQ repository](https://github.com/barnie-moses/incidentiq-ai-incident-investigator)
- [Loghub datasets](https://github.com/logpai/loghub)
- Prior internal IncidentIQ architecture decisions and README drafts (November 2026)
- Local terminal output and FastAPI test results shared during backend development
