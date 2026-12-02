# IncidentIQ — Architecture Decisions and Technical Design Review

**Project:** IncidentIQ — AI-Powered Production Incident Investigation  
**Repository:** https://github.com/barnie-moses/incidentiq-ai-incident-investigator  
**Document date:** November 11, 2026  
**Status:** Working implementation with ongoing validation; not yet production-ready

## 1. Purpose and guiding principles

IncidentIQ investigates production incidents using application and system logs. A user asks a natural-language question, such as **“What caused a connection timeout?”**, and the system retrieves relevant evidence, generates an explanation, checks grounding, and saves the investigation.

The primary design principle is **evidence before explanation**. When the logs do not support a conclusion, IncidentIQ should say that evidence is insufficient rather than inventing a root cause. The second principle is **safe reuse**: avoid repeating costly investigations, but never reuse a report merely because a question looks similar.

## 2. Decision summary

| Area | Decision | Why |
| --- | --- | --- |
| Data source | Loghub datasets | Diverse, reproducible log formats |
| Parsing | Custom dataset-aware parsers | Control over normalization and error handling |
| Failed parsing | Preserve raw-only records | Do not discard possible evidence |
| Primary storage | PostgreSQL | Durable relational records and investigation history |
| Vector storage | pgvector | Search embeddings alongside relational data |
| Embedding model | `BAAI/bge-small-en-v1.5` (384 dimensions) | Compact semantic representation |
| Retrieval | Dense search + BM25 + reciprocal rank fusion (RRF) | Combine semantic and exact-term relevance |
| Workflow | LangGraph | Explicit retrieval, analysis, and verification stages |
| LLM | Gemini | Investigation reasoning and question-equivalence checking |
| Grounding | Verify reports against retrieved evidence | Reduce unsupported claims |
| History | Persist investigations | Auditability and reuse |
| Exact cache | Check before semantic cache | Fast reuse of identical questions |
| Semantic cache | Vector similarity followed by LLM equivalence | Reuse genuinely equivalent questions |
| Cache eligibility | Grounded, eligible reports only | Avoid recycling unreliable answers |
| Cache version | `CACHE_VERSION`, currently `v5` | Separate reports across important logic changes |
| Evidence validation | Dataset SHA-256 fingerprint | Reject reports based on changed evidence |
| Cache race mitigation | Recheck fingerprint before cache return | Reduce stale results during validation |
| Concurrency | Dataset-level coordination under consideration | Stronger protection against concurrent evidence writes |

## 3. Data source and ingestion

### Decision: Use Loghub

**Source:** https://github.com/logpai/loghub

The system has worked with 16 Loghub datasets: Android, Apache, BGL, Hadoop, HDFS, HealthApp, HPC, Linux, Mac, OpenSSH, OpenStack, Proxifier, Spark, Thunderbird, Windows, and Zookeeper.

**Importance and rationale:** Multiple log formats make IncidentIQ a general log-investigation project rather than a single-format demo. Loghub provides repeatable data for parser and retrieval tests.

**Pros:** Diverse systems and message styles; reproducible tests; no need to run a live production fleet to collect initial logs.

**Cons:** Historical or sampled datasets may not represent contemporary incidents; missing context may make root-cause analysis impossible; dataset licensing and attribution must be honored.

### Decision: Write custom parsers and normalize records

Parsers extract fields such as `timestamp`, `original_timestamp`, `node`, `component`, `level`, `pid`, `tid`, `message`, `label`, `source_file`, `line_number`, `raw_log`, `dataset`, `parse_status`, and `extra_fields`.

**Importance and rationale:** A common schema makes downstream storage and retrieval consistent even when raw log formats differ. The parser should retain records that cannot be fully parsed rather than silently dropping them.

**Pros:** Full control, easier debugging, support for new formats, and demonstrable engineering work.

**Cons:** Regex and format-specific parsing require maintenance; successful parsing does not necessarily mean every extracted field is correct.

**Observed progress:** A 32,000-record sample across 16 datasets yielded 31,981 parsed records. This is an implementation result, **not** a claim of universal parser accuracy.

### Decision: Keep raw datasets outside tracked source code

Downloaded datasets are stored separately from the application source and excluded from Git where appropriate. The project uses a dataset download script and keeps licensing/attribution in documentation.

