# IncidentIQ — Technical Decisions and Trade-offs

**Project:** [IncidentIQ — AI-Powered Production Incident Investigation](https://github.com/barnie-moses/incidentiq-ai-incident-investigator)  
**Purpose:** Explain what I chose to build, why I chose it, what I gained, what I gave up, and what remains to be proven.  
**Status:** Working ingestion and retrieval prototype; incident investigation and answer verification are not yet complete.

## Objective

I am building IncidentIQ to help investigate production incidents from system logs. Instead of returning a list of messages containing matching keywords, I want the system to retrieve relevant evidence, examine nearby events, distinguish an observed failure from its root cause, and eventually suggest actions supported by that evidence.

I chose to build the backend and retrieval pipeline first. An agent cannot investigate reliably if its input logs are poorly parsed, stored inconsistently, or retrieved without context. My priority has been to make each stage testable before connecting it to LangGraph.

## Source

I use [Loghub](https://github.com/logpai/loghub), maintained by logpai, as the initial public log collection. It provides raw logs from different systems and structured reference files that can help evaluate parsers. I began with 2,000-line samples from 16 datasets: Android, Apache, BGL, Hadoop, HDFS, HealthApp, HPC, Linux, Mac, OpenSSH, OpenStack, Proxifier, Spark, Thunderbird, Windows, and Zookeeper.

Loghub is a development and evaluation source, not a substitute for real production incident telemetry. Its datasets are not one shared incident, so I must not assume events from different datasets occurred in the same environment. Dataset use and redistribution should follow the upstream repository's applicable notices and citation guidance.

## Decisions, reasons, benefits, and downsides

### 1. Start with raw logs and custom parsers, not only structured CSVs

**Decision.** I ingest the raw Loghub samples and use dataset-aware Python parsers to extract fields. I keep the original raw line even if parsing is incomplete. The structured CSVs are useful as references, rather than being my only ingestion input.

**Why I chose it.** In a real incident, logs may arrive as raw text with different formats. Building the parsing layer helps me understand those formats and demonstrates more than simply loading a prepared dataset.

**Benefits.** Greater control over extraction; a reusable path for future raw log sources; visibility into parsing errors; and the ability to compare my parser against reference data.

**Downsides.** Regex and format-specific rules require maintenance, can extract the wrong fields while still reporting a match, and do not generalize automatically to unseen formats. The successful 32,000-record ingestion is **not** evidence of 100% field-level parsing accuracy.

**Why this trade-off fits.** Parser ownership and traceability matter for a backend-focused project. I accept more implementation work in exchange for understanding and controlling the ingestion process.

### 2. Normalize every log into a common event schema

**Decision.** I use a Pydantic `LogEvent` representation containing fields such as timestamp, original timestamp, dataset, node, component, level, message, source file, line number, raw log, parse status, and extra fields.

**Why I chose it.** The 16 sources do not share one log format. Retrieval and storage should work with a common interface without erasing dataset-specific information.

**Benefits.** Easier validation, predictable downstream code, preserved provenance, and the option to improve a parser without losing the original evidence.

**Downsides.** Some fields are missing or ambiguous; timestamps can have different formats or timezone assumptions; and a common schema cannot capture every source-specific detail without `extra_fields`.

**Why this trade-off fits.** A normalized schema is a practical boundary between format-specific ingestion and format-independent investigation.

### 3. Use PostgreSQL for records and pgvector for embeddings

**Decision.** I store normalized logs in PostgreSQL (`log_records`) and vectors in a separate `log_embeddings` table, linked by `log_id`. The database runs in Docker with the pgvector extension. Database application code belongs in `backend/app/db/`; raw datasets belong in `data/raw/`; live PostgreSQL files belong in a Docker-managed volume, not Git.

**Why I chose it.** I need durable structured records, SQL filtering, and vector similarity search. Using PostgreSQL for both metadata and vectors reduces the number of systems I must operate while building the first version.

**Benefits.** SQL joins, constraints, metadata filters, persistent storage, and vector search in one database. A separate embedding table allows model-specific embeddings without duplicating the log record. Unique keys help prevent duplicate ingestion and embeddings.

**Downsides.** PostgreSQL and pgvector need database setup and tuning; vector indexing and scale require more work later. A separate vector database could eventually offer features better suited to very large retrieval workloads.

**Why this trade-off fits.** Simpler operations and relational integrity are more valuable at this stage than introducing another database service prematurely.

### 4. Preserve source identity and make ingestion repeatable

**Decision.** I keep dataset, source file, and line number with each event and use a uniqueness rule on `(dataset, source_file, line_number)` for ingestion. The bulk ingestion path skips conflicts rather than inserting the same source line twice.

**Why I chose it.** Investigation results need to point back to specific log lines, and rerunning ingestion should not multiply records.

**Benefits.** Traceability, reproducible testing, safer reruns, and reliable links from search results to raw evidence.

**Downsides.** A source line's identity can change if files are reorganized or regenerated. Conflict-skipping does not automatically update a previously ingested record when parser logic improves; that requires an explicit reprocessing strategy.

**Why this trade-off fits.** Reliable provenance is more important than a sophisticated ingestion orchestration system in the first prototype.

### 5. Use BGE small embeddings and embed log messages

**Decision.** I use `BAAI/bge-small-en-v1.5` (384-dimensional vectors) and initially embed `message`, falling back to `raw_log` if needed. I store the embedding with its model name. The current implementation has embedded a **subset** of the 32,000 logs, not the entire collection.

**Why I chose it.** Semantic search should find related log descriptions even when the user's wording differs from the exact log text. A relatively small local model is practical for development on my machine.

**Benefits.** No embedding API call for every stored log, relatively compact vectors, and semantic matching beyond literal keywords.

**Downsides.** Short log lines, identifiers, error codes, and domain-specific messages may not be represented well. Embedding each message separately loses surrounding context. Loading the embedding model on every search adds latency and should be optimized. Results are limited to the embedded subset.

**Why this trade-off fits.** It gives me a manageable semantic baseline before experimenting with better representations, batching, caching, or contextual grouping.

### 6. Combine Dense Search with BM25 instead of using only one retriever

**Decision.** Dense Search uses pgvector cosine distance. BM25 ranks tokenized log messages by keyword relevance. For now, BM25 operates over the same subset of logs that have embeddings so the two retrievers can be compared and fused over a shared candidate pool.

**Why I chose it.** Log investigation needs both meaning and exact technical terms. A semantic model may understand a timeout concept, while BM25 can reward literal strings such as `timeout`, `IOException`, or a component name.

**Benefits.** Complementary retrieval signals and better coverage of natural-language questions and exact log terminology.

**Downsides.** BM25 is currently rebuilt in memory per query; it is not an efficient production index. Its simple tokenizer and stop-word rules can mishandle technical identifiers. Restricting BM25 to embedded logs excludes the remaining stored records.

**Why this trade-off fits.** Hybrid retrieval is a useful baseline for operational logs, and keeping the two retrievers separate makes debugging easier.

### 7. Fuse rankings with Reciprocal Rank Fusion (RRF)

**Decision.** I combine Dense Search and BM25 ranked lists using RRF, rather than directly adding cosine similarity and BM25 scores.

**Why I chose it.** Cosine similarity and BM25 scores have different scales. RRF uses rank positions, avoiding the need to assume their raw scores are comparable.

**Benefits.** Simple, transparent fusion that can reward documents found by both methods. It is easy to inspect the source rankings when a result looks wrong.

**Downsides.** RRF does not understand whether a log actually describes a failure. It can rank normal connection events highly when they appear near the top of both lists. The fusion constant and candidate depth still influence outcomes.

**Why this trade-off fits.** It is a straightforward, explainable way to combine two retrieval systems before introducing more advanced learned ranking.

### 8. Add a query-aware failure reranker

**Decision.** After RRF, I apply lightweight heuristics for query-term matches, failure-related words, and error levels. I added an extra boost when a failure term in the question also appears in the message.

**Why I chose it.** Early results for a connection-timeout question favored ordinary connection requests over actual timeout expirations. I wanted a simple way to prioritize likely failure evidence and understand why results moved.

**Benefits.** Fast, interpretable scoring; no additional model required; and actual ZooKeeper timeout-expiration logs rose to the top in our test.

**Downsides.** Fixed weights are hand-tuned and not validated broadly. A message saying `negotiated timeout` can receive a boost even though it describes normal operation. A warning level does not prove causation.

**Why this trade-off fits.** Heuristics provide a useful prototype and diagnostic baseline, but I do not treat them as a final relevance model.

### 9. Add Gemini document relevance grading after retrieval

**Decision.** I use Google Gemini through LangChain with structured Pydantic output: `relevant`, `not_relevant`, or `uncertain`, plus a short reason. The grader receives the user's question and a retrieved log message.

**Why I chose it.** Matching `timeout` is not the same as describing a timeout failure. I need a semantic check that can reject normal operational messages even when they contain the same keywords.

**Benefits.** Better distinction between failure evidence and keyword overlap; inspectable grading reasons; and a predictable schema for future LangGraph branches.

**Downsides.** Gemini calls add cost and latency, may hit rate limits, and can vary between runs. We observed the same kind of timeout-expiration log being graded differently before refining the prompt. A grader can also overstate causal claims in its explanation.

**Why this trade-off fits.** A structured relevance check is valuable, but it must be treated as an imperfect classifier. I will evaluate it on labeled examples and separate *relevance* from *proof of root cause*.

### 10. Filter by dataset before retrieval

**Decision.** Dense Search and BM25 accept an optional `dataset` parameter, passed through Hybrid Search and graded search. The filter is applied to the candidate collection before ranking.

**Why I chose it.** A ZooKeeper incident should not be explained using unrelated Thunderbird or Linux sample logs merely because they mention connections or sessions.

**Benefits.** More focused results, less cross-system noise, and clearer incident boundaries. The default remains cross-dataset search when no filter is supplied.

**Downsides.** A strict dataset filter can miss relevant events when a real incident spans multiple services. Dataset names are only a first approximation of production service identity.

**Why this trade-off fits.** It prevents misleading cross-dataset conclusions now, while leaving room for explicit multi-service investigation later.

### 11. Retrieve surrounding raw log lines for context

**Decision.** Given a `log_id`, I retrieve a configurable number of lines before and after it from the same dataset and source file, ordered by line number.

**Why I chose it.** One log message may show that something failed without explaining what happened before or after. Incident analysis needs a sequence of events, not just isolated search hits.

**Benefits.** Preserves local sequence, exposes nearby warnings and related events, and keeps a link to the original source. In our test around ZooKeeper log `31275`, lines 1270–1280 included two more session-expiration messages at lines 1277 and 1278.

**Downsides.** Nearby lines are not necessarily causally related. Interleaved services, asynchronous logging, and multiple files can make line order misleading. A fixed ±5-line window can miss relevant events elsewhere.

**Why this trade-off fits.** Line-based context retrieval is a small, testable first step before adding time-window, session-ID, component, and cross-file correlation.

## Current pipeline

```text
Raw Loghub samples
    ↓
Custom dataset parsers → normalized LogEvent
    ↓
PostgreSQL log_records
    ↓
BGE embeddings → pgvector log_embeddings
    ↓
Dense Search + BM25 (optional dataset filter)
    ↓
Reciprocal Rank Fusion
    ↓
Query-aware failure reranker
    ↓
Gemini relevance grader
    ↓
Relevant / Uncertain / Rejected log groups
    ↓
Surrounding-line context retrieval (implemented separately)
```

**Important:** The context retriever has been tested independently; it is **not yet automatically wired into** `graded_search()` or a LangGraph investigation workflow.

## Steps and tests completed

| Component | Observed result | What it does **not** prove |
|---|---|---|
| Ingestion | 32,000 records stored across 16 Loghub sample datasets | Field-level parser accuracy or production readiness |
| Embeddings | Approximately 2,501 embeddings generated during development | Full-corpus retrieval coverage |
| Dense Search | Returned semantically similar ZooKeeper logs | Every top result represents a failure |
| BM25 | Retrieved literal timeout and session matches | Keyword overlap means incident relevance |
| RRF + reranker | Timeout-expiration logs `31275` and `31331` rose to the top | Fixed boost weights generalize to other incidents |
| Gemini grading | Latest test: 3 relevant, 0 uncertain, 2 rejected among 5 ZooKeeper candidates | Stable grading accuracy or confirmed root causes |
| Dataset filtering | ZooKeeper-only results when requested | Correct cross-service incident correlation |
| Context retrieval | Returned 11 lines around log `31275`, with the target at line 1275 | Nearby events caused the target failure |

### What the ZooKeeper test taught me

- `Expiring session ..., timeout of 10000ms exceeded` confirms an observed timeout event, but not why the client or server failed to respond.
- `Established session ... with negotiated timeout 10000` is normal establishment activity; the word `timeout` alone is not evidence of a failure.
- `ZooKeeperServer not running` is a potentially important error, but the available snippets do **not** establish that it caused the other session expirations.
- Two additional expiration messages near log `31275` show why neighboring context matters, without proving a shared root cause.

## Decisions intentionally deferred

These are planned or open decisions, **not completed features**:

1. **Incident correlation:** add time ranges, component/service filters, session identifiers, and cross-file context; handle missing and inconsistent timestamps.
2. **LangGraph workflow:** connect retrieval, grading, context expansion, investigation, and bounded corrective retries.
3. **Answer generation:** produce incident explanations and candidate solutions with explicit evidence references.
4. **Groundedness/hallucination checking:** verify that each factual claim is supported by retrieved logs or trusted runbooks. Unsupported causes should be labeled as hypotheses or unknowns, not facts.
5. **Answer relevance checking:** evaluate whether the final report answers the user's question.
6. **Knowledge base:** retrieve runbooks and troubleshooting documentation separately from raw incident evidence; a general troubleshooting guide is not proof that a specific cause occurred.
7. **Evaluation:** create labeled queries and logs, measure retrieval recall/precision and grading consistency, test causal overclaims, and compare against simpler baselines.
8. **Performance:** reuse the embedding model across queries, cache grading when appropriate, avoid rebuilding BM25 for every search, and consider vector indexes and batch LLM calls.
9. **Security and operational readiness:** protect secrets, handle sensitive log content, enforce access controls, add observability, and document retention and deployment requirements.

## Ultimate rationale

I chose a staged, evidence-first architecture because **finding a log that mentions an error is not the same as investigating an incident**. Custom ingestion gives me control over the source data. PostgreSQL and pgvector provide a practical shared storage foundation. Dense Search and BM25 complement each other. RRF combines them without mixing incompatible score scales. A transparent reranker improves failure-oriented ranking, and Gemini adds a semantic relevance check. Dataset filtering and surrounding-line retrieval keep the evidence closer to a real incident context.

The cost of these decisions is additional complexity, more components to test, imperfect parsing, heuristic ranking, and LLM grading that can still make mistakes. I accept those limitations because each component is independently inspectable and can be improved with measured evidence. I am deliberately **not** claiming that IncidentIQ can determine root causes or prevent hallucinations yet. The next stage is to connect these pieces into an investigation workflow and evaluate whether its conclusions are actually supported.

## Repository notes

Suggested location for this document: `docs/02_technical_decisions_and_tradeoffs.md`. Link it from the root `README.md` under an **Architecture and Decisions** section. Keep installation instructions, commands, and the latest project status in the root README; keep the detailed reasoning here so the main README remains readable.

**References:** [Loghub](https://github.com/logpai/loghub) · [pgvector](https://github.com/pgvector/pgvector) · [Sentence Transformers](https://www.sbert.net/) · [rank-bm25](https://github.com/dorianbrown/rank_bm25) · [LangChain Google Generative AI](https://docs.langchain.com/oss/python/integrations/chat/google_generative_ai) · [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview)
