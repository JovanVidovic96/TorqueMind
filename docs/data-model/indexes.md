# Constraints and indexes

Schema changes are numbered Cypher migration files in `backend/migrations/`, applied in order at API start and recorded in a `__Migration` node. Every statement uses `IF NOT EXISTS`, so a migration can run again safely.

## V001: uniqueness constraints

A uniqueness constraint also creates a range index on the property.

```cypher
CREATE CONSTRAINT manufacturer_id IF NOT EXISTS FOR (n:Manufacturer) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT manufacturer_key IF NOT EXISTS FOR (n:Manufacturer) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT model_id IF NOT EXISTS FOR (n:Model) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT model_key IF NOT EXISTS FOR (n:Model) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT engine_id IF NOT EXISTS FOR (n:Engine) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT engine_key IF NOT EXISTS FOR (n:Engine) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT dtc_id IF NOT EXISTS FOR (n:DtcCode) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT dtc_code IF NOT EXISTS FOR (n:DtcCode) REQUIRE n.code IS UNIQUE;
CREATE CONSTRAINT symptom_id IF NOT EXISTS FOR (n:Symptom) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT symptom_key IF NOT EXISTS FOR (n:Symptom) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT cause_id IF NOT EXISTS FOR (n:Cause) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT cause_key IF NOT EXISTS FOR (n:Cause) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT component_id IF NOT EXISTS FOR (n:Component) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT component_key IF NOT EXISTS FOR (n:Component) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT solution_id IF NOT EXISTS FOR (n:Solution) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT solution_key IF NOT EXISTS FOR (n:Solution) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT user_id IF NOT EXISTS FOR (n:User) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT user_keycloak IF NOT EXISTS FOR (n:User) REQUIRE n.keycloakId IS UNIQUE;
CREATE CONSTRAINT vehicle_id IF NOT EXISTS FOR (n:Vehicle) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT vehicle_vin IF NOT EXISTS FOR (n:Vehicle) REQUIRE n.vin IS UNIQUE;
CREATE CONSTRAINT diagnosis_id IF NOT EXISTS FOR (n:Diagnosis) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT service_case_id IF NOT EXISTS FOR (n:ServiceCase) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT training_example_id IF NOT EXISTS FOR (n:TrainingExample) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT model_version_id IF NOT EXISTS FOR (n:ModelVersion) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT model_version_version IF NOT EXISTS FOR (n:ModelVersion) REQUIRE n.version IS UNIQUE;
```

Nodes without the property are not checked, so `vin` stays optional and `keycloakId` can be removed on account deletion.

## V002: range indexes

| Index | Used by |
| --- | --- |
| `Vehicle(plateNormalized)` | Q-14 plate search |
| `Diagnosis(createdAt)` | Q-24 history, Q-62 weekly counts |
| `Diagnosis(status)` | Q-62 confirmation rate |
| `ServiceCase(status)` | Q-21 filtering, Q-44 review queue |
| `ServiceCase(date)` | Q-60, Q-61 period filters |
| `Cause(system)` | Q-31 browse by system |
| `TrainingExample(normalizedText)` | Q-50 duplicate check |
| `ModelVersion(status)` | Q-22, Q-51 active version |
| `AuditEvent(at)` | Audit log listing |

```cypher
CREATE INDEX vehicle_plate IF NOT EXISTS FOR (n:Vehicle) ON (n.plateNormalized);
CREATE INDEX diagnosis_created IF NOT EXISTS FOR (n:Diagnosis) ON (n.createdAt);
CREATE INDEX diagnosis_status IF NOT EXISTS FOR (n:Diagnosis) ON (n.status);
CREATE INDEX service_case_status IF NOT EXISTS FOR (n:ServiceCase) ON (n.status);
CREATE INDEX service_case_date IF NOT EXISTS FOR (n:ServiceCase) ON (n.date);
CREATE INDEX cause_system IF NOT EXISTS FOR (n:Cause) ON (n.system);
CREATE INDEX training_text IF NOT EXISTS FOR (n:TrainingExample) ON (n.normalizedText);
CREATE INDEX model_version_status IF NOT EXISTS FOR (n:ModelVersion) ON (n.status);
CREATE INDEX audit_at IF NOT EXISTS FOR (n:AuditEvent) ON (n.at);
```

## V003: full-text index

One index over the texts users search in both languages. The `standard-folding` analyzer folds diacritics, so `kocnica` finds `kočnica`. Available analyzers are listed with `CALL db.index.fulltext.listAvailableAnalyzers()`; the choice is confirmed with Serbian test queries before the index is final.

```cypher
CREATE FULLTEXT INDEX kb_text IF NOT EXISTS
FOR (n:Symptom|Cause|Component|DtcCode)
ON EACH [n.nameEn, n.nameSr, n.titleEn, n.titleSr, n.descriptionEn, n.descriptionSr, n.code]
OPTIONS { indexConfig: { `fulltext.analyzer`: 'standard-folding' } };
```

## V004: vector index

Similar cases are found by cosine similarity between embeddings. The dimension must match the encoder of the active model family.

```cypher
CREATE VECTOR INDEX service_case_embedding IF NOT EXISTS
FOR (n:ServiceCase) ON (n.embedding)
OPTIONS { indexConfig: {
  `vector.dimensions`: 384,
  `vector.similarity_function`: 'cosine'
} };
```

Changing the encoder to one with another dimension needs a new index and re-embedding every case. That is a migration plus a backfill job, done only together with a new model family.

## Showing the effect of indexes

For the defense, each indexed query is run with `EXPLAIN` and `PROFILE` before and after its index exists, on a database with the demo data. The table is filled with real numbers in the Release phase.

| Query | Without the index | With the index | db hits before | db hits after |
| --- | --- | --- | --- | --- |
| Q-14 by VIN | `NodeByLabelScan` + `Filter` | `NodeUniqueIndexSeek` | | |
| Q-14 by plate | `NodeByLabelScan` + `Filter` | `NodeIndexSeek` | | |
| Q-24 own history sorted by date | `Sort` over all of the user's diagnoses | Traversal from the user, then `Sort` on a small set | | |
| Q-31 causes by system | `NodeByLabelScan` + `Filter` | `NodeIndexSeek` | | |
| Q-32 search `trza na leru` | Not possible without the index (`CONTAINS` scan, no diacritic folding) | Full-text index call | | |
| Q-21 similar cases | Cosine computed for every case | Vector index call (approximate nearest neighbours) | | |

Two query-shape lessons are documented with plans as well:

- `WHERE v.vin = $q OR v.plateNormalized = $q` cannot use both indexes in one seek. Q-14 is written as a `UNION` of two seeks instead.
- Starting traversals from an indexed, selective node (`Diagnosis {id}`, `DtcCode {code}`) instead of scanning a label keeps graph scoring fast as the data grows.
