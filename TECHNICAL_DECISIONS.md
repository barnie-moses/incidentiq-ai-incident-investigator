# IncidentIQ technical decisions

This document consolidates the root design notes and reconciles them with the implementation as of November 12, 2026. See [README.md](README.md) for setup. Rationale below describes the design tradeoffs; it is not evidence of comparative benchmarks. Original development observations remain in [docs/archive](docs/archive).

## Dataset acknowledgement

IncidentIQ uses log samples from **[Loghub, maintained by LogPAI](https://github.com/logpai/loghub)**. Credit for the source datasets belongs to the Loghub contributors and the original data providers; IncidentIQ supplies the ingestion and investigation application. See the upstream [citation instructions](https://github.com/logpai/loghub#-citation) and [dataset usage information](https://github.com/logpai/loghub#-license).

The project provenance is recorded in [download_loghub_datasets.py](scripts/download_loghub_datasets.py): `REPO_URL` points to `https://github.com/logpai/loghub.git`, `DATASET_FOLDERS` selects 16 folders, and `OUTPUT_DIR` is `data/raw/loghub`. [bulk_ingest.py](backend/app/ingestion/bulk_ingest.py) reads their `<dataset>_2k.log` files. The local sample files were counted during this documentation review: 16 × 2,000 = 32,000 lines. This verifies sample size, not parsing accuracy or incident ground truth. The downloader does not pin a source commit.

## 1. Data processing

### Loghub samples and custom parsers

The downloader selects 16 Loghub folders. Bulk ingestion uses [all_loghub.py](backend/app/ingestion/parsers/all_loghub.py), then [normalizer.py](backend/app/ingestion/normalizer.py). The smaller parser registry and individual parser modules also exist, but they are not the bulk ingestion entry point.

Dataset-aware parsing handles heterogeneous formats while a shared event model lets retrieval work across them. Records retain normalized fields alongside `original_timestamp`, `raw_log`, source file, line number, parse status, and extra fields. Failed parsing retains raw evidence. The normalizer currently converts timestamps for Hadoop, OpenStack, Zookeeper, Windows, and BGL; other datasets can retain source text with a null normalized timestamp. For supported text formats it assigns UTC rather than inferring the original timezone.

Structured reference CSVs support parser audits rather than replacing raw ingestion. No current parser-accuracy measurement is claimed here; run [validate_all_loghub.py](scripts/validate_all_loghub.py) to inspect local parsing and reference-field comparisons. A successful regex match does not prove field correctness or root-cause ground truth.

### Idempotent batch ingestion

[bulk_ingest.py](backend/app/ingestion/bulk_ingest.py) writes batches of 500 under a dataset exclusive advisory lock. A unique constraint on `(dataset, source_file, line_number)` prevents duplicate inserts.

This makes repeated imports convenient, but changed contents at the same source location are skipped rather than updated. Each batch has its own transaction; a whole dataset import is not atomic. Raw files are kept outside tracked source, and PostgreSQL runtime data lives in the Compose volume.

## 2. Storage and embeddings

PostgreSQL combines relational evidence, report history, and pgvector similarity queries in one service. SQLAlchemy provides models and transaction boundaries; Psycopg is the PostgreSQL driver. This avoids operating a separate vector database but requires database tuning and schema management as the project grows.

```mermaid
erDiagram
    log_records ||--o{ log_embeddings : has
    investigations ||--o{ investigation_question_embeddings : has
    log_records {
        int id PK
        string dataset
        string source_file
        int line_number
        string raw_log
        string parse_status
    }
    log_embeddings {
        int id PK
        int log_id FK
        string model_name
        vector embedding
    }
    investigations {
        int id PK
        string question
        string dataset
        string final_report
        boolean is_grounded
        string evidence_fingerprint
        string cache_version
        boolean cache_eligible
    }
    investigation_question_embeddings {
        int id PK
        int investigation_id FK
        string model_name
        vector embedding
    }
```

This diagram shows selected fields and actual foreign keys from [models.py](backend/app/db/models.py). Reports do not have a separate relational citation table or a direct foreign key to log records.

`BAAI/bge-small-en-v1.5` produces 384-dimensional vectors through Sentence Transformers. Compact local embeddings support semantic log retrieval and question-cache candidates without a hosted embedding API. The tradeoffs are model download/inference cost, limited domain adaptation, and the need to regenerate incompatible vectors when model behavior changes.

[generate.py](backend/app/embeddings/generate.py) defaults to 2,000 new embeddings split across datasets. It computes vectors outside the writer lock, then rechecks existing embeddings under the lock before inserting. Random sampling and incomplete embedding coverage limit reproducibility and retrieval recall. Uniqueness is enforced per log and model.

Table initialization uses `Base.metadata.create_all`; there is no versioned migration framework in the current setup.

## 3. Retrieval

The retrieval pipeline spans [hybrid_search.py](backend/app/retrieval/hybrid_search.py), [graded_search.py](backend/app/retrieval/graded_search.py), and [incident_retrieval.py](backend/app/retrieval/incident_retrieval.py):

1. Dense pgvector search for semantic similarity.
2. BM25 for technical terms, identifiers, and error wording.
3. Reciprocal rank fusion to combine ranks without calibrating incompatible raw scores.
4. A custom heuristic reranker that rewards query matches, failure terms, and severe levels.
5. Gemini relevance grading into relevant, uncertain, and rejected evidence.
6. Nearby source-line context around relevant hits.

The reranker is rule-based, not a trained cross-encoder. BM25 is rebuilt in memory for each call and explicitly joins the embedding table, so it searches the same embedded subset as dense retrieval. It cannot currently rescue a relevant unembedded log as a primary hit. Context lookup can still retrieve neighboring records.

The [incident retrieval helper](backend/app/retrieval/incident_retrieval.py) defaults to five final candidates, 100 candidates per search branch, and a context window of five. Fusion combines both candidate rankings but adds stages and tuning; any recall improvement requires evaluation.  relevance grading adds model latency and can reject useful evidence. Neighboring lines provide context, not proof of causation.

## 4. Investigation and grounding

LangGraph represents the workflow explicitly instead of hiding retrieval, verification, and correction inside one prompt. Pydantic state carries evidence, generated text, verification outcomes, and revision count. Gemini generates investigations, grades relevance and grounding, and checks question equivalence.

```mermaid
flowchart TD
    Start[Retrieve evidence] --> Enough{Relevant logs exist?}
    Enough -->|No| Insufficient[Insufficient evidence result]
    Enough -->|Yes| Investigate[Generate investigation]
    Investigate --> Verify[Deterministic checks then LLM grounding]
    Verify --> Route{Grounding routing}
    Route -->|Accepted| Final[Final report]
    Route -->|Revision allowed| Revise[Revise using feedback]
    Revise --> Verify
    Route -->|Rejected or limit reached| Reject[Unverified result]
```

The diagram follows [graph.py](backend/app/agents/graph.py) and [routing.py](backend/app/agents/routing.py). The service saves returned graph outcomes, including insufficient-evidence and rejected reports; an exception before saving is not a persisted outcome.

Deterministic validators check cited log IDs, timestamps, components, timeline coverage, and event-message matching before LLM grounding. Exact facts are better checked against records than left entirely to model judgment. Model grading then assesses higher-level support and uncertainty. [Routing](backend/app/agents/routing.py) allows at most two revisions. The [revision node](backend/app/agents/nodes.py) hardcodes `gemini-3.5-flash-lite` and two model retries; it does not use the environment-configured [LLM factory](backend/app/core/llm.py).

The [investigation prompt](backend/app/prompts/investigation.py) requests confirmed observations, timeline events, possible explanations, root-cause status, and additional information needed; generated compliance is not guaranteed. Matching a citation does not establish causality. Formatting-sensitive validators and model judgments both have failure modes; grounding is not a guarantee of truth.

## 5. Cache and investigation history

History persists reports and their verification metadata for inspection and reuse. The service tries exact normalized-question matching first, then vector candidates with a Gemini equivalence check. Semantic validation currently uses a 0.90 similarity threshold and at most five candidates. Similarity alone is insufficient: asking why a timeout happened differs from asking how to prevent it.

Reuse requires dataset, evidence fingerprint, current cache version, a nonempty report, and grounded/cache-eligible status. Question embeddings are saved for eligible investigations. Their save failure is logged without discarding the completed investigation.

```mermaid
flowchart TD
    Request[Question and dataset] --> Exact{Exact cache hit?}
    Exact -->|Yes| Return[Return cached report]
    Exact -->|No| Semantic[Embed question and retrieve candidates]
    Semantic --> Equivalent{Equivalent question?}
    Equivalent -->|Yes| Validate{Revalidate candidate and fingerprint}
    Validate -->|Valid| Return
    Validate -->|Invalid| Lock[Acquire investigation advisory lock]
    Equivalent -->|No| Lock
    Lock --> Recheck{Fingerprint unchanged?}
    Recheck -->|No: release and restart| Exact
    Recheck -->|Yes| Again{Exact cache now available?}
    Again -->|Yes| Return
    Again -->|No| Graph[Run investigation graph]
    Graph --> Fingerprint[Compare before and after fingerprints]
    Fingerprint --> Save[Save outcome; changed evidence disables cache eligibility]
    Save --> Embedding[Save question embedding if eligible]
    Embedding --> New[Return new result and release lock]
```

The implementation source is [investigation_service.py](backend/app/services/investigation_service.py). Cache version is currently **v8**, superseding older v4/v5 notes. Increment it when changes to retrieval, prompts, embeddings, grounding, or cache behavior materially affect report validity; see [cache_config.py](backend/app/core/cache_config.py).

The SHA-256 fingerprint covers tracked log and embedding evidence. It detects changes in included fields, but computing it across a dataset costs database work. A fingerprint is not an immutable evidence snapshot.

## 6. Concurrency and connection management

Two advisory-lock protocols serve different purposes:

| Lock | Scope | Purpose and tradeoff |
| --- | --- | --- |
| Dataset shared/exclusive transaction locks | Short database operations | Coordinate fingerprint/cache reads with participating ingestion and embedding writes |
| Investigation session lock | Dataset, normalized question, fingerprint, cache version | Coordinate identical requests across processes while retaining a connection during the investigation |

Dataset shared locks are released before LangGraph and model calls. This avoids blocking ingestion throughout a slow investigation. Evidence can change while the graph runs; before/after fingerprints then prevent caching the resulting report under a stable evidence fingerprint. This does not guarantee all retrieval queries saw one consistent snapshot.

The investigation lock remains held across generation, with an exact-cache recheck after acquisition. It coordinates identical questions, not every semantically equivalent phrasing. Cache-ineligible outcomes may still require repeated work. Advisory locks only coordinate writers that follow the protocol.

The engine uses a pool of five persistent connections, ten overflow connections, and a 30-second pool wait. Investigation lock acquisition defaults to 30 seconds. Connection cleanup and lock handling are implemented, but retained lock connections still create pool pressure. API handlers map supported database/lock availability failures to HTTP 503 with retry guidance.

Sources: [dataset locks](backend/app/services/dataset_lock_service.py), [investigation locks](backend/app/services/investigation_lock_service.py), [database engine](backend/app/db/database.py).

## 7. Backend and API decisions

FastAPI exposes versioned investigation and dataset routes, validates input with Pydantic, and provides generated OpenAPI documentation. Services separate workflow orchestration, cache, and history from HTTP handling, allowing focused tests.

Investigation submission is synchronous. This keeps the API contract simple but ties request duration to retrieval and multiple model calls. There is no job queue or streaming progress contract. `/health` is a lightweight process check, not dependency readiness. Dataset discovery queries stored records rather than assuming every downloadable dataset was ingested.

History supports database-side filtering, search, sorting, and pagination. Report detail retrieves stored content without rerunning the graph. See [HISTORY_API.md](backend/HISTORY_API.md).

## 8. Frontend and package choices

The active frontend uses React, TypeScript, and Vite for a client-rendered application. React Router maps pages; TanStack Query manages server data; Axios centralizes API calls and errors. Tailwind, Base UI primitives, and shared components provide a consistent interface. These choices support a small dashboard without requiring a server-rendering framework.

The API client accepts a server root or a URL ending in `/api/v1`. It uses 30-second ordinary requests, a five-second health request, and a 180-second investigation submission timeout. Retry behavior must account for the backend potentially continuing after a client disconnect.

| Package or group | Role and reason |
| --- | --- |
| FastAPI / Uvicorn | HTTP validation, OpenAPI, and ASGI serving |
| Pydantic | Shared typed validation for API, logs, state, and structured model results |
| SQLAlchemy / Psycopg / pgvector | Transactions, PostgreSQL access, vector columns and queries |
| Sentence Transformers / Transformers / Torch | Local BGE model loading and inference |
| rank-bm25 | Small lexical-ranking implementation; avoids a separate search service |
| LangGraph | Explicit state transitions and bounded revision routing |
| langchain-core / langchain-google-genai | Prompt composition and Gemini integration |
| Tenacity | Shared retry behavior for model calls |
| python-dotenv | Local environment configuration |
| React / React DOM / TypeScript | Component UI with compile-time type checking |
| Vite | Local development server and production asset build |
| React Router | Client-side navigation and report-detail routes |
| TanStack Query / Axios | Server-state handling and consistent HTTP client behavior |
| Tailwind / Base UI / class-variance-authority | Styling, component primitives, and variant definitions |
| Lucide / fontsource packages | Icons and locally bundled typography |
| ESLint / TypeScript tooling | Static frontend checks |

These are functional reasons for the current choices, not claims that every alternative was benchmarked. Manifest presence does not prove every package is actively used. `requirements.txt` also contains transitive dependencies and omits several direct runtime imports; the README documents supplemental installation, but dependency pinning remains unfinished.

## 9. Validation and remaining work

The repository contains parser audits, deterministic grounding tests, graph and cache checks, concurrency/pool diagnostics, and history service/API tests. Older documents record successful individual runs. Those observations remain useful development history but should not be presented as a fresh suite run or broad accuracy certification.

Remaining work includes a reproducible dependency manifest, versioned schema migrations, pinned dataset/model provenance, complete embedding coverage measurement, retrieval and grounding benchmarks, semantic-cache threshold evaluation, and load testing. BM25 rebuilding and full evidence hashing need evaluation at larger scales. Deployment also needs an explicit authentication, retention, and operational monitoring design.

## 10. Consolidated source notes

All original root documentation is retained unchanged:

- [Original parser starter](docs/archive/README_parser_starter.md)
- [Project overview and earlier milestones](docs/archive/IncidentIQ_README_Updated.md)
- [Backend decisions and progress](docs/archive/IncidentIQ_Backend_Decisions_and_Progress.md)
- [Data notes](docs/archive/LOGHUB_DATA_README.md)
- [Earlier technical decisions](docs/archive/IncidentIQ_Technical_Decisions_README.md)
- [Earlier architecture review](docs/archive/incidentiq_architecture_decisions.md)

Current code takes precedence over archived statements that the API, frontend, or advisory locking are only planned.

## 11. Implementation evidence index

Use the linked source to verify details beyond the diagrams. Package rationale is an interpretation of its role in this code, not a claim about measured superiority or an undocumented historical selection process.

| Area | Source of truth |
| --- | --- |
| Normalized fields and parse fallback | [Event schema](backend/app/schemas/log_event.py), [Normalizer](backend/app/ingestion/normalizer.py) |
| Ranking and context rules | [RRF](backend/app/retrieval/rrf.py), [Heuristic reranker](backend/app/retrieval/reranker.py), [Context](backend/app/retrieval/context_retrieval.py) |
| Grounding checks and report behavior | [Nodes](backend/app/agents/nodes.py), [Validators](backend/app/graders/deterministic_grounding.py), [Grounding grader](backend/app/graders/grounding.py) |
| Cache eligibility and exact matching | [History service](backend/app/services/investigation_history_service.py) |
| Semantic threshold and candidates | [Semantic validator](backend/app/services/semantic_cache_validator.py), [Investigation service](backend/app/services/investigation_service.py) |
| Fingerprint fields | [Fingerprint service](backend/app/services/evidence_fingerprint_service.py) |
| HTTP contract and failure handling | [Router](backend/app/api/v1/investigations.py), [Schemas](backend/app/schemas/investigation.py), [Exception handlers](backend/app/core/exception_handlers.py) |
| Frontend packages and actual wiring | [Manifest](frontend/package.json), [Entry point](frontend/src/main.tsx), [API client](frontend/src/lib/api.ts), [Button](frontend/src/components/ui/button.tsx), [Styles](frontend/src/index.css) |
| Retry implementation | [Retry helper](backend/app/utils/retry.py), [LLM factory](backend/app/core/llm.py) |
| Existing validation code | [Unit tests](tests/unit), [Integration tests](tests/integration), [Diagnostic scripts](scripts) |

This review inspected source and counted local sample lines. It did not rerun parser accuracy evaluation, live Gemini investigations, a clean dependency installation, or the full test suite. Remaining-work items above are recommendations based on the implementation, not completed features.

## 12. Structured architecture documentation

The [Pydantic architecture contract](backend/app/schemas/architecture.py) groups decisions into sections with reasons, tradeoffs, status, and source references. [Reviewed content](backend/app/content/architecture.py) supplies the [architecture router](backend/app/api/v1/architecture.py). It is documentation rather than runtime telemetry. The workflow SVG is rendered from the same nodes and edges returned in JSON, avoiding a separately maintained image. See [the API contract](backend/ARCHITECTURE_API.md) for integration details; frontend migration remains separate.