**Pros:** Smaller repository, reproducible downloads, fewer accidental large commits.

**Cons:** New contributors must perform a setup/download step; upstream data availability and licensing remain dependencies.

## 4. Database design

### Decision: PostgreSQL and pgvector

The relevant tables include:

- `log_records`: original and normalized log evidence.
- `log_embeddings`: vectors representing log evidence.
- `investigations`: questions, reports, grounding outcomes, cache metadata, and history.
- `investigation_question_embeddings`: vectors of previously investigated questions.

**Importance and rationale:** The application needs ordinary relational filtering and persistence as well as vector similarity. PostgreSQL plus pgvector supports both in one system.

**Pros:** SQL joins and filters, durable history, familiar migration and operational tooling, fewer independent storage systems.

**Cons:** Storage and indexing overhead, tuning for larger collections, and responsibility for database operations.

**Additional organization decision:** Keep database models, schema/migrations, and application logic in source directories; keep database data volumes separate from source and raw datasets.

## 5. Embeddings

### Decision: `BAAI/bge-small-en-v1.5`

The model generates **384-dimensional** embeddings. Question embeddings are normalized and saved for cache candidate retrieval.

**Importance and rationale:** Equivalent questions can use different words. Embeddings support meaning-based retrieval beyond exact string matching.

**Pros:** Relatively compact vectors, practical inference, and similarity search without an LLM call for every candidate.

**Cons:** Semantic closeness is not proof of question equivalence; domain-specific language can be difficult; model or preprocessing changes can make old vectors incompatible or misleading.

**Implementation detail:** After a new investigation is saved, the system attempts to save a question embedding if `saved.cache_eligible` is true. Investigation 6 was confirmed to have a stored 384-dimensional question embedding using this model.

## 6. Retrieval

### Decision: Hybrid dense + BM25 retrieval with RRF

1. **Dense search** identifies semantically related log messages.
2. **BM25** identifies exact terms, identifiers, and technical error phrases.
3. **Reciprocal rank fusion (RRF)** combines rankings into a final evidence candidate list.

**Importance and rationale:** Logs contain both natural-language messages and precise identifiers. Neither semantic search nor lexical search alone is consistently sufficient.

**Pros:** Broader coverage and a better balance between synonyms and exact terms.

**Cons:** More components, tuning, and latency; fused rankings can still include irrelevant evidence.

**Open evaluation:** Retrieval precision/recall and the quality of selected context have not yet been comprehensively benchmarked.

## 7. LangGraph and Gemini

### Decision: Use an explicit LangGraph investigation workflow

On a cache miss, IncidentIQ creates an `IncidentState`, invokes LangGraph, and persists the result. The workflow covers evidence retrieval, report generation, and grounding checks, with revision behavior where configured.

**Importance and rationale:** Incident investigation is a multi-stage task. Explicit state and nodes make behavior easier to test and inspect than a single unconstrained prompt.

**Pros:** Modular steps, inspectable state, controllable verification, and clear failure paths.

**Cons:** More code and integration points, potentially several LLM calls, and higher latency/cost.

### Decision: Verify grounding and allow insufficient-evidence responses

Reports record a grounding verdict, verification reason, evidence counts, unsupported claims, and missing evidence. If no relevant logs are retrieved, the system can return **“Insufficient evidence to investigate the incident.”**

**Importance and rationale:** A confident but unsupported root cause is more harmful than an explicit uncertainty statement.

**Pros:** Better transparency, reduced hallucination risk, and clearer audit trails.

**Cons:** Verification is not infallible, can reject useful answers, and adds compute and latency.

**Observed case:** Investigation 7, asking how to prevent connection timeouts in Zookeeper, had zero relevant/context logs, no grounding verdict, `is_grounded=False`, and `cache_eligible=False`. This was treated as an evidence-limited outcome, not a valid cached answer.

## 8. Investigation history and caching

### Decision: Persist investigation reports

Saved investigations allow later inspection and reuse rather than regenerating the same analysis every time.

**Pros:** History, auditability, and potential cost savings.

**Cons:** Data growth, retention considerations, and the risk of reusing stale or inappropriate conclusions without safeguards.

### Decision: Exact-match cache first

