# Deployment

The same Docker Compose file runs every environment. Environment variables and one override file change what differs.

## Environments

| Environment | Where | Differences |
| --- | --- | --- |
| Development | Each developer's machine | Vite dev server with hot reload, Mailpit catches emails, ports published to localhost |
| CI | GitHub Actions | Neo4j and Keycloak started by Testcontainers inside the test run |
| Production | One virtual server (4 vCPU, 8 GB RAM), after v1 | Caddy with a real domain and TLS, SMTP relay, daily Neo4j dump, only ports 80 and 443 open |

## Production view

```mermaid
flowchart TB
    Internet([Internet]) -->|443| Caddy
    subgraph Server["Virtual server, Docker Compose"]
        Caddy[caddy]
        subgraph Front["network: edge"]
            Web[web<br/>static files]
            API[api]
            KC[keycloak]
        end
        subgraph Back["network: internal, not reachable from edge"]
            ML[ml]
            Neo[(neo4j)]
            PG[(postgres)]
        end
        Caddy --> Web
        Caddy --> API
        Caddy --> KC
        API --> ML
        API --> Neo
        KC --> PG
        V1[[volume: neo4j-data]] --- Neo
        V2[[volume: pg-data]] --- PG
        V3[[volume: models, read-only]] --- ML
        V4[[volume: backups]] --- Neo
    end
    KC -->|SMTP| Mail[Mail relay]
    API -->|HTTPS| VPIC[NHTSA vPIC]
```

## Services

| Service | Image | Published | Volumes | Health check |
| --- | --- | --- | --- | --- |
| caddy | `caddy:2` | 80, 443 | Caddyfile, certificates | |
| web | built from `frontend/` | through Caddy | | HTTP 200 on `/` |
| api | built from `backend/` | through Caddy at `/api` | | `GET /api/v1/health` |
| ml | built from `ml/` | internal only | `models` read-only | `GET /health` |
| neo4j | `neo4j:5-community` | internal only (7474 and 7687 locally in dev) | `neo4j-data`, `backups` | Cypher `RETURN 1` |
| keycloak | `quay.io/keycloak/keycloak` | through Caddy at `/auth` | realm export | `/health/ready` |
| postgres | `postgres` | internal only | `pg-data` | `pg_isready` |
| mailpit | `axllent/mailpit` | 8025 in dev only | | |

## Startup order

1. `neo4j` and `postgres` become healthy.
2. `keycloak` imports the realm file on first start, then becomes healthy.
3. `api` runs pending Cypher migrations, then starts serving.
4. `ml` loads the active model version named by the API, or the newest artifact on disk when the API is not up yet.
5. `web` and `caddy` start.

## Releases

A release is a Git tag. CI builds and pushes the images. On the server, `docker compose pull && docker compose up -d` deploys them; migrations run on API start. Rolling back means deploying the previous tag. Migrations are written to be additive, so the previous version keeps working with the newer schema.
