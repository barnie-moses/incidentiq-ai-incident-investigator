# Architecture API

`GET /api/v1/architecture/decisions` returns reviewed, version-controlled documentation. It does not inspect a deployment, query PostgreSQL, or call Gemini. The application startup still has the existing global configuration and dependency requirements.

## Response contract

The complete Pydantic contract is [architecture.py](app/schemas/architecture.py), and the reviewed content is [content/architecture.py](app/content/architecture.py).

| Field | Purpose |
| --- | --- |
| `schema_version` | Response shape version, currently `1.0` |
| `content_version`, `reviewed_on` | Documentation revision and source-review date |
| `kind` | `reviewed_documentation`; distinguish from live telemetry |
| `title`, `summary`, `limitations` | Page introduction and interpretation limits |
| `dataset` | Loghub/LogPAI acknowledgement, upstream and citation URLs, source paths |
| `sections[]` | Stable section ID, title, and decision cards |
| `technology_stack[]` | Stable group ID, title, and packages with purposes and references |
| `workflow` | Title, description, alt text, SVG URL, nodes, edges, source references |
| `references[]` | Source READMEs |

Each decision has `id`, `title`, `decision`, `reason`, `pros[]`, `cons[]`, `alternatives[]`, `status`, and `references[]`. Status is `implemented`, `planned`, or `evaluating`. An alternative is an option, not a claim that it was tested. Categories are represented by the enclosing section title rather than repeated on every card.

References contain `label` and a repository-relative `path`. The client can display these paths or construct repository links using its configured repository URL and revision. Do not interpret them as local API routes.

## Workflow image

`GET /api/v1/architecture/workflow.svg` returns `image/svg+xml`. The response includes accessible title/description text. JSON nodes and edges are the shared source for this image, so clients may instead render their own graph. The workflow is a simplified service/graph view; the decision sections describe lock and fingerprint details.

The JSON `workflow.image_url` is relative to the **API origin**, not the frontend origin. For example, if the backend is at `http://localhost:8000`, use:

```html
<img
  src="http://localhost:8000/api/v1/architecture/workflow.svg"
  alt="IncidentIQ cache, retrieval, generation, grounding, revision, and persistence workflow"
/>
```

No Mermaid library or image-generation service is needed to display the SVG.

## Fetching from the existing frontend client

```ts
// api already uses a base URL ending in /api/v1.
const { data } = await api.get('/architecture/decisions')
const imageUrl = `${apiBaseUrl}${data.workflow.image_url}`

// Existing decision cards can use the enclosing section as category.
const cards = data.sections.flatMap((section) =>
  section.decisions.map((decision) => ({
    ...decision,
    category: section.title,
  })),
)
```

This is a consumption example, not a completed frontend migration. The architecture page currently imports its static content. Its existing reference renderer expects `href`; adapt the new repository `path` references when wiring this API.

## Maintenance and validation

Keep the content aligned with [README.md](../README.md) and [TECHNICAL_DECISIONS.md](../TECHNICAL_DECISIONS.md). Update `content_version` and `reviewed_on` after reviewing implementation changes. Bump `schema_version` for incompatible contract changes. Avoid deriving runtime assertions from documentation status.

```bash
curl http://localhost:8000/api/v1/architecture/decisions
curl http://localhost:8000/api/v1/architecture/workflow.svg
python -m unittest discover -s tests/unit -p 'test_architecture_endpoint.py'
```

Tests validate the HTTP response contract, repository paths, graph references, SVG correspondence, and escaped diagram text without a live database or model.