Lookup requires matching question, dataset, evidence fingerprint, cache version, and eligible/grounded report conditions.

**Pros:** Fast and straightforward; avoids unnecessary LangGraph work.

**Cons:** Misses equivalent rephrasings.

### Decision: Semantic cache second

The semantic cache embeds the new question, retrieves candidate saved investigations using vector similarity, and asks Gemini whether a candidate question is genuinely equivalent. The current provisional similarity cutoff is **0.90**.

Examples:

| New question | Relation to “What caused a connection timeout?” | Intended cache behavior |
| --- | --- | --- |
| “Why did the connection time out?” | Equivalent cause question | Reuse if other safeguards pass |
| “How can I prevent connection timeouts?” | Prevention rather than cause | Do not reuse |
| “How many connections timed out?” | Count rather than cause | Do not reuse |

**Importance and rationale:** Similarity alone can conflate different tasks; LLM equivalence provides an additional meaning check.

**Pros:** Reuse across wording variations; fewer full investigations.

**Cons:** LLM validation still costs time/money; false-positive equivalence remains possible; the cutoff needs broader empirical testing.

### Decision: Cache only grounded and eligible reports

A cached report must pass the existing cache-eligibility and grounding conditions. An insufficient-evidence report is not eligible for reuse.

**Pros:** Limits propagation of unsupported reports.

**Cons:** Some repeated questions may still trigger new investigations, which is intentional when no trustworthy report exists.

## 9. Cache versioning

### Decision: Explicit `CACHE_VERSION`

Current setting in `backend/app/core/cache_config.py`:

```python
CACHE_VERSION = "v5"
```

**Importance and rationale:** Reports created under old retrieval, embedding, prompt, grounding, or cache-validation behavior should not silently be treated as equivalent to reports from a changed system.

**Pros:** Simple, predictable invalidation and clean test boundaries.

**Cons:** Existing cached work may no longer be reusable; older rows remain unless retention/cleanup is implemented.

**Standing rule:** Increment `CACHE_VERSION` whenever retrieval settings, prompts, query embedding behavior/model, grounding logic, or materially relevant cache validation changes. Do **not** increment for a mere import, syntax, or indentation fix.

## 10. Evidence fingerprints

### Decision: Deterministic SHA-256 evidence fingerprint per dataset

The fingerprint service hashes the tracked log evidence and stored log embedding data for a selected dataset. Cache lookups require the saved fingerprint to match the current one.

**Importance and rationale:** A previously grounded report may become stale after logs or embeddings change.

**Pros:** Detects tracked evidence changes and allows invalidation without manually comparing each report to all rows.

**Cons:** Rehashing can become expensive at scale; only included fields are protected; fingerprints alone do not lock data against concurrent changes.

### Decision: Recheck before returning cached results

Both exact and semantic cache paths now calculate another fingerprint before returning a hit. Before a new LangGraph run, the code refreshes its fingerprint baseline. After the run, it compares the evidence fingerprint again; if the evidence changed, the new investigation is saved without a stable evidence fingerprint for caching.

**Pros:** Reduces the window in which a stale report can be reused; avoids marking an otherwise stable new investigation ineligible solely because evidence changed during cache lookup.

**Cons:** Additional database work; a change immediately after the final check is still possible; there is no atomic guarantee that all evidence used during retrieval was a single consistent snapshot.

## 11. Validation and test evidence

| Test | Observed result | What it establishes |
| --- | --- | --- |
| Investigation 6 under `v4` | New, grounded, cache miss | New investigation path worked |
| Investigation 6 question embedding | Found, 384 dimensions | Automatic embedding storage worked |
| Rephrased cause question under `v4` | Semantic hit, investigation 6 | Equivalent-question reuse worked |
| Prevention question under `v4` | Cache miss, investigation 7 | Different task was not reused |
| Investigation 7 inspection | No relevant logs, not grounded/eligible | Insufficient-evidence path worked |
| Repeated cause question under `v4` | Exact hit, investigation 6 | Exact-match reuse worked |
| Simulated fingerprint mismatch | Both cache lookups returned false | Lookup filters rejected mismatched fingerprints |
| Temporary log-message change | Fingerprint changed; rollback restored it | Tracked evidence changes affected hash |
| Investigation 8 under `v5` | New, grounded, cache miss | Version separation worked |
| Repeated cause question under `v5` | Exact hit, investigation 8 | Exact caching still worked after rechecks |
| Rephrased cause question under `v5` | Semantic hit, investigation 8 | Semantic caching still worked after rechecks |
| PostgreSQL isolation check | `READ COMMITTED` | Established configured isolation level |
| Shared advisory-lock test | Second session observed lock held | Cross-session lock state visible |
| Shared row test | Session A saw Session B's committed update | New statements can see committed row changes |

