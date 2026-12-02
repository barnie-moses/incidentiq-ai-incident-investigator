# Investigation history

`GET /api/v1/investigations` lists saved database records. It does not run an
investigation or call the LLM. No migration is required.

| Parameter | Default | Accepted values |
| --- | --- | --- |
| `page` | `1` | 1–1,000,000 |
| `page_size` | `20` | 1–100 |
| `dataset` | omitted | Exact dataset name, up to 50 characters |
| `status` | omitted | `grounded`, `partially_grounded`, `not_grounded`, `unknown` |
| `search` | omitted | Case-insensitive substring in question or dataset, up to 500 characters |
| `sort_by` | `created_at` | `created_at`, `question`, `dataset`, `grounding_verdict`, `investigation_id` |
| `order` | `desc` | `asc`, `desc` |

Filters combine with AND. `unknown` selects a null grounding verdict. Search
trims surrounding whitespace and treats `%` and `_` literally. Sorting places
nulls last and uses the ID as a deterministic tie breaker. Offset pagination may
shift when new investigations are saved between requests.

The response contains `records`, `total` (count after filters), `page`, and
`page_size`. Each record contains `investigation_id`, `question`, `dataset`,
`grounding_verdict`, `is_grounded`, and ISO-8601 `created_at`. Full reports and
cache internals are excluded; retrieve a report using the existing
`GET /api/v1/investigations/{id}` endpoint.

Empty results or out-of-range pages return HTTP 200 with an empty `records`
array. Invalid parameters return 422. Database connection or pool failures
return 503 with `Retry-After: 5`, using the existing application error envelope.

Example: `/api/v1/investigations?dataset=Apache&search=timeout&page=1&page_size=20`

Implementation follows the existing router → history service → SQLAlchemy model
structure, with response schemas in `app/schemas/investigation.py`.

Run isolated service and router checks (SQLite, no PostgreSQL or LLM needed):

```bash
.venv/bin/python -m unittest discover -s tests/unit -v
```
