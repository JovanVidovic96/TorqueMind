# TorqueMind

Smart car diagnostics web app. A user describes symptoms in free text (Serbian or English), optionally enters OBD-II fault codes and picks a vehicle. TorqueMind returns up to five ranked likely causes with components, solutions, a cost range in RSD and the evidence behind each one.

The ranking blends three signals: a neural network trained by the team, a knowledge graph in Neo4j, and similar confirmed repairs found through a vector index.

Documentation: <https://jovanvidovic96.github.io/TorqueMind/>

## Repository layout

| Folder | Contents |
| --- | --- |
| `frontend/` | React web app |
| `backend/` | FastAPI backend, Cypher migrations and tests |
| `ml/` | ML service and training pipeline |
| `shared/` | Text normalization package used by the backend, the ML service and training |
| `infra/` | Docker Compose files and Keycloak configuration |
| `docs/` | Documentation site (MkDocs Material) |
| `gen/` | Generator for the use case pages |
| `tools/` | Project scripts |

## Getting started

You need Docker with Docker Compose.

```bash
cd infra
cp .env.example .env   # change the passwords before the first start
docker compose up -d --wait
```

| Service | Address |
| --- | --- |
| Neo4j Browser | <http://localhost:7474> (Bolt on port 7687) |
| Keycloak | <http://localhost:8080/auth> |
| Mailpit inbox | <http://localhost:8025> |

Passwords from `.env` apply only when the data volumes are first created. `docker compose down` stops the services and keeps the data; `docker compose down -v` also deletes it.
