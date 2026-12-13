# Containers

## Solution strategy

| Problem | Approach |
| --- | --- |
| Faults are connections between codes, symptoms, causes, parts and engines | Store them as a graph in Neo4j and score causes by traversing it |
| Users describe symptoms in their own words | A multilingual sentence encoder and a small classifier trained by the team, served by a separate ML service |
| Experience should improve answers | Confirmed repairs are graph nodes with embeddings, found through a vector index and fed back into training after review |
| Identity and email flows are hard to build safely | Delegate them to Keycloak and validate its tokens in the backend |
| Two developers, little frontend experience | React with a ready component library, a single REST API and generated API docs |

## Container diagram

C4 level 2. Everything inside the boundary runs in Docker Compose.

```mermaid
flowchart TB
    User([User in a browser])

    subgraph TorqueMind["TorqueMind"]
        Proxy[Caddy<br/>reverse proxy, TLS, security headers]
        Web[Web app<br/>React, TypeScript, Mantine<br/>static files]
        API[Backend API<br/>Python, FastAPI<br/>business logic, diagnosis engine]
        MLS[ML service<br/>Python, FastAPI, PyTorch<br/>embeddings and predictions]
        Neo[(Neo4j 5 Community<br/>graph, full-text and vector indexes)]
        KC[Keycloak<br/>identity, login, roles, email flows]
        PG[(PostgreSQL<br/>Keycloak data only)]
    end

    Mail[Mail server]
    VPIC[NHTSA vPIC]

    User -->|HTTPS| Proxy
    Proxy -->|/| Web
    Proxy -->|/api| API
    Proxy -->|/auth| KC
    API -->|Bolt, Cypher| Neo
    API -->|HTTP, internal network| MLS
    API -->|admin REST, JWKS| KC
    API -->|HTTPS| VPIC
    KC --> PG
    KC -->|SMTP| Mail
```

## Containers

| Container | Technology | Responsibility | Talks to |
| --- | --- | --- | --- |
| Caddy | Caddy 2 | TLS termination, routing by path, security headers, compression | Web app, API, Keycloak |
| Web app | React 19, TypeScript, Vite, Mantine, TanStack Query, react-oidc-context | User interface in Serbian and English, OIDC login with PKCE | API, Keycloak (through the proxy) |
| Backend API | Python 3.12, FastAPI, Pydantic v2, neo4j driver, PyJWT, httpx | REST API, authorization, validation, diagnosis engine, VIN decoding, audit | Neo4j, ML service, Keycloak admin API, vPIC |
| ML service | Python 3.12, FastAPI, PyTorch, sentence-transformers | Loads the active model, returns embeddings and cause probabilities, loads a new version on request | Nothing; only called by the API |
| Neo4j | Neo4j 5 Community | All application data: catalog, knowledge base, users, vehicles, diagnoses, cases, training data, model versions | Nothing |
| Keycloak | Keycloak | Accounts, passwords, email verification, password reset, roles, tokens, brute-force protection | PostgreSQL, mail server |
| PostgreSQL | PostgreSQL | Keycloak's own storage | Nothing |

## Why this shape

- One backend owns all data rules, so the web app stays thin and every rule is tested once.
- The ML service is separate because PyTorch is large and slow to load, and the API must restart without reloading the model ([ADR-003](decisions/adr-003.md)).
- Keycloak keeps passwords out of the application entirely ([ADR-004](decisions/adr-004.md)).
- The training pipeline is not a container. It runs on a developer machine and registers results through the API ([UC-51](../use-cases/uc-51.md)).
