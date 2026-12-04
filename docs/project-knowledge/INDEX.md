# Project Knowledge Pack Index

This pack documents the repository as inspected in its current working-tree state. Source code is treated as authoritative when it conflicts with older planning or incident-analysis documents.

| Document | Contents |
|---|---|
| [01_project_overview.md](01_project_overview.md) | Goal, capabilities, users, and technology stack |
| [02_architecture.md](02_architecture.md) | Runtime topology, layers, stores, authentication, deployment status |
| [03_backend.md](03_backend.md) | Backend packages, models, services, repositories, startup decisions |
| [04_frontend.md](04_frontend.md) | SPA layout, routes, state, API communication, authentication |
| [05_rag_pipeline.md](05_rag_pipeline.md) | Upload-to-answer pipeline, retrieval chain, deletion flow |
| [06_api_reference.md](06_api_reference.md) | Hand-written, generated auth, and legacy endpoints |
| [07_configuration.md](07_configuration.md) | Environment variables, Docker services, ports, volumes, startup |
| [08_development_rules.md](08_development_rules.md) | Conventions evidenced by the codebase |
| [09_future_work.md](09_future_work.md) | Confirmed TODOs, likely improvements, technical debt |
| [10_ai_context.md](10_ai_context.md) | Compact, high-signal onboarding context for AI assistants |

## Recommended Reading Order

1. Start with `10_ai_context.md`.
2. Read `02_architecture.md` and `05_rag_pipeline.md` before changing system behavior.
3. Use `03_backend.md`, `04_frontend.md`, and `06_api_reference.md` while implementing a feature.
4. Consult `07_configuration.md` before running services or changing deployment settings.
