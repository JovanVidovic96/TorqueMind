# Architecture

The architecture is documented along the arc42 template and drawn with C4 diagrams in Mermaid. Decisions that shaped it are recorded as ADRs.

| Page | arc42 section | Contents |
| --- | --- | --- |
| [Goals and constraints](goals-constraints.md) | 1, 2 | Quality goals, technical and organizational constraints |
| [System context](context.md) | 3 | TorqueMind, its users and the external systems (C4 level 1) |
| [Containers](containers.md) | 4, 5 | Solution strategy and the deployable parts (C4 level 2) |
| [Backend components](components.md) | 5 | Layers and modules inside the API and the ML service (C4 level 3) |
| [Runtime views](runtime.md) | 6 | Diagnosis pipeline, fallback, learning loop, model activation |
| [Deployment](deployment.md) | 7 | Docker Compose locally, single server in production |
| [Cross-cutting concepts](crosscutting.md) | 8 | Security, privacy, errors, logging, localization, transactions, auditing |
| [Quality scenarios](quality.md) | 10 | Measurable scenarios for the quality goals |
| [Decisions](decisions/index.md) | 9 | Architecture decision records |

Risks are tracked in the project specification and summarized in [Quality scenarios](quality.md#risks).

## At a glance

```mermaid
flowchart LR
    U([Users]) --> WEB[React web app]
    WEB -->|login| KC[Keycloak]
    WEB -->|REST + JWT| API[FastAPI backend]
    API --> NEO[(Neo4j)]
    API --> ML[ML service]
    API --> VPIC[NHTSA vPIC]
    KC --> PG[(PostgreSQL)]
```

The backend is the only component that reads or writes application data, calls the ML service or reaches the external VIN API.
