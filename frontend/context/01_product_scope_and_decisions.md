# 01 — Product Scope and Approved Decisions

## Goal
Build a professional, evidence-first IncidentIQ web interface for a working FastAPI log investigation backend. This is a functional developer application, not a marketing landing page or generic chat UI.

## Approved design
- Dark mode by default; navy/slate surfaces, restrained electric-blue accent, subtle borders, rounded cards.
- Hybrid aesthetic: minimal developer tool + observability + AI investigation.
- Homepage is an **application dashboard**.
- Desktop investigation results use a **60/40 split**: report left, evidence right; stack vertically on small screens.
- Collapsible desktop sidebar is recommended, not required to block initial work.
- Sidebar order: Overview, Investigate, History, Datasets, Architecture. **Remove Settings**.
- Footer across every page credits LogPAI/Loghub and links to original source and IncidentIQ GitHub.
- Architecture page summarizes each decision and why it was made, with implementation status. Do not display repository paths or pros, cons, and alternatives lists.
- Show investigation defaults as static/read-only information: Hybrid (Dense + BM25 + RRF), configured Gemini model, configured Top-K. No chevrons, editable fields, or model picker. **Do not assume mockup's 'Gemini 2.5 Pro' or '20' match the live backend.**

## Scope limits
- No frontend configuration of retrieval, model, or Top-K unless backend capabilities are explicitly added.
- No fake live progress; a generic 'Investigation in progress' indicator is acceptable while awaiting a synchronous POST.
- No fabricated metrics, evidence, or history. Use honest empty/loading/error states.
- No Settings route. No unsupported upload, alerting, remediation, or production operations.

## Image references
See `../designs/`. Images guide layout and tone; do not reproduce illustrative numbers as facts.
