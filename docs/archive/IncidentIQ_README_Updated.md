# IncidentIQ — AI-Powered Production Incident Investigation

**IncidentIQ** is an evidence-first AI assistant for investigating software and infrastructure incidents from system logs. It retrieves relevant events, reconstructs an incident timeline, proposes possible explanations, and verifies the generated report against the underlying evidence. When logs do not establish a root cause, IncidentIQ reports that the cause is **unknown** rather than presenting a guess as fact.

> **Project status (November 2026):** The backend investigation workflow has passed a ZooKeeper LangGraph integration test, including deterministic evidence validation and LLM-based grounding. This is a development milestone, **not** proof of production readiness or root-cause accuracy across datasets. The HTTP API, frontend, and systematic benchmark evaluation are next steps.

## Objective

Production logs are noisy, inconsistent, and often spread across services and time windows. Finding a line containing “timeout” is not the same as explaining why the timeout occurred. IncidentIQ aims to make log investigation more systematic and auditable by combining structured log storage, hybrid search, contextual retrieval, AI reasoning, and evidence checks.

The system is **read-only**: it does not execute remediation or change production infrastructure.

## Architecture

```text
Loghub raw log samples
        |
Dataset-specific parsers + raw-only fallback
        |
Normalized log events
        |
PostgreSQL storage (+ vector search infrastructure)
        |
User question / dataset filter
        |
Dense retrieval + BM25 keyword retrieval
        |
Reciprocal Rank Fusion (RRF)
        |
Reranking + relevance grading
        |
Relevant logs + surrounding context logs
        |
LangGraph incident investigation
        |
Deterministic evidence checks
        |
LLM grounding check
        |
Grounded report OR bounded revision / unverified result
```

This diagram describes the current architectural direction and tested workflow; it is not a claim that every component has been independently benchmarked or deployed as a production service.

## Architecture decisions and tradeoffs

### 1. Start with the backend and real log samples

