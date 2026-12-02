# 03 — Design System, Shared Layout, and Routing

## Reference
Use all approved page images in `../designs/` for consistent visual language.

## Tokens
- Background `#0C111B`; sidebar `#121B2B`; card `#172235`; accent `#3567E8`.
- Text primary `#F3F6FC`; secondary `#A0AEC4`; success `#22A879`; warning `#E5A547`.
- Inter for UI; JetBrains Mono for log messages, timestamps, and technical identifiers.
- 8–12px radii, thin borders, restrained shadows, clear focus rings and accessible contrast.

## Shell
Build `AppLayout` with fixed/collapsible sidebar, top page heading area, main scroll region, and shared footer. Sidebar has **exactly** Overview, Investigate, History, Datasets, Architecture; no Settings. Highlight active route, provide mobile navigation. Footer includes Loghub source link and IncidentIQ GitHub link.

## Routes
`/` Overview; `/investigate` Investigate; `/investigations/:id` Detail; `/history` History; `/datasets` Datasets; `/architecture` Architecture; fallback 404.

## Suggested source structure
```text
frontend/
  docs/ designs/
  src/
    app/           # router, providers, app layout
    components/    # common UI, navigation, status, footer
    features/      # overview, investigate, investigations, history, datasets, architecture
    lib/           # API client, helpers
    types/         # API TypeScript types
    styles/        # theme/global CSS
    main.tsx
  .env.example
  package.json
```
Prefer feature-based components; no need to mirror backend Python directories.

## Completion criteria
All routes render placeholders with correct shared layout, responsive behavior, footer and active nav; no fake Settings item.
