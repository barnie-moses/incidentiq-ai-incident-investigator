# 06 — Investigation Detail / Split Results

**Route:** `/investigations/:id`  
**Design:** approved split layout concept; no standalone final image approved. Use existing app theme and investigate reference.

## Desktop layout
60% report panel left, 40% supporting evidence panel right; independent scrolling where appropriate. Mobile: stack panels vertically. Header shows question, dataset, investigation ID, grounding status.

## Report
Render `final_report` safely as text or sanitized Markdown. Show `grounding_verdict`, `is_grounded`, `verification_reason`, `revision_count`, `relevant_log_count`, `context_log_count`, `unsupported_claims`, `missing_evidence`, and cache metadata where present. Distinguish 'grounded' from 'root cause conclusively established'; avoid false confidence.

## Evidence
Current investigation response has evidence **counts**, not necessarily log rows. Do not fabricate log messages. Show counts and an 'Evidence log details not yet available' state until a supporting-evidence API exists. Once available, show timestamps, level, component, raw message, source file, and line number; escape user/data text.

## API
Fetch `GET /api/v1/investigations/{id}`. Handle 404, 503, invalid IDs, loading and errors. Use shared response types; POST and GET share response shape, but GET cache flags may differ.

## Completion criteria
Displays real persisted report, grounded/not-grounded status and evidence counts; responsive split; no invented logs.