**Interpretation limits:** These are targeted integration checks, not full performance, security, accuracy, or concurrency certification. The advisory-lock test did not test actual ingestion locks. The row visibility test did not modify production log evidence.

## 12. PostgreSQL concurrency

### Decision: Validate `READ COMMITTED` behavior

The `incidentiq` PostgreSQL database uses `READ COMMITTED`. A two-session test showed that Session A read `original`, Session B committed `modified`, and Session A's next read returned `modified` while its transaction remained open.

**Importance:** This supports the ability of successive fingerprint queries to observe newly committed changes.

**Limitations:** It does not stop writes immediately after the last check or guarantee consistency across all retrieval queries.

### Proposed, not yet implemented: Dataset-level advisory locking

The next proposed improvement is a shared protocol between ingestion and investigation: coordinate access to each dataset so writes cannot invalidate evidence while it is being relied upon.

**Potential pros:** Stronger coordination and fewer race conditions.

**Potential cons:** Waiting/throughput impacts, operational complexity, and risk from long-held locks during LLM operations.

**Design requirements before implementation:** Inspect actual ingestion write paths, decide lock scope and ownership, distinguish shared readers from exclusive writers where appropriate, define timeouts/failure behavior, and test concurrent ingestion against investigations. A lock in the investigation service alone is insufficient if ingestion does not participate.

## 13. Current architecture at a glance

```text
Loghub datasets
    |
    v
Custom parsing and normalization
    |
    v
PostgreSQL: log_records + log_embeddings (pgvector)
    |
    v
User question + dataset
    |
    v
Current evidence fingerprint
    |
    +--> Exact-match cache --> fingerprint recheck --> grounded report
    |
    +--> Semantic cache (vector search + Gemini equivalence)
    |                         --> fingerprint recheck --> grounded report
    |
    v
Cache miss
    |
    v
Refresh fingerprint baseline
    |
    v
LangGraph: hybrid retrieval --> Gemini analysis --> grounding verification
    |
    v
Check evidence fingerprint again
    |
    v
Save investigation; save question embedding if cache eligible
```

## 14. Priorities and open decisions

| Priority | Work | Why |
| --- | --- | --- |
| High | Review log ingestion transaction/write functions | Identify all paths that can change evidence |
| High | Design and test dataset-level concurrency coordination | Reduce stale-evidence race windows |
| High | Measure retrieval relevance | Ensure evidence selection is accurate |
| High | Evaluate grounding and unsupported-claim rates | Verify report quality |
| Medium | Benchmark and tune semantic cache threshold | Reduce false equivalence |
| Medium | Add automated regression/integration tests | Prevent behavior regressions |
| Medium | Verify FastAPI exposes `cache_hit` and `cache_type` | Make reuse visible to clients |
| Medium | Optimize fingerprint calculation | Control latency as datasets grow |
| Later | Add operational metrics, retention, and monitoring | Improve maintainability and production readiness |

## 15. Key tradeoffs and conclusion

**Reliability versus speed:** We accepted more stages and checks to prioritize evidence-based explanations over a single fast LLM answer.

**Reuse versus correctness:** We introduced caching to save work but restricted it through equivalence checks, grounding requirements, versioning, and fingerprints.

**Flexibility versus complexity:** Custom parsing, hybrid retrieval, LangGraph, and PostgreSQL make the project extensible but add maintenance and testing responsibilities.

**Current conclusion:** IncidentIQ has working ingestion, retrieval, investigation, grounding, and caching components with targeted successful tests. It is **not yet production-ready**. The most important remaining architecture issue is safe coordination between evidence updates and investigation/cache reads, followed by systematic evaluation of retrieval and report quality.
