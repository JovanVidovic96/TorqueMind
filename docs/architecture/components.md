# Backend components

C4 level 3 for the two Python containers. Both follow the same layering, so code written by one developer reads the same as code written by the other.

## Backend API

```mermaid
flowchart TB
    subgraph API["Backend API (FastAPI)"]
        R[Routers<br/>HTTP endpoints, request and response models]
        AU[Auth dependency<br/>JWT validation, role and ownership checks]
        S[Services<br/>use case logic, transactions, rules]
        DE[Diagnosis engine<br/>scoring and blending]
        RP[Repositories<br/>Cypher queries Q-xx]
        MC[ML client]
        VC[VIN client and WMI table]
        KA[Keycloak admin client]
        AD[Audit writer]
        CF[Settings]
    end
    R --> AU
    R --> S
    S --> DE
    S --> RP
    S --> VC
    S --> KA
    S --> AD
    DE --> MC
    DE --> RP
    RP --> NEO[(Neo4j)]
    MC --> MLS[ML service]
    VC --> VPIC[NHTSA vPIC]
    KA --> KC[Keycloak]
    AD --> NEO
```

| Component | Responsibility | Spring equivalent |
| --- | --- | --- |
| Routers | One module per area (`me`, `admin_users`, `vehicles`, `catalog`, `diagnoses`, `kb`, `admin_kb`, `service_cases`, `review`, `training`, `model_versions`, `stats`). Declare paths, status codes and Pydantic models. No logic. | `@RestController` |
| Auth dependency | Reads the bearer token, verifies signature with Keycloak's cached public keys, checks issuer, audience and expiry, exposes `current_user` and `require_role(...)`. | Spring Security filter chain |
| Services | Implement the use cases. Open one Neo4j transaction per use case, enforce business rules, call clients. | `@Service` with `@Transactional` |
| Diagnosis engine | Normalizes input, calls the ML client, combines network, graph and case scores ([ADR-007](decisions/adr-007.md)). Pure functions where possible, so it is unit-tested without a database. | Domain service |
| Repositories | One module per aggregate. Hold the Cypher from the [query catalog](../data-model/queries.md) as constants and map records to Pydantic models. Always use parameters. | `@Repository` |
| ML client | `httpx` client with a 3-second timeout and a circuit breaker: after 3 failures it stops calling for 30 seconds. | Feign client with a circuit breaker |
| VIN client | WMI table, model-year decoding, and the vPIC call with a timeout. | Adapter |
| Keycloak admin client | Service-account client for user and role management and account deletion. | Adapter |
| Audit writer | Appends `AuditEvent` records: actor, action, target, before, after, time. | Application event listener |
| Settings | `pydantic-settings` class read from environment variables. | `@ConfigurationProperties` |

### Folder layout

```text
backend/
  app/
    main.py            # app factory, routers, middleware, startup checks
    settings.py
    auth/              # token validation, current_user, require_role
    routers/
    services/
    diagnosis/         # engine, normalization, transliteration, scoring
    repositories/      # Cypher constants and mapping
    clients/           # ml.py, vin.py, keycloak_admin.py
    models/            # Pydantic request and response models
    db/                # driver, transactions, migrations runner
    audit.py
  migrations/          # V001__constraints.cypher, V002__indexes.cypher, ...
  tests/               # unit, repository and API tests
```

## ML service

```mermaid
flowchart LR
    subgraph MLS["ML service (FastAPI)"]
        EP[Endpoints<br/>predict, embed, model, load, health]
        PR[Preprocessor<br/>same normalization as the backend]
        EN[Encoder<br/>pretrained multilingual sentence model]
        CL[Classifier<br/>team-trained network]
        RG[Model registry<br/>loads artifacts, holds the active version]
    end
    EP --> PR --> EN --> CL
    EP --> RG
    RG --> FS[(Model artifacts<br/>mounted volume)]
```

| Endpoint | Input | Output |
| --- | --- | --- |
| `POST /predict` | text, codes, engine family | probability per cause key, embedding, model version |
| `POST /embed` | text | embedding |
| `GET /model` | | active version, label map size, metrics |
| `POST /admin/load` | version | loads it, runs the smoke test, swaps atomically |
| `GET /health` | | status and loaded version |

The normalization code is one shared Python package used by the backend, the ML service and the training script, so training and serving see the same text.

## Training pipeline

Not deployed. Lives in `ml/` and runs on a developer machine.

| Step | Command | Output |
| --- | --- | --- |
| Export | `tm-train export` | Dataset snapshot and its hash, via `GET /api/v1/admin/ml/dataset` |
| Fit | `tm-train fit --config ...` | Baseline and network, evaluation report, MLflow run, artifact |
| Register | `tm-train register` | `ModelVersion` with status `candidate`, via the API |

The script authenticates with a Keycloak service account that has only the permissions needed for these two endpoints.
