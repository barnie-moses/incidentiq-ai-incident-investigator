# 05 — New Investigation

**Route:** `/investigate`  
**Approved image:** `../designs/02_investigate_page.png`  
**Detail reference:** `../designs/06_default_configuration_detail.png`

## Main form
Dataset is a real selectable control populated from the datasets API. Question is a multiline text field. Example prompt chips can prefill question. Run Investigation button submits `POST /api/v1/investigations` with only `question` and `dataset` (per current contract). Validate nonempty fields, prevent duplicate submits, show pending/error states.

## Right column: Default Investigation Configuration
Read-only card, **no dropdown arrows**:
- Retrieval: Hybrid (Dense + BM25 + RRF)
- Model: actual configured Gemini model, if backend exposes it; otherwise label 'Gemini (backend configured)' rather than guessing a version.
- Top-K: actual backend value if exposed; otherwise 'Backend default', not an invented 20.
- Explanation: 'Defaults are managed by the backend and cannot be changed here.'

Do not send retrieval method, model, Top-K, or cache toggles in the POST request. Cache use is backend-managed.

## Additional panels
'How it works': Retrieve → Analyze → Verify → Report. Dataset information: name, source Loghub, original source link, and acknowledgment. Only display system type/log format if supported by trustworthy metadata; avoid inventing dataset metadata.

## On success
Navigate to `/investigations/{investigation_id}` when response contains an ID; optionally show response directly while routing. Display a truthful generic spinner during synchronous processing; don't pretend to know internal stage progress.

## Completion criteria
Real API POST, real dataset selection, no fake configuration controls, reliable error handling and navigation.
