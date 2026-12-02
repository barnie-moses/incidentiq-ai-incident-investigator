# Supporting evidence and runtime configuration

`GET /api/v1/configuration` returns only `model`, `retrieval_method`, `top_k`,
`candidate_k`, and `context_window`. The agent uses the same retrieval constants.
No credentials, connection strings, or environment dump are exposed.

`GET /api/v1/investigations/{id}/evidence` returns `investigation_id`, `status`,
`relevant_logs`, and `context_logs`. Status is `available` for snapshots (including
empty evidence) or `not_recorded` for older investigations. Unknown IDs return
404; invalid IDs return 422; database unavailability returns 503.

Each log includes log_id, dataset, timestamp, level, component, message,
source_file, line_number, raw_log. Unavailable metadata is null. Evidence is saved
in the investigation's transaction and remains unchanged if the log corpus changes.
Cached reports reuse their original investigation ID and snapshot. Historical
rows cannot be reconstructed reliably and are not backfilled.

Before running investigations against an existing database:

```bash
python -m scripts.create_investigation_evidence_table
```

The command adds only the new table and is safe to repeat. Fresh database setup
via `python -m backend.app.db.init_db` includes it automatically.

Read-only API startup no longer imports the model execution service. First POST
may initialize models and require network access; GET datasets/configuration/
history/evidence remains independent of that initialization.
