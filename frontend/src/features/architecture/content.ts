// Static documentation reviewed against local backend source on 2026-11-12.
// Replace this import with API data when an architecture endpoint is implemented.
export interface ArchitectureDecision {
  id: string
  category: string
  title: string
  decision: string
  reason: string
  pros: string[]
  cons: string[]
  alternatives: string[]
  status: 'implemented' | 'planned' | 'evaluating'
  references?: { label: string; href: string }[]
}

export const repository = 'https://github.com/barnie-moses/incidentiq-ai-incident-investigator'
export const source = (path: string) => `${repository}/blob/main/${path}`
export const loghub = 'https://github.com/logpai/loghub'

function entry(id: string, category: string, title: string, decision: string, reason: string, pros: string[], cons: string[], alternatives: string[], path: string): ArchitectureDecision {
  return { id, category, title, decision, reason, pros, cons, alternatives, status: 'implemented', references: [{ label: 'Implementation source', href: source(path) }] }
}

export const decisions: ArchitectureDecision[] = [
  entry('storage', 'Data & storage', 'PostgreSQL + pgvector', 'Store normalized logs, vectors, and investigation history in PostgreSQL.', 'Relational evidence and vector similarity can share one database.', ['SQL filtering and durable history', 'Fewer independent storage systems'], ['Database operations and index tuning', 'Vector storage adds overhead'], ['Dedicated vector database with separate relational storage'], 'backend/app/db/models.py'),
  entry('hybrid', 'Retrieval', 'Hybrid dense + BM25 retrieval', 'Combine semantic and lexical search before selecting evidence.', 'Logs mix natural language with exact identifiers and error strings.', ['Semantic matches and exact-term coverage'], ['More computation and tuning', 'Retrieval quality still needs broader evaluation'], ['Dense-only retrieval', 'BM25-only retrieval'], 'backend/app/retrieval/hybrid_search.py'),
  entry('langgraph', 'AI & reasoning', 'LangGraph orchestration', 'Use explicit retrieval, investigation, verification, revision, and rejection nodes.', 'An inspectable workflow makes evidence checks and failure paths explicit.', ['Modular stages', 'Conditional revision and insufficient-evidence paths'], ['More integration points', 'Multiple model calls add latency'], ['Single prompt', 'Hand-written workflow orchestration'], 'backend/app/agents/graph.py'),
  entry('parsing', 'Ingestion', 'Custom Loghub parsing', 'Parse dataset-specific formats and normalize them into a common log schema.', 'Different systems encode timestamps, severity, and components differently.', ['Control over field extraction', 'Preserves source file and line information'], ['Format-specific rules require maintenance'], ['Generic parsing library', 'Upstream structured CSV files'], 'backend/app/ingestion/parsers/all_loghub.py'),
  entry('raw', 'Ingestion', 'Raw-only preservation', 'Retain raw text and mark unsuccessful parses as raw_only.', 'A parsing failure should not silently discard possible evidence.', ['Evidence remains inspectable'], ['Incomplete fields limit structured filtering'], ['Discard failed records', 'Quarantine failed records separately'], 'backend/app/ingestion/normalizer.py'),
  entry('embeddings', 'Retrieval', 'Compact embeddings', 'Use BAAI/bge-small-en-v1.5 with 384-dimensional vectors.', 'Compact vectors support semantic retrieval and question-cache candidates.', ['Relatively small vector footprint', 'Local embedding inference'], ['Domain language can be difficult', 'Similarity does not prove equivalence'], ['Larger embedding model', 'Hosted embedding service'], 'backend/app/embeddings/generate.py'),
  entry('rrf', 'Retrieval', 'Reciprocal rank fusion', 'Merge dense and BM25 results using their ranked positions.', 'Rank fusion avoids directly comparing incompatible search scores.', ['Simple combination of ranked results'], ['Ignores score magnitude', 'Candidate selection still requires tuning'], ['Weighted score fusion'], 'backend/app/retrieval/rrf.py'),
  entry('reranking', 'Retrieval', 'Failure-aware reranking', 'Apply heuristic boosts for query terms, failure terms, and severity after RRF.', 'Promote evidence that matches the question and indicates a failure.', ['Transparent scoring rules', 'No additional reranking model required'], ['Hand-tuned heuristics may bias results', 'This is not a learned cross-encoder'], ['Cross-encoder reranking', 'Unmodified RRF order'], 'backend/app/retrieval/reranker.py'),
  entry('gemini', 'AI & reasoning', 'Gemini analysis', 'Create Gemini clients from centralized backend configuration.', 'Use one model integration for investigation and supporting checks.', ['Shared configuration', 'Natural-language reasoning over evidence'], ['External service dependency', 'Latency, cost, and nondeterministic output'], ['Another hosted LLM', 'Locally hosted model'], 'backend/app/core/llm.py'),
  entry('grounding', 'Reliability', 'Evidence grounding', 'Verify reports against retrieved evidence, with revision or rejection paths.', 'Unsupported root-cause claims must not be treated as reliable findings.', ['Records verification outcomes', 'Allows explicit insufficient-evidence responses'], ['Verification is fallible', 'Additional processing and model calls'], ['Unverified generation', 'Human review of every report'], 'backend/app/agents/nodes.py'),
  entry('cache', 'Reliability', 'Cache safety', 'Try exact reuse, then semantic candidates with equivalence validation; enforce grounding, eligibility, version, and evidence checks.', 'Similar wording alone does not justify reusing an investigation.', ['Avoids repeated full investigations', 'Rejects stale or ineligible reports'], ['Fingerprinting and equivalence checks cost time', 'Thresholds need broader evaluation'], ['No caching', 'Exact-match caching only'], 'backend/app/services/investigation_service.py'),
  entry('locks', 'Concurrency', 'Advisory locks', 'Use short dataset shared locks for database checks, exclusive locks in bulk ingestion and embedding writes, and a separate investigation lock for duplicate work.', 'Coordinate participating writers and cache checks without holding dataset locks throughout LLM work.', ['Coordinates cooperating database paths', 'Limits duplicate identical investigations'], ['Direct writes can bypass the protocol', 'Does not guarantee one evidence snapshot across an entire graph run'], ['Hold dataset locks for the full investigation', 'Snapshot-based evidence versioning'], 'backend/app/services/investigation_service.py'),
  entry('api', 'API', 'Standardized API responses', 'Use typed investigation responses and a common error envelope with code, message, and details.', 'Predictable contracts make client validation and error handling clearer.', ['Structured validation errors', 'Explicit saved-report fields'], ['Success payloads differ by endpoint; there is no universal success envelope'], ['Ad hoc response objects'], 'backend/app/core/exception_handlers.py'),
  { id: 'evaluation', category: 'Validation', title: 'Broader quality evaluation', decision: 'Evaluate retrieval quality and semantic-cache thresholds across more incident questions.', reason: 'Targeted implementation checks do not establish production accuracy.', pros: ['Evidence for future tuning'], cons: ['Requires labeled questions and representative evidence'], alternatives: ['Continue with targeted checks only'], status: 'evaluating', references: [{ label: 'Design review and open priorities', href: source('incidentiq_architecture_decisions.md') }] },
]

export const stack = [
  { title: 'Frontend', items: [['React + TypeScript', 'Typed page components and client interactions.'], ['Vite', 'Development server and production bundling.'], ['Tailwind CSS + shadcn/ui', 'Shared dark-theme styling and reusable components.'], ['React Router + TanStack Query', 'Client routes and server-state fetching.']], path: 'frontend/package.json' },
  { title: 'Backend & intelligence', items: [['FastAPI + Pydantic', 'HTTP routes, validation, and response schemas.'], ['SQLAlchemy', 'Database models and persistence.'], ['LangGraph + Gemini', 'Investigation workflow, reasoning, and verification.'], ['Sentence Transformers', 'Local BGE embeddings for semantic search.']], path: 'requirements.txt' },
  { title: 'Storage & infrastructure', items: [['PostgreSQL + pgvector', 'Log evidence, vectors, and saved investigations.'], ['Docker Compose', 'Local PostgreSQL service with a persistent volume.'], ['Loghub by LogPAI', 'Public raw logs used by dataset-aware ingestion.']], path: 'docker-compose.yml' },
]
