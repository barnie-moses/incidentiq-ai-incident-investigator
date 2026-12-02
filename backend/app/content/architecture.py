"""Reviewed content derived from README.md and TECHNICAL_DECISIONS.md.

Update this versioned content when those documents or the cited implementation change.
No database access, model calls, or runtime Markdown parsing is required.
"""
from backend.app.schemas.architecture import ArchitectureResponse


def reference(path: str) -> dict:
    return {"label": path.rsplit("/", 1)[-1], "path": path}


def decision(id, title, choice, reason, pros, cons, paths, alternatives=(), status="implemented"):
    return dict(id=id, title=title, decision=choice, reason=reason, pros=pros,
                cons=cons, alternatives=list(alternatives), status=status,
                references=[reference(path) for path in paths])


def technology(name, purpose, path):
    return dict(name=name, purpose=purpose, references=[reference(path)])


ARCHITECTURE = ArchitectureResponse.model_validate({
    "content_version": "2026-11-12.1",
    "reviewed_on": "2026-11-12",
    "title": "IncidentIQ architecture and technical decisions",
    "summary": "Parse log evidence, retrieve relevant events, generate an investigation, and verify its support before eligible reuse.",
    "limitations": [
        "Implemented means present in source, not production-certified or benchmarked.",
        "Rationale describes tradeoffs; alternatives are possibilities, not measured comparisons.",
        "This document is version-controlled content, not live deployment status.",
        "Dependency installation, retrieval accuracy, and full integration behavior are not certified by this endpoint.",
    ],
    "dataset": {
        "name": "Loghub", "maintainer": "LogPAI",
        "url": "https://github.com/logpai/loghub",
        "citation_url": "https://github.com/logpai/loghub#-citation",
        "acknowledgement": "Source logs are provided by Loghub contributors and original data providers. IncidentIQ supplies ingestion and investigation code. Follow upstream citation and usage instructions.",
        "references": [reference("scripts/download_loghub_datasets.py")],
    },
    "sections": [
        {"id": "data-processing", "title": "Data processing", "decisions": [
            decision("parsing", "Dataset-aware parsing", "Parse the 16 selected Loghub sample formats into a shared event schema.", "Common fields let retrieval operate across heterogeneous logs.", ["Traceable source files and line numbers"], ["Format-specific maintenance", "Parsed does not imply every field is correct"], ["backend/app/ingestion/parsers/all_loghub.py", "backend/app/schemas/log_event.py"], ["Import upstream structured CSVs"]),
            decision("raw-preservation", "Preserve raw evidence", "Retain raw text and mark failed parsing as raw_only.", "Failed parsing should not discard potential evidence.", ["Original text remains inspectable"], ["Missing normalized fields limit queries", "Only selected timestamp formats are converted; supported text timestamps are assigned UTC"], ["backend/app/ingestion/normalizer.py"]),
            decision("batch-ingestion", "Idempotent batch inserts", "Insert batches of 500 under a dataset writer lock; skip duplicate source lines.", "Repeated ingestion should avoid duplicate records.", ["Unique dataset/source/line constraint"], ["Changed text at an existing location is not updated", "Whole-dataset ingestion is not atomic"], ["backend/app/ingestion/bulk_ingest.py", "backend/app/db/models.py"]),
        ]},
        {"id": "storage", "title": "Storage and embeddings", "decisions": [
            decision("postgres", "PostgreSQL with pgvector", "Store logs, embeddings, reports, and question embeddings in four relational tables.", "SQL filters and vector similarity can share a database.", ["Durable history", "Fewer independent storage systems"], ["Database tuning and operations", "create_all is not schema migration"], ["backend/app/db/models.py", "backend/app/db/init_db.py"], ["Separate vector database"]),
            decision("embeddings", "Local BGE embeddings", "Use BAAI/bge-small-en-v1.5 and 384-dimensional vector columns.", "Compact local vectors support log search and cache candidates.", ["No hosted embedding API required"], ["Model download and inference cost", "Default generation requests only 2,000 new embeddings across datasets", "Random sampling limits reproducibility"], ["backend/app/embeddings/generate.py", "backend/app/db/models.py"], ["Larger local model", "Hosted embedding service"]),
        ]},
        {"id": "retrieval", "title": "Evidence retrieval", "decisions": [
            decision("hybrid", "Dense plus BM25", "Search semantic and lexical rankings over logs with the selected model's embeddings.", "Incident questions mix descriptions with exact technical terms.", ["Two complementary candidate rankings"], ["Unembedded logs cannot be primary search hits", "BM25 is rebuilt in memory per call"], ["backend/app/retrieval/dense_search.py", "backend/app/retrieval/bm25_search.py"], ["Dense only", "BM25 only"]),
            decision("ranking", "RRF and heuristic reranking", "Fuse ranked positions, then boost query terms, failure terms, and severity.", "Ranks avoid directly combining incompatible raw scores.", ["Inspectable rules", "No reranking model required"], ["Heuristics may bias evidence", "Improvement requires evaluation"], ["backend/app/retrieval/rrf.py", "backend/app/retrieval/reranker.py"], ["Cross-encoder reranking"]),
            decision("context", "Relevance grading and nearby context", "Grade the top five candidates and retrieve nearby source lines around relevant hits.", "Context helps interpret isolated events.", ["Relevant, uncertain, and rejected evidence remain distinct"], ["Model grading can reject useful evidence", "Adjacent events do not prove causality"], ["backend/app/retrieval/graded_search.py", "backend/app/retrieval/incident_retrieval.py", "backend/app/retrieval/context_retrieval.py"]),
        ]},
        {"id": "reasoning", "title": "Investigation and grounding", "decisions": [
            decision("langgraph", "Explicit graph orchestration", "Route retrieval through investigation, verification, up to two revisions, or rejection.", "State transitions expose correction and failure paths.", ["Testable stages", "Explicit insufficient-evidence outcome"], ["Multiple integration points and model calls"], ["backend/app/agents/graph.py", "backend/app/agents/routing.py"], ["Single prompt"]),
            decision("grounding", "Deterministic checks before Gemini grading", "Validate citations, timestamps, components, timeline coverage, and messages before higher-level grading.", "Exact evidence facts can be checked in code.", ["Inspectable failure reasons"], ["Formatting-sensitive checks", "Grounding is not proof of causality"], ["backend/app/agents/nodes.py", "backend/app/graders/deterministic_grounding.py"]),
            decision("gemini", "Gemini generation and checks", "Use the shared LLM factory for generation and grading; the revision node currently hardcodes its model and retries.", "One model integration supports structured checks and natural-language reports.", ["Shared configuration for factory callers"], ["External service cost and latency", "LLM_MODEL does not configure the revision node"], ["backend/app/core/llm.py", "backend/app/agents/nodes.py"], ["Another hosted model", "Local model"]),
        ]},
        {"id": "cache-concurrency", "title": "History, caching, and concurrency", "decisions": [
            decision("cache", "Guarded exact and semantic reuse", "Try exact cache first, then semantic candidates with equivalence validation, grounding, version, and fingerprint checks.", "Similar wording alone does not establish equivalent questions or current evidence.", ["Reuse eligible saved reports"], ["Fingerprint and equivalence cost", "Similarity threshold needs evaluation"], ["backend/app/services/investigation_service.py", "backend/app/services/semantic_cache_validator.py", "backend/app/core/cache_config.py"]),
            decision("locks", "Separate dataset and investigation locks", "Use short dataset locks for evidence operations and a session lock for identical investigations.", "Coordinate cooperating writers and duplicate work without blocking ingestion throughout model calls.", ["Cross-process coordination"], ["Lock connections consume pool capacity", "No single evidence snapshot throughout a graph run", "Direct writers can bypass the protocol"], ["backend/app/services/dataset_lock_service.py", "backend/app/services/investigation_lock_service.py", "backend/app/services/investigation_service.py"]),
        ]},
        {"id": "backend", "title": "Backend and API", "decisions": [
            decision("typed-api", "FastAPI and Pydantic contracts", "Use versioned routes, validated request/response models, and an error envelope.", "Explicit contracts help API clients handle reports and failures.", ["Generated OpenAPI", "Structured validation errors"], ["No universal success envelope"], ["backend/app/main.py", "backend/app/schemas/investigation.py", "backend/app/core/exception_handlers.py"]),
            decision("synchronous", "Synchronous submission and persisted history", "Return the investigation in the POST response; expose saved reports through paginated history and detail routes.", "A direct request/response contract keeps submission simple.", ["No job queue required"], ["Requests wait for model calls", "Client timeout does not guarantee processing stopped"], ["backend/app/api/v1/investigations.py", "backend/app/services/investigation_history_service.py"]),
        ]},
        {"id": "frontend", "title": "Frontend and packages", "decisions": [
            decision("react", "Typed client-rendered UI", "Use React, TypeScript, Vite, and React Router for dashboard pages.", "Components and routes organize the investigation interface.", ["Shared UI components", "Static type checks"], ["Client and API contracts must stay aligned"], ["frontend/package.json", "frontend/src/App.tsx"]),
            decision("client-state", "TanStack Query and Axios", "Manage server state with Query and centralize requests and timeouts in Axios.", "Pages need consistent fetching and error handling.", ["Shared API client"], ["Long-running submissions require timeout awareness"], ["frontend/src/main.tsx", "frontend/src/lib/api.ts"]),
        ]},
    ],
    "technology_stack": [
        {"id": "frontend", "title": "Frontend", "items": [
            technology("React / TypeScript / Vite / React Router", "Components, type checks, builds, and navigation", "frontend/package.json"),
            technology("TanStack Query / Axios", "Server state and HTTP requests", "frontend/src/lib/api.ts"),
            technology("Tailwind / Base UI / Lucide", "Styling, component primitives, and icons", "frontend/package.json"),
        ]},
        {"id": "backend", "title": "Backend and intelligence", "items": [
            technology("FastAPI / Pydantic", "HTTP contracts and validation", "backend/app/main.py"),
            technology("LangGraph / Gemini / LangChain Core", "State transitions, model integration, and prompts", "backend/app/agents/nodes.py"),
            technology("Sentence Transformers / rank-bm25", "Local embeddings and lexical ranking", "backend/app/retrieval/bm25_search.py"),
            technology("Tenacity / python-dotenv", "Retries and local configuration", "backend/app/utils/retry.py"),
        ]},
        {"id": "storage", "title": "Storage and infrastructure", "items": [
            technology("PostgreSQL 16 / pgvector / Docker Compose", "Persistent relational and vector storage", "docker-compose.yml"),
            technology("SQLAlchemy / Psycopg", "Database models, transactions, and PostgreSQL driver", "backend/app/db/database.py"),
        ]},
    ],
    "workflow": {
        "id": "investigation", "title": "Investigation workflow",
        "description": "Simplified service and graph control flow. Cache lookup includes semantic validation; locking and fingerprint rechecks are detailed in the decision sections.",
        "image_url": "/api/v1/architecture/workflow.svg",
        "alt_text": "A question first checks eligible cache reuse. On a miss, evidence retrieval leads to either insufficient evidence or generation and grounding. Verification accepts, revises up to twice, or rejects. Returned graph outcomes are saved.",
        "nodes": [
            {"id": id, "label": label, "x": x, "y": y} for id, label, x, y in [
                ("request", "Question + dataset", 350, 30),
                ("cache", "Eligible cache lookup", 350, 140),
                ("cached", "Return saved report", 700, 140),
                ("retrieve", "Retrieve evidence", 350, 250),
                ("insufficient", "Insufficient evidence", 0, 360),
                ("generate", "Generate investigation", 350, 360),
                ("verify", "Verify grounding", 350, 470),
                ("revise", "Revise report", 700, 470),
                ("accepted", "Grounded report", 350, 580),
                ("rejected", "Unverified result", 700, 580),
                ("save", "Save graph outcome", 350, 720),
            ]
        ],
        "edges": [
            {"source": a, "target": b, "label": label} for a, b, label in [
                ("request", "cache", ""), ("cache", "cached", "hit"),
                ("cache", "retrieve", "miss"), ("retrieve", "insufficient", "no relevant logs"),
                ("retrieve", "generate", "relevant logs"), ("generate", "verify", ""),
                ("verify", "accepted", "grounded"), ("verify", "revise", "revision allowed"),
                ("revise", "verify", "check again"), ("verify", "rejected", "limit reached"),
                ("insufficient", "save", ""), ("accepted", "save", ""), ("rejected", "save", ""),
            ]
        ],
        "references": [reference("backend/app/agents/graph.py"), reference("backend/app/agents/routing.py"), reference("backend/app/services/investigation_service.py")],
    },
    "references": [reference("README.md"), reference("TECHNICAL_DECISIONS.md")],
})
