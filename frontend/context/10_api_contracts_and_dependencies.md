# 10 — API Contracts and Backend Dependencies

## Known existing routes

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Backend health, e.g. `{ "status": "ok" }` |
| GET | `/api/v1/datasets` | `{ "datasets": [...] }`; elements are dataset-name strings |
| POST | `/api/v1/investigations` | `{ "question": "...", "dataset": "Zookeeper" }` |
| GET | `/api/v1/investigations/{investigation_id}` | Retrieve persisted investigation |

## Known investigation response fields
`question`, `dataset`, `final_report`, `grounding_verdict`, `is_grounded`, `verification_reason`, `revision_count`, `relevant_log_count`, `context_log_count`, `unsupported_claims`, `missing_evidence`, `investigation_id`, `cache_hit`, `cache_type`. Types match `backend/app/schemas/investigation.py`: report, verdict, verification reason, investigation ID and cache type are nullable; counts are integers, flags are booleans, and claim/evidence lists contain strings. Errors generally follow `{ "error": { "code": "...", "message": "...", "details": null } }`.

## Dependency status (reviewed November 12, 2026)
1. **History listing**: `GET /api/v1/investigations` with pagination/search/filter and timestamps. Implemented and connected to the History page; see `backend/HISTORY_API.md`. Successful submissions invalidate the history cache.
2. **Supporting log rows**: `GET /api/v1/investigations/{id}/evidence` returns persisted `relevant_logs` and `context_logs`, with status `available` or `not_recorded` for historical investigations. See `backend/EVIDENCE_API.md`.
3. **Architecture decisions**: `GET /api/v1/architecture/decisions` is implemented and connected through the central client and React Query. The page renders version-controlled decisions, limitations, attribution, stack and workflow. `/api/v1/architecture/workflow.svg` is resolved against the backend base URL. Source paths are displayed as repository paths, not API links. See `backend/ARCHITECTURE_API.md`.
4. **Live configuration metadata**: `GET /api/v1/configuration` exposes an explicit allowlist: model, retrieval_method, top_k, candidate_k and context_window. The form renders actual values read-only.
5. **Stats**: Overview uses the history API’s unfiltered `total` and `status=grounded` filtered `total` for saved-investigation counts and grounding rate. Recent reports request page 1, size 5, newest first. Counts never use the page length. These independent requests are not an atomic statistics snapshot.
6. **Dataset attribution metadata**: ideally source name/URL in dataset API, but static verified Loghub attribution can be used in frontend meantime.

## Integration rules
- Central Axios instance using `VITE_API_BASE_URL`; React Query for requests/cache/invalidation.
- API requests should be cancellable where appropriate; no infinite retries on failed LLM calls.
- Treat POST as potentially expensive: disable submit while pending; show user-friendly 503 and retry guidance.
- Do not expose `GOOGLE_API_KEY` in browser; Gemini remains server-side.
- Use existing backend response builder, exception handlers and CORS; avoid rewriting backend without agreement.
- Verify endpoints via `/openapi.json` or FastAPI `/docs` before implementation.

## Verification
The architecture router's `/openapi.json` was verified through FastAPI TestClient because no local server was listening on port 8000. Investigation types and history parameters were checked against the Pydantic schemas and route definitions. Dataset elements were checked against the service's `list[str]` return contract. Full live deployment verification remains a deployment check.

Evidence rows and configuration are now exposed. Historical investigations have counts but no evidence snapshot; the UI states this explicitly. Dataset attribution remains static outside the architecture response. No backend changes are required for this frontend integration stage.
