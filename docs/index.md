# TorqueMind

TorqueMind is a web application for diagnosing car faults. A user describes in their own words what the car is doing, optionally enters the OBD-II fault codes read from the car, and gets a ranked list of likely causes with the affected parts, recommended repairs, a cost range in RSD and the evidence behind each suggestion.

Three sources work together on every diagnosis:

| Source | What it contributes |
| --- | --- |
| Neural network | Reads the symptom text and codes and gives a probability for each known cause |
| Knowledge graph | Links manufacturers, models, engines, components, fault codes, symptoms, causes and solutions |
| Experience base | Real, confirmed repairs; shown as similar cases and used to train the next model version |

TorqueMind is a two-person project for the NoSQL Databases course at Singidunum University, defended in April 2027.

## Team

| Member | Main areas |
| --- | --- |
| Jovan Vidović | Neural network and ML service, authentication, diagnosis engine, graph schema, infrastructure, architecture |
| Vladimir | Garage and VIN, knowledge base management, experience base and statistics, app shell, user manual, test plan |

## How to read these docs

| If you want to know | Read |
| --- | --- |
| What the system must do | [Requirements](requirements/index.md) |
| How each user task works, step by step | [Use cases](use-cases/index.md) |
| How the system is built and why | [Architecture](architecture/index.md) |
| How data is stored in Neo4j | [Data model](data-model/index.md) |

## Conventions

- Requirement ids: `FR-xx` functional, `NFR-xx` non-functional, `BR-xx` business rules, `UC-xx` use cases.
- Every use case links to the requirements it implements and the business rules it enforces.
- Diagrams are written in Mermaid inside the Markdown files, so they are reviewed together with the text.
- Amounts are in Serbian dinars (RSD). Dates and times are stored in UTC and shown in the user's time zone.
