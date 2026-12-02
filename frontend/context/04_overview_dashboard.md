# 04 — Overview Dashboard

**Route:** `/`  
**Approved image:** `../designs/01_overview_dashboard.png`

## Layout
Hero: 'Investigate incidents with confidence.' and concise evidence-first subtitle. Primary action area contains dataset selector + question input + Investigate button. Add example prompts; choosing a prompt fills the question. Below: summary metrics, recent investigations (when API supports listing), optional dataset breakdown chart (only with real category data), visible Loghub acknowledgment, global footer.

## Behavior
- Dataset choices come from `GET /api/v1/datasets`.
- Submitting sends user to `/investigate` with the selected dataset/question via router state or URL search params; no duplicate POST by accident.
- Do not hardcode 16, 24, 18, 75%, example dates, or history records from mockup.
- When stats/history endpoints are absent, show useful 'Not available yet' states or omit corresponding widgets, not fictional numbers.
- Dataset source acknowledgment visible without scrolling to footer on typical desktop view.

## Completion criteria
Real dataset selection; working navigation to Investigate; responsive hero; clear loading, empty and failure states; source credit.
