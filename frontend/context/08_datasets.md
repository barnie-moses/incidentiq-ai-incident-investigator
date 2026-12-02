# 08 — Datasets

**Route:** `/datasets`  
**Approved image:** `../designs/04_datasets_page.png`

## Layout
Title and intro crediting Loghub; prominent attribution banner; dataset count from API; search and alphabetical sort; responsive grid of cards; link to original dataset; Investigate action preselecting dataset; global footer.

## Data
`GET /api/v1/datasets` returns `{ "datasets": [...] }`. Verify whether entries are strings or objects in actual service output. Render only fields that exist. Do not assume log counts, creation dates, types, or 32,000 total rows in DB. Sample processing count is not necessarily database count.

## Source mapping
Original upstream repository: https://github.com/logpai/loghub . For known dataset names, link to corresponding original directory only if verified; otherwise link to the root repo. Include source name and link consistently, without claiming ownership.

## Completion criteria
Live dataset cards, source links, working Investigate navigation, search, empty/error states and accessible controls.
