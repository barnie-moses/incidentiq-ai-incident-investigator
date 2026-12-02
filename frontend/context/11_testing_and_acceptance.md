# 11 — Testing, Accessibility, and Delivery

## Per-stage checks
- Run `npm run build` and available lint scripts after meaningful milestones, not endless repeated test loops.
- Verify desktop ~1440px, tablet ~768px and mobile ~390px.
- Keyboard accessible sidebar, forms, buttons, tabs, tooltips; visible focus and readable contrast.
- Loading, empty, success, 404, validation error, 503 and network error states.
- No console warnings, duplicate submissions, stale response navigation or hardcoded fake metrics.
- Source links open correct external URLs; footer appears on all routes.

## End-to-end manual journey
1. Open dashboard; see real datasets and attribution.
2. Start a new investigation with dataset and question.
3. Observe pending state; view report on detail route.
4. Refresh detail URL; GET loads persisted report.
5. Visit Datasets and open original source link.
6. Visit Architecture; inspect pros/cons and status.
7. History uses the implemented API; search/filter/view work. Empty results and unavailable-service states remain explicit.
8. Sidebar contains no Settings link; configuration panel has no dropdown arrows.

## Delivery expectations
For each stage, coding agent should summarize files created/changed, actual API dependencies, verification performed, known limitations, and next stage. Keep each change reviewable; do not implement all pages in a single unreviewed patch.

## Implemented acceptance suite — November 12, 2026

- `frontend/playwright.config.ts`: isolated Vite server and Chromium projects at 1440×900, 768×900 and 390×900.
- `frontend/e2e/acceptance.spec.ts`: six scenarios per viewport (18 cases). Covers seven routes, axe WCAG A/AA, page-width overflow, browser console errors/warnings, footer attribution, absent Settings navigation, dashboard handoff, pending submission guard, detail refresh, validation/503/network errors, 404/invalid IDs, empty datasets, history search/filter/view, source URLs, keyboard tabs/sidebar and late-response navigation.
- `frontend/e2e/fixtures/architecture.json`: reviewed backend documentation fixture. Investigation records are synthetic test-only fixtures; no fixture is imported into application code.
- Package scripts: `test:api`, `test:e2e`, `test:e2e:ui`. Browser test/config TypeScript is included in build type checking. Generated screenshots/traces are Git-ignored.

### Verification performed

Build, lint and six client API contract tests passed. Twelve browser cases passed in the initial browser run; the remaining six passed after correcting two test synchronization/assertion issues. The final coverage is 18 passing cases, including seven-route accessibility sweeps at all three sizes. No application accessibility violations or page-width overflow were reported by those sweeps. Representative desktop investigation, tablet history and mobile investigation screenshots were visually inspected. History intentionally scrolls horizontally inside its table on narrow screens.

### Remaining deployment acceptance

The automated browser suite intercepts API traffic. It does not verify PostgreSQL persistence, Gemini quality/availability, CORS on separate deployment origins, or upstream URL availability. Source checks assert intended hrefs rather than contacting external sites. The architecture SVG is substituted in browser tests; inspect the real generated SVG during live acceptance. Real dependencies remain `/api/v1/datasets`, POST/GET `/api/v1/investigations`, GET `/api/v1/investigations/{id}`, and the architecture JSON/SVG routes.

Run the manual journey above against a configured backend and ingested datasets before deployment. Check screen-reader usability, keyboard focus visibility through complete forms, and long report/decision content while scrolling. Axe and representative screenshots do not certify all accessibility requirements. No backend changes were made in this stage; no subsequent feature stage is started automatically.

### Dashboard API integration — November 12, 2026

Overview now requests the newest five history records and unfiltered total, plus
`status=grounded` with page size 1 for the grounded total. The grounding rate uses
server totals, not the current page. Both queries share the history cache prefix,
so successful investigations invalidate dashboard data too. Health is connected
through the existing `/health` client with a manual retry action.

Build, lint, six API contract tests, and all 21 browser cases passed. The added
scenario checks totals larger than the displayed page, report navigation, healthy
backend status, zero-record handling, and failed-request recovery at all three
viewport sizes. Live GET checks returned 200 for health, datasets, history,
grounded-filtered history, architecture JSON, and workflow SVG. The local backend
returned 16 datasets, 19 saved investigations, and 15 grounded verdicts at check
time. No live Gemini POST was made; submission remains covered with intercepted
browser traffic. Supporting log rows and exact runtime configuration still require
backend capabilities. The two metric requests are independent snapshots.

### Evidence, configuration, and dataset connection follow-up

Added persisted evidence snapshots and read-only configuration endpoints, with
frontend loading/error/historical states. The evidence table migration was applied
to the local database. New investigations save their evidence atomically; existing
reports return `not_recorded` rather than reconstructed evidence.

Local frontend requests now use the Vite proxy to `127.0.0.1:8000`. Model execution
imports are deferred until POST, so model initialization cannot block read-only
API startup. Live datasets and configuration were verified through the frontend
origin in Chromium at all three viewport sizes: all 16 dataset options loaded.

Validation: build, lint, 12 backend unit tests, 7 client contract tests, 24 mocked
browser acceptance cases, and 3 live read-only browser checks passed. Backend tests
cover persistence across sessions/source changes, atomic rollback, historical vs
empty evidence, 404/422/503 and the configuration field allowlist. No live Gemini
POST was made. Production deployments must apply the evidence table migration
and configure an API reverse proxy or an explicit API origin with suitable CORS.
