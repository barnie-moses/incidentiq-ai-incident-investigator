# IncidentIQ frontend

React, TypeScript, Vite, Tailwind CSS v4, and shadcn/ui. Includes the shared application shell and overview dashboard backed by the datasets API.

## Local development

Use a supported Node.js LTS release and npm (verified with Node 22.22.1 / npm 10.9.4).

From the repository root:

```bash
npm --prefix frontend ci
cp frontend/.env.example frontend/.env.local # first setup only

docker compose up -d postgres
source .venv/bin/activate
python -m scripts.create_investigation_evidence_table
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

In another terminal, from the repository root:

```bash
npm --prefix frontend run dev
```

Open http://localhost:5173. The overview loads `GET /api/v1/datasets`, with loading, empty, and retry states. Backend health can be checked at http://127.0.0.1:8000/health. Embedding models load only when an investigation runs; read-only routes do not wait for model downloads.

## Configuration

`VITE_API_BASE_URL` defaults to empty (same origin). Vite proxies `/api` and `/health` to `API_PROXY_TARGET`, defaulting to `http://127.0.0.1:8000`. This avoids browser CORS and localhost address-family issues in local development. Production hosting must proxy these routes too, or set `VITE_API_BASE_URL` to the backend origin and allow the frontend origin in backend CORS. The API client accepts a server root or a URL ending in `/api/v1`, strips trailing slashes and repeated version prefixes, and uses `/health` at the server root. Restart Vite after editing environment variables.

All `VITE_` variables are public browser configuration. Never add API keys, database passwords, or other secrets. Commit `.env.example`; `.env.local` is ignored.

Backend CORS defaults already permit localhost and 127.0.0.1 on port 5173. Vite uses a strict port so it cannot silently move to an origin CORS rejects.

## Checks

```bash
npm --prefix frontend run build
npm --prefix frontend run lint
git check-ignore frontend/.env.local
```

TypeScript and Vite resolve `@/*` to `src/*`. shadcn/ui is configured in `components.json`; button and card are installed. Add other components as features require them.

