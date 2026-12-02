# IncidentIQ

IncidentIQ investigates software and infrastructure incidents using system logs. Ask a question about a dataset to retrieve evidence, reconstruct a timeline, and generate a report with grounding checks. Reports distinguish observations from possible explanations and can state that the root cause is unknown.

The project includes a React frontend, FastAPI backend, PostgreSQL evidence store, investigation history, exact and semantic caching, and concurrency coordination. It is a development project; targeted checks do not establish production readiness or general root-cause accuracy. It does not execute infrastructure remediation.

See [Technical decisions](TECHNICAL_DECISIONS.md) for data processing, package choices, and tradeoffs. Documentation was checked against the source on November 12, 2026.

## Dataset acknowledgement

IncidentIQ uses log samples from **[Loghub, maintained by LogPAI](https://github.com/logpai/loghub)**. Credit for the source datasets belongs to the Loghub contributors and the original data providers; IncidentIQ supplies the ingestion and investigation application. See the upstream [citation instructions](https://github.com/logpai/loghub#-citation) and [dataset usage information](https://github.com/logpai/loghub#-license).

The project provenance is recorded in [download_loghub_datasets.py](scripts/download_loghub_datasets.py): `REPO_URL` points to `https://github.com/logpai/loghub.git`, `DATASET_FOLDERS` selects 16 folders, and `OUTPUT_DIR` is `data/raw/loghub`. [bulk_ingest.py](backend/app/ingestion/bulk_ingest.py) reads their `<dataset>_2k.log` files. The local sample files were counted during this documentation review: 16 × 2,000 = 32,000 lines. This verifies sample size, not parsing accuracy or incident ground truth. The downloader does not pin a source commit.

## Architecture

```mermaid
flowchart TD
    Raw[Loghub samples] --> Parse[Parse and normalize]
    Parse --> Logs[(PostgreSQL log records)]
    Logs --> Embed[Local BGE embeddings]
    Embed --> Vectors[(pgvector embeddings)]
    UI[React frontend] --> API[FastAPI]
    API --> Service[Investigation service]
    Service --> Cache{Eligible cached report?}
    Cache -->|Yes| Response[Report response]
    Cache -->|No| Graph[LangGraph investigation]
    Logs --> Graph
    Vectors --> Graph
    Graph <--> Gemini[Gemini generation and grading]
    Graph --> History[(Investigation history)]
    History --> Cache
    History --> Questions[Question embeddings]
    Questions --> Cache
    History --> API
    Graph --> Response
    Response --> UI
```

Mermaid diagrams render on GitHub and in Markdown viewers with Mermaid support.

## Features and tech stack

The UI provides an overview, investigation form, report details, searchable and paginated history, dataset discovery, and an architecture page. Reports expose grounding status, evidence counts, verification reasons, and missing evidence.

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, TypeScript, Vite 8, React Router 7 |
| UI | Tailwind CSS 4, Base UI, Lucide icons, local fonts |
| Client requests and server state | Axios, TanStack Query |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Storage | PostgreSQL 16, pgvector, SQLAlchemy, Psycopg 3 |
| Retrieval | Sentence Transformers, BGE small, rank-bm25, custom RRF and heuristic reranking |
| Investigation | LangGraph, LangChain Core, Gemini integration, Tenacity |
| Development | Docker Compose, Python tests and scripts, ESLint, TypeScript |

Frontend versions come from [package.json](frontend/package.json). The Python snapshot is [requirements.txt](requirements.txt), with the setup caveat below.

## Folder structure

```text
incidentiq-ai-incident-investigator/
├── backend/
│   ├── app/
│   │   ├── api/v1/       # Investigation and dataset endpoints
│   │   ├── agents/       # LangGraph state, nodes, routing
│   │   ├── core/         # Settings, LLM setup, errors, cache version
│   │   ├── db/           # Models, engine, table initialization
│   │   ├── embeddings/   # Batch log embeddings
│   │   ├── graders/      # Relevance and grounding validation
│   │   ├── ingestion/    # Parsers, normalization, bulk inserts
│   │   ├── prompts/      # Generation, grounding, revision
│   │   ├── retrieval/    # Dense/BM25 search, fusion, context
│   │   ├── schemas/      # Pydantic API and event models
│   │   ├── services/     # History, cache, fingerprints, locks
│   │   └── utils/        # Retry helpers
│   └── HISTORY_API.md
├── frontend/
│   ├── src/
│   │   ├── app/          # Layout
│   │   ├── components/   # Shared UI
│   │   ├── features/     # Pages and reports
│   │   ├── lib/          # API client and helpers
│   │   ├── styles/       # Theme
│   │   └── types/        # API types
│   └── context/          # Requirements and design context
├── data/raw/loghub/      # Downloaded samples; ignored by Git
├── scripts/              # Download, audit, integration diagnostics
├── tests/unit/           # Isolated history checks
├── tests/integration/    # Database/API checks
├── docs/archive/         # Original root documentation
├── docker-compose.yml   # PostgreSQL and persistent volume
├── requirements.txt
├── README.md
└── TECHNICAL_DECISIONS.md
```

`frontend/` is the active UI; the local `frontend-temp/` directory is not used below.

## Run locally

Use the repository root for backend and data commands. Prerequisites: Git, Docker with Compose, Python with `venv`, Node.js/npm compatible with the frontend dependency engines, and a Google API key. The project does not declare a supported Python version range; a clean-install compatibility matrix has not been established.

### 1. Install backend dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install fastapi uvicorn langgraph langchain-core langchain-google-genai rank-bm25 tenacity httpx
```

The supplemental command supplies packages used by application code or endpoint tests but missing from the requirements snapshot. Supplemental versions are unpinned. A fresh install has not been verified for this documentation update; the snapshot needs reconciliation if its pins cannot resolve on your platform. It is not a validated lockfile.

### 2. Configure the backend

Create or edit the root `.env`, preserving existing values where appropriate:

```dotenv
DATABASE_URL=postgresql+psycopg://incidentiq:incidentiq_dev@localhost:5432/incidentiq
GOOGLE_API_KEY=your_google_api_key
LLM_MODEL=gemini-3.5-flash-lite
LLM_MAX_RETRIES=2
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

The model name is the code default, not a guarantee of access for your account. Both database URL and Google key are required when settings load. Database credentials above match local Compose. The revision node currently hardcodes `gemini-3.5-flash-lite` and two retries, so changing these environment values does not change that step; see [nodes.py](backend/app/agents/nodes.py).

### 3. Start PostgreSQL and initialize a fresh database

```bash
docker compose up -d postgres
docker compose exec postgres pg_isready -U incidentiq -d incidentiq
docker compose exec postgres psql -U incidentiq -d incidentiq -c 'CREATE EXTENSION IF NOT EXISTS vector;'
python -m backend.app.db.init_db
```

Wait for PostgreSQL to accept connections before creating the extension. Initialization creates all four model tables but does not migrate existing schemas. Compose starts only PostgreSQL and persists data in the `postgres_data` named volume.

### 4. Download, audit, ingest, and embed

```bash
python -m scripts.download_loghub_datasets
python -m scripts.validate_all_loghub
python -m backend.app.ingestion.bulk_ingest
python -m backend.app.embeddings.generate
```

Bulk ingestion reads `<dataset>_2k.log` files. Parse failures preserve raw text; repeated ingestion skips existing source lines instead of updating them.

The default embedding command produces **up to 2,000 new embeddings total**, distributed across datasets. Both dense and BM25 search currently use only logs with the selected model's embeddings. To request broader coverage:

```bash
python -c 'from backend.app.embeddings.generate import generate_embeddings; generate_embeddings(limit=32000)'
```

Generation uses random sampling and per-dataset quotas, so inspect actual coverage. Initial model download requires network access.

### 5. Start the backend

```bash
source .venv/bin/activate
python -m uvicorn backend.app.main:app --reload --port 8000
```

API documentation: http://localhost:8000/docs. Process health: http://localhost:8000/health. Health does not check database or Gemini connectivity.

### 6. Start the frontend in another terminal

```bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

If `.env.local` already exists, edit it instead of copying over it. Set `VITE_API_BASE_URL=http://localhost:8000`. Open the URL Vite prints, normally http://localhost:5173. If the port changes, update backend `CORS_ORIGINS` and restart the API.

## API

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/v1/architecture/decisions` | Reviewed decision sections, stack, attribution, and workflow |
| GET | `/api/v1/architecture/workflow.svg` | Workflow image generated from the same graph data |
| GET | `/health` | Process health |
| GET | `/api/v1/datasets` | Dataset names stored in PostgreSQL |
| POST | `/api/v1/investigations` | Synchronous investigation or cache hit |
| GET | `/api/v1/investigations` | Filtered, paginated history |
| GET | `/api/v1/investigations/{id}` | Saved report |

```bash
curl http://localhost:8000/api/v1/datasets
curl -X POST http://localhost:8000/api/v1/investigations \
  -H 'Content-Type: application/json' \
  -d '{"question":"What caused the session timeouts?","dataset":"Zookeeper"}'
```

Use a dataset returned by discovery. New investigations can make multiple Gemini calls. The frontend submission timeout is 180 seconds; a browser timeout does not guarantee backend processing stopped. See [history API details](backend/HISTORY_API.md) and OpenAPI for the full contract.

## Checks and troubleshooting

```bash
# Root directory, virtual environment active, settings configured
python -m unittest discover -s tests/unit -p 'test_*.py'

# From frontend/
npm run lint
npm run build
```

Integration tests and diagnostic scripts may write to PostgreSQL or call Gemini. Inspect them before running against a database you want to preserve. Historical test results are not a current full-suite result.

| Symptom | Check |
| --- | --- |
| Settings import fails | Both required root `.env` variables |
| Missing vector type | Enable `vector` before initializing tables |
| Empty dataset list | Ingestion and API use the same database |
| Insufficient evidence | Sample relevance and embedding coverage |
| Browser connection error | API URL, backend process, CORS origin |
| HTTP 503 | Database availability, pool pressure, lock timeout |
| Missing columns in an older database | `create_all` does not perform migrations |

## Data and documentation history

The [downloader](scripts/download_loghub_datasets.py) selects Android, Apache, BGL, Hadoop, HDFS, HealthApp, HPC, Linux, Mac, OpenSSH, OpenStack, Proxifier, Spark, Thunderbird, Windows, and Zookeeper. Complete 2k samples total 32,000 lines. Consult upstream terms and attribution instructions before redistributing data. The download is not pinned to a commit.

Six original root documents are preserved in [docs/archive](docs/archive). They include historical results and superseded plans. This README and [TECHNICAL_DECISIONS.md](TECHNICAL_DECISIONS.md) are the current entry points.

## Verify this documentation against the project

These links support the implementation descriptions and diagrams. Setup commands are instructions, not a claim that a fresh installation or full integration run passed.

| Claim | Project evidence |
| --- | --- |
| UI pages and report fields | [Routes](frontend/src/App.tsx), [API types](frontend/src/types/investigation.ts) |
| Stack and frontend commands | [Frontend manifest](frontend/package.json), [Python snapshot](requirements.txt), [Compose](docker-compose.yml) |
| Environment defaults and health | [Settings](backend/app/core/config.py), [API application](backend/app/main.py) |
| Table initialization and relationships | [Initialization](backend/app/db/init_db.py), [Models](backend/app/db/models.py) |
| Parsing and duplicate handling | [Normalizer](backend/app/ingestion/normalizer.py), [Bulk ingestion](backend/app/ingestion/bulk_ingest.py) |
| Embedding quota and searchable subset | [Generator](backend/app/embeddings/generate.py), [Dense search](backend/app/retrieval/dense_search.py), [BM25](backend/app/retrieval/bm25_search.py) |
| Graph, cache, and persistence diagram | [Graph](backend/app/agents/graph.py), [Service](backend/app/services/investigation_service.py) |
| API routes and timeouts | [Investigations router](backend/app/api/v1/investigations.py), [Datasets router](backend/app/api/v1/datasets.py), [Client](frontend/src/lib/api.ts) |
| Available checks and ignored data | [Unit tests](tests/unit), [Integration tests](tests/integration), [Ignore rules](.gitignore) |

Architecture API schemas, SVG usage, and frontend consumption examples are documented in [ARCHITECTURE_API.md](backend/ARCHITECTURE_API.md). The current architecture page still uses static content until it is connected to this endpoint.
