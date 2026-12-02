# 07 — Investigation History

**Route:** `/history`  
**Approved image:** `../designs/03_history_page.png`

## Design
Page title 'Investigation History'; optional metrics; search field; dataset and grounding-status filters; sortable table with question, dataset, status, ID, created time, View action; pagination. Footer with source attribution.

## Backend dependency
Current known API supports `GET /api/v1/investigations/{id}` but **no confirmed list endpoint**. Do not build a fake history table from screenshot values. Ask backend agent to add a paginated `GET /api/v1/investigations` endpoint returning records and total count, with dataset/status/search filters and timestamps as appropriate. Align with actual DB schema.

## Behavior
Show a clear empty/unavailable state until endpoint exists. When supported, preserve search/filter in URL query params; use server pagination; View opens `/investigations/:id`. Metrics must be derived from real response or separate stats API.

## Completion criteria
No invented history; working filters, pagination and detail links when API is implemented.
