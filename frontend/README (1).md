# IncidentIQ — Frontend Implementation Handoff

This folder contains the **approved visual references** and a step-by-step implementation plan for a coding agent. The mockups are design references, **not screenshots of implemented functionality**. Numbers, dates, investigation IDs, model names, and log details pictured may be illustrative and must not be hardcoded as real backend values.

## Approved pages

| Page | Route | Design reference | Instructions |
| --- | --- | --- | --- |
| Overview | `/` | [Overview](designs/01_overview_dashboard.png) | [04](docs/04_overview_dashboard.md) |
| Investigate | `/investigate` | [Investigate](designs/02_investigate_page.png) | [05](docs/05_investigate.md) |
| History | `/history` | [History](designs/03_history_page.png) | [07](docs/07_history.md) |
| Datasets | `/datasets` | [Datasets](designs/04_datasets_page.png) | [08](docs/08_datasets.md) |
| Architecture | `/architecture` | [Architecture](designs/05_architecture_page.png) | [09](docs/09_architecture.md) |
| Investigation detail | `/investigations/:id` | No approved standalone image; split layout specified in docs | [06](docs/06_investigation_results.md) |

Additional references: [default configuration](designs/06_default_configuration_detail.png), [stack overview](designs/07_technology_stack_reference.png).

**No Settings page, no Settings sidebar item.** The investigation configuration is informational, not editable. Dataset selection and question text are the only current user inputs for a new investigation.

## Implementation order

1. [01 — Product scope and decisions](docs/01_product_scope_and_decisions.md)
2. [02 — Local environment and installation](docs/02_environment_setup.md)
3. [03 — Design system, app shell, and routing](docs/03_design_system_and_shell.md)
4. [04 — Overview dashboard](docs/04_overview_dashboard.md)
5. [05 — Investigate page](docs/05_investigate.md)
6. [06 — Investigation results](docs/06_investigation_results.md)
7. [07 — History](docs/07_history.md)
8. [08 — Datasets](docs/08_datasets.md)
9. [09 — Architecture decisions](docs/09_architecture.md)
10. [10 — API contracts and missing backend capabilities](docs/10_api_contracts_and_dependencies.md)
11. [11 — Testing, accessibility, and delivery](docs/11_testing_and_acceptance.md)

## Agent operating rules

- Implement **one numbered stage at a time**; review changes before moving on.
- Work inside the existing IncidentIQ repository; this package is documentation, **not** a replacement for the actual frontend source tree.
- Verify existing project files and FastAPI schemas before making assumptions.
- Never invent data, API routes, timestamps, statistics, model choices, or successful verification states.
- Keep source attribution to [Loghub](https://github.com/logpai/loghub) visible on the homepage, datasets, and footer.
- Preserve backend-controlled settings; do not offer fake dropdowns for retrieval method, LLM, or Top-K.
- Do not introduce a Settings page or user authentication unless explicitly requested.
- Do not commit `.env`, raw logs, API keys, or PostgreSQL volumes.
