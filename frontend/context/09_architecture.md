# 09 — Architecture & Design Decisions

**Route:** `/architecture`  
**Approved image:** `../designs/05_architecture_page.png`

## Page tabs
Architecture Overview (pipeline), Design Decisions (decision summaries with rationale and status), Technology Stack (organized frontend/backend infrastructure). Do not present proposed features as implemented.

## Pipeline
Loghub raw logs → custom parsing/normalization → PostgreSQL + pgvector → hybrid dense/BM25/RRF retrieval → LangGraph + Gemini analysis/verification → investigation report and persistence. Optionally show caching as an explicit branch/annotation. Link to dataset source and technical documentation.

## Data ownership
Recommended backend route: `GET /api/v1/architecture/decisions` returning structured version-controlled JSON. If endpoint is not built, frontend can import a reviewed, version-controlled **static content file** as documentation, clearly marked; do not falsely claim it came from API. Once endpoint exists, replace static source.

## Decision card schema
`id`, `category`, `title`, `decision`, `reason`, `pros[]`, `cons[]`, `alternatives[]`, `status` (implemented / planned / evaluating), optional `references[]`.

Display only the decision and reason as a summary, alongside its title, category, and status. Do not render source paths, pros, cons, or alternatives from the API.

## Initial topics
Custom Loghub parsing, raw-only preservation, PostgreSQL+pgvector, compact embeddings, hybrid retrieval, RRF, reranking, LangGraph, Gemini, evidence grounding, cache safety, advisory locks, standardized API responses. Validate against current backend before labeling implemented.

## Completion criteria
Responsive architecture diagram, readable decision cards, accessible tabs, explicit status and attribution, no misleading claims.