**Decision:** Build ingestion, retrieval, reasoning, and verification before a frontend. Use the public [Loghub](https://github.com/logpai/loghub) 2,000-line samples to develop and test the log pipeline.

**Why:** A polished UI cannot compensate for unreliable retrieval or unsupported conclusions. Loghub provides different log formats, making it useful for exercising parser and normalization behavior.

**Benefits:** Faster debugging, clear separation of responsibilities, and a reusable backend for a future API and UI.

**Costs and limitations:** Less visible progress for a demo; Loghub samples are not representative of every production incident and generally do not establish ground-truth root causes.

**Why this option:** It lets us validate correctness in smaller stages instead of debugging the UI, storage, retrieval, and LLM together.

### 2. Parse raw logs ourselves, rather than depend only on Loghub structured CSVs

**Decision:** Use dataset-specific parsing logic for raw Android, Apache, BGL, Hadoop, HDFS, HealthApp, HPC, Linux, Mac, OpenSSH, OpenStack, Proxifier, Spark, Thunderbird, Windows, and Zookeeper samples. Retain the raw line when parsing fails. Use upstream structured CSVs as references for validation, not as the sole source of parsed records.

**Why:** Log formats differ. Building parsers exposes the real ingestion challenges and gives us control over the fields needed for investigation.

**Benefits:** Transparent parsing behavior; flexible normalization; recoverable parsing failures; more meaningful engineering experience than merely loading prepared CSVs.

**Costs and limitations:** More regex and adapter maintenance, possible parsing errors, and differences from Loghub's reference structured fields.

**Why this option:** We prioritize understanding and preserving source evidence. A failed parse should never silently delete a potentially important log.

**Sample scope:** 16 datasets × 2,000 lines = **32,000 raw lines**. An earlier local test reported **31,981 parsed** records; this is a development observation, not a validated general parser-accuracy claim.

### 3. Normalize records into one shared event model

**Decision:** Represent heterogeneous logs with a common schema containing fields such as `timestamp`, `original_timestamp`, `node`, `component`, `level`, `pid/tid`, `message`, `label`, `source_file`, `line_number`, `raw_log`, `dataset`, `parse_status`, and `extra_fields`.

**Why:** Retrieval, database queries, and the investigation graph should not need custom logic for every log format.

**Benefits:** Consistent search and filtering, traceability to original text, and room for dataset-specific fields.

**Costs and limitations:** Some datasets lack timestamps or components; a universal schema can lose nuance if original fields are discarded.

**Why this option:** Keep both normalized fields **and** the raw log / extra fields, so consistency does not come at the cost of auditability.

### 4. Use PostgreSQL as the persistent evidence store

**Decision:** Keep application schema and database code in the backend; store runtime database data in a Docker-managed volume or other persistent data location, **not** as committed repository files. Use PostgreSQL for structured events and the selected vector-search infrastructure.

**Why:** Investigation needs filters by dataset, component, timestamps, and log IDs as well as semantic retrieval. A database provides more reliable querying than ad hoc CSV files.

**Benefits:** Structured querying, indexing, persistence, and a practical path to an API-backed application. PostgreSQL with pgvector can keep vector and relational evidence close together.

**Costs and limitations:** Requires database setup, migrations, storage management, and index tuning; PostgreSQL is more operationally involved than local CSVs.

**Why this option:** IncidentIQ needs structured evidence and semantic search, not just a collection of documents. **Do not commit raw datasets, database volumes, or secrets.**

### 5. Combine dense retrieval and BM25 keyword retrieval

**Decision:** Use **dense semantic search** alongside **BM25 lexical search**, rather than relying on either alone.

**Why:** A natural-language question may describe a failure without repeating the log's exact wording, while session IDs, error codes, and component names often require exact-token matching.

| Method | Strength | Weakness |
|---|---|---|
| Dense retrieval | Finds conceptually similar events even with different wording | May miss exact IDs or confuse semantically similar events |
| BM25 | Strong on rare terms, exact error strings, and identifiers | May miss relevant events expressed using different vocabulary |
| Hybrid | Covers both semantic meaning and exact terms | Adds complexity and requires evaluation/tuning |

**Why this option:** Incident investigation involves both human questions and machine-generated identifiers; the two search methods complement each other.

### 6. Fuse search results using Reciprocal Rank Fusion (RRF)

**Decision:** Combine dense and BM25 rankings using **RRF** instead of directly adding their raw similarity scores.

**Why:** Dense similarity scores and BM25 scores are on different scales. Naively adding them can make one retrieval method dominate for arbitrary reasons.

**Benefits:** Simple, transparent, rank-based fusion that does not require score calibration.

**Costs and limitations:** RRF ignores the size of score differences and needs a fusion constant; it cannot recover documents absent from both result sets.

**Why this option:** It is a practical, interpretable baseline before more complex learned fusion methods.

### 7. Rerank and grade evidence relevance

**Decision:** After candidate retrieval and fusion, apply a reranking step and LLM-based relevance grading to distinguish useful evidence from unrelated matches.

**Why:** Logs that contain the word “timeout” may refer to different services or unrelated incidents. Retrieval similarity is not proof of relevance.

**Benefits:** Better focus for the investigation, less irrelevant context passed to generation, and a clearer distinction between relevant, uncertain, and rejected evidence.

**Costs and limitations:** Additional latency, model calls, heuristic/model errors, and the risk of rejecting useful evidence. LLM relevance grades are not ground truth.

**Why this option:** We want to filter candidates before asking the investigation model to reason about them, while retaining the ability to inspect grading decisions.

### 8. Retrieve surrounding context, not only top search hits

**Decision:** Preserve nearby logs around retrieved events and keep them distinct from the top-ranked relevant logs.

**Why:** A timeout entry may only be understandable alongside the preceding connection attempt, subsequent retry, or related session activity.

**Benefits:** More complete timelines and fewer conclusions based on isolated log lines.

**Costs and limitations:** More evidence to process, potentially more noise, and no guarantee that adjacent lines share a causal relationship.

**Why this option:** Chronological context is essential to investigation, but adjacency is **context**, not proof of causation.

### 9. Use LangGraph for a controlled investigation workflow

**Decision:** Coordinate evidence retrieval, investigation generation, verification, and bounded revision with **LangGraph state and routing**.

**Why:** An incident investigation is a sequence of dependent decisions, not one prompt. We need to preserve the question, retrieved logs, report, verification outcome, and revision count between steps.

**Benefits:** Explicit state transitions, testable nodes, observable failure paths, and controlled retries.

**Costs and limitations:** More files, state definitions, and routing logic than a single LLM call; loops require clear termination rules.

**Why this option:** We can test each step independently and reject an unsupported report rather than always returning generated text.

### 10. Verify evidence deterministically before asking Gemini to judge grounding

**Decision:** Run **five deterministic validators** before the final LLM grounding assessment:

1. **Log references:** All cited log IDs must exist in retrieved evidence.
2. **Timestamps:** Claimed timestamps must match the stored log timestamps after timezone normalization. Support plain text, Markdown, backticks, and parentheses.
3. **Components:** The component attached to each log ID must match the stored component.
4. **Timeline coverage:** Every timeline log ID must have a verified timestamp and component.
5. **Event messages:** Each timeline entry must contain the actual message for its log ID, allowing minor formatting differences such as whitespace and an optional final period.

**Why:** An LLM can judge plausibility while missing an incorrect log ID, a swapped timestamp, or a fabricated event. Those are better checked with code against structured evidence.

**Benefits:** Reproducible, fast, inspectable checks; clear rejection reasons; avoids paying for an LLM grounding call when basic evidence checks already fail.

**Costs and limitations:** Format-sensitive extraction can miss legitimate output formats; substring matching may accept extra unsupported text; a matching log line does not establish a causal conclusion. Tests cover known cases, not every possible Markdown variation.

**Why this option:** Deterministic code handles exact facts, while Gemini assesses higher-level claims and whether hypotheses are clearly distinguished from observations. **Neither layer guarantees hallucination-free results.**

### 11. Distinguish observations, hypotheses, and unknown causes

**Decision:** Structure investigation reports with **Confirmed Observations**, **Incident Timeline**, **Possible Explanations**, **Root Cause Status**, and **Required Additional Information**.

**Why:** A session timeout can be observed directly, but network loss, client pauses, or server overload may remain unproven without metrics and client-side evidence.

**Benefits:** Makes uncertainty explicit, gives engineers actionable next checks, and reduces unsupported causal claims.

**Costs and limitations:** Reports may be less definitive than users expect; some cases cannot be resolved from logs alone.

**Why this option:** A truthful “unknown” is more useful than a confident but invented root cause.

### 12. Allow bounded revisions and reject unverifiable reports

**Decision:** When grounding fails, the graph can revise its report up to a configured limit. If the report still cannot be verified, return an unverified result instead of silently accepting it.

**Why:** Revisions can correct formatting or evidence mistakes, but unbounded loops waste time and tokens.

**Benefits:** Controlled recovery from errors and predictable termination.

**Costs and limitations:** Additional latency and cost; repeated revision may not solve missing evidence.

**Why this option:** Reliability requires both a correction path and an explicit stopping condition.

## Verified development results

### Timestamp grounding tests

The local `scripts.test_timestamp_grounding` run passed **7 tests**: incorrect/correct integration, correct/incorrect Markdown, correct/incorrect backtick timestamps, and parenthesized timestamps. The incorrect-timestamp integration test confirmed the Gemini grader was **not called**; the correct-timestamp test confirmed it **was called**.

### ZooKeeper LangGraph integration test

The local `python -m scripts.test_graph` run reported:

| Check | Observed result |
|---|---|
| Dataset | Zookeeper |
| Relevant logs | 2 |
| Context logs | 22 |
| Uncertain / rejected | 0 / 3 |
| Timeline events in generated report | 6 |
| Grounding verdict | `grounded` |
| Revision count | `0` |
| Unsupported claims | `[]` |
| Missing evidence | `[]` |

The report verified ZooKeeper session expirations after a **10,000 ms** timeout threshold and correctly stated that the **underlying root cause was unknown**. This confirms the tested path worked for that example; it does **not** establish overall retrieval accuracy, causal correctness, or robustness on all datasets.

## Data source and reproducibility

- **Log source:** [Loghub](https://github.com/logpai/loghub), maintained by logpai.
- **Initial scope:** 16 Loghub 2k samples, 32,000 raw lines in total.
- **Repository hygiene:** `data/raw/` is ignored; obtain source data separately using the project's acquisition script and comply with Loghub's terms.
- **Source acknowledgement:** Refer to the Loghub repository and its referenced research when using the datasets; consult the upstream license and citation instructions before redistributing any data.
- **Reproducibility limitation:** A pinned Loghub commit, checksums, and complete benchmark setup should be recorded before claiming a fully reproducible experiment.

## Project layout (key areas)

```text
backend/
  app/
    agents/             # LangGraph state, nodes, and workflow
    graders/            # Deterministic and LLM-based grading
    ingestion/          # Dataset parsers and normalization
    schemas/            # Shared log-event schemas
scripts/                # Data acquisition, validation, and tests
data/raw/               # Local datasets; ignored by Git
docs/                   # Detailed architecture and design notes
README.md               # Project overview and setup
```

File names and subfolders may evolve as the API is added; the listing is intended to describe the main responsibilities, not an exhaustive file inventory.

## Next steps (not yet claimed as complete)

1. **FastAPI:** Expose the workflow through a versioned investigation endpoint and request/response schemas.
2. **Evaluation:** Build labeled incident cases; measure retrieval Recall@k, citation correctness, unsupported-claim rate, latency, and costs.
3. **Robustness:** Test additional datasets, missing timestamps, alternate report formatting, duplicate log IDs, and misleading but superficially plausible explanations.
4. **Operations:** Add API error handling, configuration checks, tracing, Docker deployment validation, and CI.
5. **Frontend:** Build a UI after the API contract and investigation behavior stabilize.

## Design principle

**Retrieval finds possible evidence. Verification checks factual details. Reasoning proposes explanations. None of these alone proves a root cause.**

That distinction guides IncidentIQ's implementation choices and future evaluation.

## References

- [Loghub datasets](https://github.com/logpai/loghub)
- [pgvector](https://github.com/pgvector/pgvector)
- [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview)
- [Sentence Transformers](https://www.sbert.net/)
- [rank-bm25](https://github.com/dorianbrown/rank_bm25)