Dataset attribution: [LogPAI / Loghub](https://github.com/logpai/loghub).

## Shared design system

Edit `src/styles/theme.css` to change the app-wide palette. `src/index.css`
exposes those tokens to Tailwind and existing shadcn components.

| Purpose | Reusable classes |
| --- | --- |
| Surfaces | `bg-background`, `bg-sidebar`, `bg-card` |
| Text | `text-foreground`, `text-muted-foreground`, `text-link` |
| Actions | `bg-primary text-primary-foreground` |
| Status | `text-success`, `text-warning`, `bg-success/10` |
| Typography | `font-sans` (Inter), `font-mono` (JetBrains Mono), `page-title` |
| Shape | `rounded-sm` (8px), `rounded-md` / `rounded-lg` (10px), `rounded-xl` (12px) |
| Borders and focus | `border border-border`, `focus-ring` |
| Elevation | `shadow-panel` |

Use `text-link` for readable blue text on dark surfaces; `primary` is the
stronger blue for button fills. Status text should sit on dark surfaces.
Use a text label alongside status colors.

```tsx
<Card className="border shadow-panel ring-0">
  <CardHeader><CardTitle>Investigation</CardTitle></CardHeader>
  <CardContent>
    <p className="text-muted-foreground">Supporting evidence</p>
    <code className="font-mono text-success">Grounded</code>
  </CardContent>
</Card>
```

`AppLayout` provides desktop collapse, a modal mobile navigation drawer,
keyboard focus handling, a scrollable main area, and the shared attribution footer.
Use `PageHeader` for page titles. Add pages as children of the layout route in
`App.tsx`; navigation styling is shared in `Sidebar`.

The Overview, Investigate, History, Datasets, Architecture, investigation detail,
and fallback 404 routes are wired. Overview uses real dataset names and counts,
example question chips, and visible Loghub attribution. Overview loads the five newest saved investigations and total count from the history API.
A separate grounded-status request supplies the server-wide grounded total; the rate
uses these totals, not the displayed page length. Empty history shows no rate.
The dataset acknowledgment banner follows recent investigations. No category chart is fabricated.
Submitting navigates to `/investigate?dataset=…&question=…` without a POST.
The Investigate form prefills that selection from the URL.
The investigation form validates the selection and question (at least five characters),
then sends only `dataset` and `question` to `POST /api/v1/investigations`.
Submission is guarded while pending and is never automatically retried. Requests
allow up to three minutes; a network interruption may leave backend work running.
Successful responses with an ID open `/investigations/:id`, which fetches the saved
report with GET and supports refresh. Responses without an ID display inline.
Configuration is read-only and comes from `/api/v1/configuration`. Evidence loads from `/api/v1/investigations/{id}/evidence`; new investigations persist exact evidence snapshots, while historical reports explicitly show that rows were not recorded.
History loads saved records from `GET /api/v1/investigations`, with server-side
pagination, question/dataset search, dataset and grounding-status filters, and
sortable columns. Search is applied on form submission. Filters, sort order,
page, and page size persist in URL query parameters; changing filters resets the
page. Dates display in the browser's local timezone, and View opens the saved
report. Loading, retry, empty results, and out-of-range pages have dedicated
states. No summary metrics are inferred from a single page of records.
See `backend/HISTORY_API.md` for the contract. Datasets loads real names and the
dataset count from the API, with case-insensitive search, alphabetical sorting,
loading/error/empty states, and links that preselect the Investigate form.
Source links use verified Loghub directories for known names and the upstream
repository for unknown names. Architecture provides a responsive pipeline, keyboard-accessible tabs, decision cards, and a technology stack. It loads reviewed documentation from `GET /api/v1/architecture/decisions` using React Query, with cancellation and loading/retry states. The workflow SVG uses the backend base URL; repository paths are not displayed. Decision cards summarize each choice and its rationale. Decisions and technology descriptions come from the API. A concise introductory notice omits version metadata, review dates, and detailed limitations.
For production hosting, configure SPA fallback to `index.html` for direct route visits.

Run client contract checks without a live backend or LLM call:

```bash
node --test frontend/scripts/test-investigation-api.mjs
```

## Browser acceptance checks

```bash
npm --prefix frontend ci
cd frontend
npx playwright install chromium
npm run test:api
npm run test:e2e
```

Playwright starts an isolated Vite server on port 4173 and runs Chromium at
1440×900, 768×900 and 390×900. Do not run another server on that port.
`npm run test:e2e:ui` opens the interactive runner. Failure screenshots and traces,
plus route screenshots from the layout test, are saved under `test-results/`.
These generated files are ignored by Git.

The suite intercepts API requests with explicitly synthetic investigation data;
no PostgreSQL or Gemini calls are made. The architecture JSON fixture is copied
from `backend/app/content/architecture.py`; refresh it when that contract changes.
The diagram image is a test fixture, so inspect the real backend SVG separately.
Tests cover route accessibility (axe WCAG A/AA), horizontal overflow, attribution,
console errors/warnings, keyboard navigation/tabs, submission and refresh, pending
submission guards, late responses, history filters, and failure states.
Automated axe results do not replace screen-reader or visual usability review.

Before deployment, repeat the journey in `context/11_testing_and_acceptance.md`
against the running backend with real datasets, confirm saved results survive
refresh, inspect the real workflow diagram, and check external source destinations.
This live check depends on PostgreSQL, ingested datasets, backend configuration,
and a working Gemini service. Supporting log rows and read-only settings use the evidence and configuration endpoints. Historical reports have no saved evidence snapshot.

Run read-only live browser checks with the backend running:

```bash
cd frontend
LIVE_API=1 npm run test:e2e -- live-api.spec.ts
```

These checks verify real dataset options and configured model values through the
frontend proxy without submitting a Gemini investigation.
