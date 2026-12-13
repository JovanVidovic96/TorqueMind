# Query catalog

Every Cypher statement the API runs is listed here with an id. Repositories hold the same text as constants, so the code and this page can be compared line by line. All values are parameters (`$name`); no query is built by string concatenation, except a label chosen from a fixed whitelist where marked.

| Area | Queries |
| --- | --- |
| Users | Q-01 to Q-05 |
| Garage | Q-10 to Q-14 |
| Diagnosis | Q-20 to Q-26 |
| Knowledge base and experience | Q-30 to Q-34 |
| Administration of knowledge | Q-40 to Q-44 |
| Machine learning | Q-50 to Q-52 |
| Statistics | Q-60 to Q-62 |

## Users

### Q-01 Merge user on login

Used by UC-03. Creates the `User` node on the first login and refreshes it on every login.

```cypher
MERGE (u:User {keycloakId: $sub})
ON CREATE SET u.id = $newId, u.createdAt = datetime(), u.language = $locale
SET u.displayName = $displayName, u.lastLoginAt = datetime(), u.updatedAt = datetime()
RETURN u {.id, .displayName, .language, .disclaimerVersion} AS user
```

### Q-02 Anonymize user

Used by UC-06. Closes ownership, clears plates and removes personal properties in one transaction.

```cypher
MATCH (u:User {id: $userId})
OPTIONAL MATCH (u)-[o:OWNS]->(v:Vehicle)
WHERE o.until IS NULL
SET o.until = datetime(), v.plate = null, v.plateNormalized = null
WITH DISTINCT u
SET u.deletedAt = datetime(), u.updatedAt = datetime()
REMOVE u.keycloakId, u.displayName, u.lastLoginAt, u.disclaimerVersion, u.disclaimerAcceptedAt
RETURN u.id
```

### Q-03 Counts per user

Used by UC-07 to enrich the Keycloak user list. Aggregation with `COUNT` subqueries.

```cypher
UNWIND $keycloakIds AS kid
OPTIONAL MATCH (u:User {keycloakId: kid})
RETURN kid,
       COUNT { (u)-[o:OWNS]->(:Vehicle) WHERE o.until IS NULL } AS vehicles,
       COUNT { (u)-[:REQUESTED]->(:Diagnosis) } AS diagnoses
```

### Q-04 Update profile

Used by UC-05.

```cypher
MATCH (u:User {keycloakId: $sub})
SET u.displayName = $displayName, u.language = $language, u.updatedAt = datetime()
RETURN u {.id, .displayName, .language}
```

### Q-05 Store disclaimer acceptance

Used by UC-61. Returns nothing when the version is outdated, which the API turns into 409.

```cypher
MATCH (s:Settings) WHERE s.disclaimerVersion = $version
MATCH (u:User {keycloakId: $sub})
SET u.disclaimerVersion = $version, u.disclaimerAcceptedAt = datetime()
RETURN u.disclaimerVersion
```

## Garage

### Q-10 Create vehicle with ownership

Used by UC-10, UC-11 and UC-14. The `MATCH` only succeeds if the engine was offered in that model in that year, so an empty result means 422. Mechanics creating an ownerless vehicle use the same query without the `OWNS` line.

```cypher
MATCH (u:User {id: $userId})
MATCH (m:Model {id: $modelId})-[h:HAS_ENGINE]->(e:Engine {id: $engineId})
WHERE NOT m.archived AND NOT e.archived
  AND h.yearFrom <= $year AND coalesce(h.yearTo, 9999) >= $year
CREATE (v:Vehicle {id: $id, vin: $vin, plate: $plate, plateNormalized: $plateNormalized,
                   year: $year, mileageKm: $mileageKm, nickname: $nickname,
                   createdAt: datetime(), updatedAt: datetime()})
CREATE (v)-[:IS_MODEL]->(m), (v)-[:POWERED_BY]->(e)
CREATE (u)-[:OWNS {since: datetime()}]->(v)
RETURN v.id
```

### Q-11 Catalog choices

Used by UC-10 and UC-11. Two statements: models for a manufacturer and year, then engines for a model and year.

```cypher
MATCH (:Manufacturer {id: $manufacturerId})-[:MAKES]->(m:Model)
WHERE NOT m.archived AND m.yearFrom <= $year AND coalesce(m.yearTo, 9999) >= $year
RETURN m {.id, .name, .generation, .yearFrom, .yearTo} AS model
ORDER BY m.name, m.generation
```

```cypher
MATCH (:Model {id: $modelId})-[h:HAS_ENGINE]->(e:Engine)
WHERE NOT e.archived AND h.yearFrom <= $year AND coalesce(h.yearTo, 9999) >= $year
RETURN e {.id, .code, .family, .fuel, .displacementCc, .powerKw} AS engine
ORDER BY e.fuel, e.powerKw
```

### Q-12 Update vehicle or close ownership

Used by UC-12. The update returns nothing when the user is not the current owner (404) or the mileage is too low (422, checked first in the service with the same `lastMileage` expression).

```cypher
MATCH (u:User {id: $userId})-[o:OWNS]->(v:Vehicle {id: $vehicleId})
WHERE o.until IS NULL
WITH v, COLLECT { MATCH (sc:ServiceCase)-[:ON_VEHICLE]->(v) RETURN sc.mileageKm } AS mileages
WITH v, reduce(m = 0, x IN mileages | CASE WHEN x > m THEN x ELSE m END) AS lastMileage
WHERE $mileageKm IS NULL OR $mileageKm >= lastMileage
SET v.plate = $plate, v.plateNormalized = $plateNormalized,
    v.mileageKm = coalesce($mileageKm, v.mileageKm), v.nickname = $nickname, v.updatedAt = datetime()
RETURN v.id
```

```cypher
MATCH (u:User {id: $userId})-[o:OWNS]->(v:Vehicle {id: $vehicleId})
WHERE o.until IS NULL
SET o.until = datetime(), v.plate = null, v.plateNormalized = null
RETURN v.id
```

### Q-13 Vehicle history

Used by UC-13. A `UNION` inside a subquery merges diagnoses and service cases into one timeline. `$seeAll` is true for mechanics and admins.

```cypher
MATCH (v:Vehicle {id: $vehicleId})
CALL {
  WITH v
  MATCH (owner:User)-[:REQUESTED]->(d:Diagnosis)-[:FOR_VEHICLE]->(v)
  WHERE $seeAll OR owner.id = $userId
  OPTIONAL MATCH (d)-[:SUGGESTED {rank: 1}]->(top:Cause)
  RETURN 'diagnosis' AS type, d.id AS id, d.createdAt AS at,
         top.titleEn AS titleEn, top.titleSr AS titleSr, d.status AS status
  UNION
  WITH v
  MATCH (sc:ServiceCase)-[:ON_VEHICLE]->(v)
  WHERE sc.status <> 'superseded'
  OPTIONAL MATCH (sc)-[:CONFIRMED_CAUSE]->(c:Cause)
  RETURN 'service' AS type, sc.id AS id, datetime(sc.date) AS at,
         c.titleEn AS titleEn, c.titleSr AS titleSr, sc.status AS status
}
WITH type, id, at, titleEn, titleSr, status
WHERE $type IS NULL OR type = $type
RETURN type, id, at, titleEn, titleSr, status
ORDER BY at DESC
SKIP $skip LIMIT $limit
```

### Q-14 Find vehicle by VIN or plate

Used by UC-11 and UC-14. Written as a `UNION` of two index seeks; an `OR` in one `WHERE` would fall back to a label scan.

```cypher
CALL {
  MATCH (v:Vehicle {vin: $q}) RETURN v
  UNION
  MATCH (v:Vehicle {plateNormalized: $q}) RETURN v
}
OPTIONAL MATCH (v)-[:IS_MODEL]->(m:Model)<-[:MAKES]-(mf:Manufacturer)
OPTIONAL MATCH (v)-[:POWERED_BY]->(e:Engine)
RETURN v {.id, .vin, .plate, .year, .mileageKm} AS vehicle,
       mf.name AS manufacturer, m.name + ' ' + m.generation AS model, e.code AS engine,
       EXISTS { (:User)-[o:OWNS]->(v) WHERE o.until IS NULL } AS hasOwner,
       COLLECT { MATCH (sc:ServiceCase)-[:ON_VEHICLE]->(v) RETURN sc.date ORDER BY sc.date DESC LIMIT 1 }[0] AS lastService
```

## Diagnosis

### Q-20 Graph score per cause

Used by UC-20. One traversal collects, per active cause, the probabilities from the entered codes and the engine's tendency. The API turns them into `graph(c)` ([runtime view](../architecture/runtime.md#diagnosis-pipeline)).

```cypher
MATCH (c:Cause)
WHERE NOT c.archived
OPTIONAL MATCH (d:DtcCode)-[i:INDICATES]->(c)
WHERE d.code IN $codes
WITH c, sum(coalesce(i.probability, 0.0)) AS codeScore
OPTIONAL MATCH (:Engine {id: $engineId})-[p:PRONE_TO]->(c)
WITH c, codeScore,
     CASE p.frequency WHEN 'common' THEN 1.0 WHEN 'occasional' THEN 0.5 WHEN 'rare' THEN 0.2 ELSE 0.0 END AS engineScore
WHERE codeScore > 0 OR engineScore > 0
RETURN c.id AS causeId, c.key AS causeKey, codeScore, engineScore
```

### Q-21 Similar confirmed cases

Used by UC-20 (k = 20) and UC-22 (k = 5). Vector index call, then filtering and enrichment.

```cypher
CALL db.index.vector.queryNodes('service_case_embedding', $k, $embedding)
YIELD node AS sc, score
WHERE score >= $minScore AND sc.status IN ['pending', 'approved']
MATCH (sc)-[:CONFIRMED_CAUSE]->(c:Cause)
WHERE NOT c.archived
OPTIONAL MATCH (sc)-[:ON_VEHICLE]->(v:Vehicle)
OPTIONAL MATCH (v)-[:IS_MODEL]->(m:Model)
OPTIONAL MATCH (v)-[:POWERED_BY]->(e:Engine)
RETURN sc.id AS caseId, c.id AS causeId, c.key AS causeKey, score,
       e.family = $engineFamily AS sameEngine,
       m.name + ' ' + m.generation AS model, e.code AS engine, v.year AS year,
       (sc.mileageKm / 10000) * 10000 AS mileageBand, sc.costRsd AS costRsd,
       [(sc)-[r:REPLACED]->(p:Component) | {nameEn: p.nameEn, nameSr: p.nameSr, qty: r.qty}] AS parts
ORDER BY sameEngine DESC, score DESC
```

### Q-22 Store diagnosis

Used by UC-20. One transaction; unit subqueries write the lists.

```cypher
MATCH (u:User {id: $userId})
CREATE (d:Diagnosis {id: $id, text: $text, language: $language, unknownCodes: $unknownCodes,
                     embedding: $embedding, confidence: $confidence,
                     lowConfidence: $lowConfidence, limited: $limited,
                     status: 'open', createdAt: datetime()})
CREATE (u)-[:REQUESTED]->(d)
WITH d
CALL { WITH d
  MATCH (v:Vehicle {id: $vehicleId})
  CREATE (d)-[:FOR_VEHICLE]->(v) }
CALL { WITH d
  UNWIND $codes AS code
  MATCH (c:DtcCode {code: code})
  CREATE (d)-[:ENTERED_CODE]->(c) }
CALL { WITH d
  UNWIND $suggestions AS s
  MATCH (c:Cause {id: s.causeId})
  CREATE (d)-[:SUGGESTED {rank: s.rank, score: s.score, networkScore: s.networkScore,
                          graphScore: s.graphScore, caseScore: s.caseScore}]->(c) }
CALL { WITH d
  MATCH (m:ModelVersion {version: $modelVersion})
  CREATE (d)-[:PRODUCED_BY]->(m) }
RETURN d.id
```

### Q-23 Diagnosis detail

Used by UC-21. For each suggested cause: components, ordered solutions, cost range and evidence.

```cypher
MATCH (d:Diagnosis {id: $id})-[s:SUGGESTED]->(c:Cause)
WITH d, s, c,
     COLLECT { MATCH (c)-[:AFFECTS]->(p:Component) RETURN p {.id, .nameEn, .nameSr} } AS components,
     COLLECT { MATCH (c)-[f:FIXED_BY]->(sol:Solution) WHERE NOT sol.archived
               RETURN sol {.id, .titleEn, .titleSr, .stepsEn, .stepsSr, .difficulty,
                           .costMinRsd, .costMaxRsd, .timeHours, priority: f.priority}
               ORDER BY f.priority } AS solutions,
     COLLECT { MATCH (d)-[:ENTERED_CODE]->(code:DtcCode)-[:INDICATES]->(c) RETURN code.code } AS supportingCodes,
     EXISTS { (d)-[:FOR_VEHICLE]->(:Vehicle)-[:POWERED_BY]->(:Engine)-[:PRONE_TO]->(c) } AS engineProne,
     COUNT { (sc:ServiceCase)-[:CONFIRMED_CAUSE]->(c) WHERE sc.status IN ['pending', 'approved'] } AS confirmedCases
RETURN s.rank AS rank, s.score AS score, c {.id, .key, .titleEn, .titleSr, .descriptionEn, .descriptionSr} AS cause,
       components, solutions,
       reduce(lo = null, x IN solutions | CASE WHEN lo IS NULL OR x.costMinRsd < lo THEN x.costMinRsd ELSE lo END) AS costMinRsd,
       reduce(hi = 0, x IN solutions | CASE WHEN x.costMaxRsd > hi THEN x.costMaxRsd ELSE hi END) AS costMaxRsd,
       supportingCodes, engineProne, confirmedCases
ORDER BY rank
```

### Q-24 Own diagnoses

Used by UC-23.

```cypher
MATCH (u:User {id: $userId})-[:REQUESTED]->(d:Diagnosis)
WHERE $status IS NULL OR d.status = $status
OPTIONAL MATCH (d)-[:FOR_VEHICLE]->(v:Vehicle)
WITH d, v
WHERE $vehicleId IS NULL OR v.id = $vehicleId
OPTIONAL MATCH (d)-[:SUGGESTED {rank: 1}]->(top:Cause)
RETURN d.id AS id, d.createdAt AS createdAt, left(d.text, 80) AS excerpt, d.status AS status,
       v {.id, .nickname, .plate} AS vehicle, top {.titleEn, .titleSr} AS topCause
ORDER BY d.createdAt DESC
SKIP $skip LIMIT $limit
```

### Q-25 Confirm cause

Used by UC-24. Creates the service case, marks the diagnosis confirmed and supersedes an owner's earlier confirmation when a mechanic confirms.

```cypher
MATCH (d:Diagnosis {id: $diagnosisId})
MATCH (u:User {id: $userId})
OPTIONAL MATCH (c:Cause {id: $causeId})
OPTIONAL MATCH (d)-[s:SUGGESTED]->(c)
OPTIONAL MATCH (d)-[:FOR_VEHICLE]->(v:Vehicle)
CREATE (sc:ServiceCase {id: $caseId, source: $source,
                        status: CASE WHEN c IS NULL THEN 'needs-expert' ELSE 'pending' END,
                        date: date($date), mileageKm: $mileageKm, costRsd: $costRsd, note: $note,
                        unlistedCause: $unlistedCause, embedding: d.embedding,
                        confirmedRank: s.rank, createdAt: datetime()})
CREATE (sc)-[:RESOLVES]->(d), (sc)-[:RECORDED_BY]->(u)
FOREACH (_ IN CASE WHEN c IS NULL THEN [] ELSE [1] END | CREATE (sc)-[:CONFIRMED_CAUSE]->(c))
FOREACH (_ IN CASE WHEN v IS NULL THEN [] ELSE [1] END | CREATE (sc)-[:ON_VEHICLE]->(v))
SET d.status = 'confirmed'
WITH sc, d
OPTIONAL MATCH (old:ServiceCase {source: 'owner'})-[:RESOLVES]->(d)
WHERE old <> sc AND $source = 'mechanic' AND old.status <> 'superseded'
SET old.status = 'superseded'
RETURN sc.id
```

### Q-26 Symptoms to check

Used by UC-21 for low-confidence results. The API removes symptoms already mentioned in the text and keeps five.

```cypher
MATCH (:Diagnosis {id: $id})-[s:SUGGESTED]->(c:Cause)
WHERE s.rank <= 3
MATCH (c)-[w:SHOWS]->(sy:Symptom)
WHERE NOT sy.archived
WITH sy, max(w.weight) AS weight
RETURN sy {.id, .key, .nameEn, .nameSr} AS symptom, weight
ORDER BY weight DESC
LIMIT 10
```

## Knowledge base and experience

### Q-30 Code lookup

Used by UC-25.

```cypher
MATCH (d:DtcCode {code: $code})
WHERE NOT d.archived OR $includeArchived
RETURN d {.code, .descriptionEn, .descriptionSr, .severity, .system, .generic} AS code,
       COLLECT { MATCH (d)-[i:INDICATES]->(c:Cause) WHERE NOT c.archived
                 RETURN c {.id, .titleEn, .titleSr, probability: i.probability,
                           components: COLLECT { MATCH (c)-[:AFFECTS]->(p:Component) RETURN p.nameEn }}
                 ORDER BY i.probability DESC } AS causes,
       COLLECT { MATCH (d)-[:INDICATES]->(:Cause)-[:SHOWS]->(sy:Symptom) WHERE NOT sy.archived
                 RETURN DISTINCT sy {.id, .nameEn, .nameSr} } AS symptoms
```

### Q-31 Causes by system

Used by UC-26.

```cypher
MATCH (c:Cause {system: $system})
WHERE NOT c.archived
RETURN c {.id, .key, .titleEn, .titleSr} AS cause,
       COLLECT { MATCH (c)-[:AFFECTS]->(p:Component) RETURN p.nameEn } AS components,
       COUNT { (:DtcCode)-[:INDICATES]->(c) } AS codes,
       COUNT { (:ServiceCase {status: 'approved'})-[:CONFIRMED_CAUSE]->(c) } AS confirmedCases
ORDER BY c.titleEn
```

### Q-32 Full-text search

Used by UC-26. The API escapes Lucene special characters and adds `~` to each word for small typos.

```cypher
CALL db.index.fulltext.queryNodes('kb_text', $query)
YIELD node, score
WHERE NOT coalesce(node.archived, false)
RETURN labels(node)[0] AS type, node.id AS id,
       coalesce(node.titleEn, node.nameEn, node.code) AS labelEn,
       coalesce(node.titleSr, node.nameSr, node.code) AS labelSr,
       score
ORDER BY score DESC
LIMIT 20
```

### Q-33 Create service case

Used by UC-30. Parts and read codes are written in unit subqueries; the vehicle mileage only moves up.

```cypher
MATCH (v:Vehicle {id: $vehicleId})
MATCH (u:User {id: $userId})
OPTIONAL MATCH (c:Cause {id: $causeId})
CREATE (sc:ServiceCase {id: $id, source: 'mechanic',
                        status: CASE WHEN c IS NULL THEN 'needs-expert' ELSE 'pending' END,
                        date: date($date), mileageKm: $mileageKm, reportedSymptoms: $reportedSymptoms,
                        unlistedCause: $unlistedCause, laborRsd: $laborRsd, costRsd: $costRsd,
                        note: $note, embedding: $embedding, embeddingPending: $embeddingPending,
                        createdAt: datetime()})
CREATE (sc)-[:ON_VEHICLE]->(v), (sc)-[:RECORDED_BY]->(u)
FOREACH (_ IN CASE WHEN c IS NULL THEN [] ELSE [1] END | CREATE (sc)-[:CONFIRMED_CAUSE]->(c))
SET v.mileageKm = CASE WHEN v.mileageKm IS NULL OR $mileageKm > v.mileageKm THEN $mileageKm ELSE v.mileageKm END
WITH sc
CALL { WITH sc
  UNWIND $parts AS part
  MATCH (p:Component {id: part.componentId})
  CREATE (sc)-[:REPLACED {partNumber: part.partNumber, brand: part.brand,
                          qty: part.qty, priceRsd: part.priceRsd}]->(p) }
CALL { WITH sc
  UNWIND $codes AS code
  MATCH (d:DtcCode {code: code})
  CREATE (sc)-[:READ_CODE]->(d) }
CALL { WITH sc
  MATCH (d:Diagnosis {id: $diagnosisId})
  CREATE (sc)-[:RESOLVES]->(d)
  SET d.status = 'confirmed'
  WITH d
  MATCH (old:ServiceCase {source: 'owner'})-[:RESOLVES]->(d)
  WHERE old.status <> 'superseded'
  SET old.status = 'superseded' }
RETURN sc.id
```

### Q-34 Connection between two knowledge items

Used by UC-26 to show how a code reaches a component. A variable-length shortest path over knowledge relationships only.

```cypher
MATCH (a:DtcCode {code: $code}), (b:Component {key: $componentKey})
MATCH p = shortestPath((a)-[:INDICATES|AFFECTS|SHOWS|FIXED_BY*..4]-(b))
RETURN [n IN nodes(p) | {type: labels(n)[0], id: n.id,
                         label: coalesce(n.code, n.titleEn, n.nameEn)}] AS path,
       [r IN relationships(p) | type(r)] AS via
```

## Administration of knowledge

### Q-40 Catalog upsert and archive

Used by UC-40. Shown for a model; manufacturers and engines follow the same pattern.

```cypher
MATCH (mf:Manufacturer {id: $manufacturerId})
MERGE (m:Model {id: $id})
ON CREATE SET m.createdAt = datetime(), m.archived = false
SET m.key = $key, m.name = $name, m.generation = $generation,
    m.yearFrom = $yearFrom, m.yearTo = $yearTo, m.bodyType = $bodyType, m.updatedAt = datetime()
MERGE (mf)-[:MAKES]->(m)
RETURN m.id
```

Archiving first counts references, then deletes or archives. The label comes from a whitelist in the service.

```cypher
MATCH (e:Engine {id: $id})
RETURN COUNT { (:Vehicle)-[:POWERED_BY]->(e) } AS references
```

```cypher
MATCH (e:Engine {id: $id})
SET e.archived = true, e.updatedAt = datetime()
```

### Q-41 Code upsert and import

Used by UC-41. The same statement serves a single save (one row) and an import (many rows).

```cypher
UNWIND $rows AS row
MERGE (d:DtcCode {code: row.code})
ON CREATE SET d.id = row.id, d.createdAt = datetime(), d.archived = false
SET d.descriptionEn = row.descriptionEn, d.descriptionSr = row.descriptionSr,
    d.severity = row.severity, d.system = row.system, d.generic = row.generic,
    d.updatedAt = datetime()
RETURN count(d) AS saved
```

### Q-42 Knowledge item upsert

Used by UC-42. Shown for a cause; a new cause starts outside the model.

```cypher
MERGE (c:Cause {id: $id})
ON CREATE SET c.createdAt = datetime(), c.archived = false, c.notInModel = true
SET c.key = $key, c.titleEn = $titleEn, c.titleSr = $titleSr,
    c.descriptionEn = $descriptionEn, c.descriptionSr = $descriptionSr,
    c.system = $system, c.updatedAt = datetime()
RETURN c.id, c.notInModel
```

### Q-43 Merge link with probability check

Used by UC-43. Writing `linksUpdatedAt` first takes a write lock on the code, so two experts editing the same code are serialized. An empty result means the sum would exceed 1 (BR-06).

```cypher
MATCH (d:DtcCode {id: $fromId}), (c:Cause {id: $toId})
WHERE NOT d.archived AND NOT c.archived
SET d.linksUpdatedAt = datetime()
WITH d, c
OPTIONAL MATCH (d)-[other:INDICATES]->(x:Cause)
WHERE x <> c
WITH d, c, sum(coalesce(other.probability, 0.0)) AS otherSum
WHERE otherSum + $probability <= 1.0
MERGE (d)-[i:INDICATES]->(c)
SET i.probability = $probability, i.updatedAt = datetime(), i.updatedBy = $userId
RETURN i.probability AS probability, otherSum + $probability AS total
```

Other link types use the same `MERGE` and `SET` shape without the sum check.

### Q-44 Review queue and decision

Used by UC-44. The queue:

```cypher
MATCH (sc:ServiceCase)
WHERE sc.status IN ['pending', 'needs-expert']
OPTIONAL MATCH (sc)-[:CONFIRMED_CAUSE]->(c:Cause)
OPTIONAL MATCH (sc)-[:RESOLVES]->(d:Diagnosis)
OPTIONAL MATCH (sc)-[:ON_VEHICLE]->(:Vehicle)-[:POWERED_BY]->(e:Engine)
RETURN sc.id AS id, sc.status AS status, sc.source AS source,
       coalesce(d.text, sc.reportedSymptoms) AS text,
       COLLECT { MATCH (sc)-[:READ_CODE]->(x:DtcCode) RETURN x.code } +
       COLLECT { MATCH (d)-[:ENTERED_CODE]->(y:DtcCode) RETURN y.code } AS codes,
       e.family AS engineFamily, c {.id, .titleEn} AS cause, sc.unlistedCause AS unlistedCause,
       sc.confirmedRank AS rank
ORDER BY sc.createdAt
LIMIT 20
```

Approval; an empty result means another expert already reviewed it (409):

```cypher
MATCH (sc:ServiceCase {id: $caseId})-[:CONFIRMED_CAUSE]->(c:Cause)
WHERE sc.status = 'pending'
SET sc.status = 'approved', sc.reviewedAt = datetime(), sc.reviewedBy = $expertId
CREATE (t:TrainingExample {id: $exampleId, text: $text, normalizedText: $normalizedText,
                           codes: $codes, engineFamily: $engineFamily,
                           source: 'app', status: 'approved', createdAt: datetime()})
CREATE (t)-[:LABELED_AS]->(c), (t)-[:DERIVED_FROM]->(sc)
RETURN t.id
```

## Machine learning

### Q-50 Training examples

Used by UC-50 and UC-51. Counts per cause:

```cypher
MATCH (c:Cause)
WHERE NOT c.archived
RETURN c.key AS cause, c.titleEn AS title,
       COUNT { (t:TrainingExample {status: 'approved'})-[:LABELED_AS]->(c) } AS examples
ORDER BY examples ASC
```

Dataset export for training:

```cypher
MATCH (t:TrainingExample {status: 'approved'})-[:LABELED_AS]->(c:Cause)
WHERE NOT c.archived
RETURN t.id AS id, t.text AS text, t.codes AS codes, t.engineFamily AS engineFamily,
       t.source AS source, c.key AS label
ORDER BY t.id
```

### Q-51 Model versions

Used by UC-51 and UC-52. Registration:

```cypher
CREATE (m:ModelVersion {id: $id, version: $version, status: 'candidate',
                        top1: $top1, top3: $top3, macroF1: $macroF1, baselineTop3: $baselineTop3,
                        labels: $labels, weights: $weights, dataHash: $dataHash, seed: $seed,
                        encoder: $encoder, artifactUri: $artifactUri, createdAt: datetime()})
RETURN m.id
```

Activation, in one transaction after the ML service confirms the load:

```cypher
MATCH (new:ModelVersion {id: $id})
OPTIONAL MATCH (old:ModelVersion {status: 'active'})
WHERE old <> new
SET old.status = 'retired', old.retiredAt = datetime()
WITH new
SET new.status = 'active', new.activatedAt = datetime(), new.activatedBy = $adminId,
    new.overrideReason = $reason
WITH new
MATCH (c:Cause)
SET c.notInModel = NOT c.key IN new.labels
RETURN new.version
```

### Q-52 Model performance

Used by UC-53. Offline metrics next to live ones from confirmations.

```cypher
MATCH (m:ModelVersion)
OPTIONAL MATCH (m)<-[:PRODUCED_BY]-(:Diagnosis)<-[:RESOLVES]-(sc:ServiceCase)
WHERE sc.status <> 'superseded' AND sc.confirmedRank IS NOT NULL
WITH m, count(sc) AS confirmations, count(CASE WHEN sc.confirmedRank <= 3 THEN 1 END) AS inTop3
RETURN m.version AS version, m.status AS status, m.top1 AS top1, m.top3 AS top3, m.macroF1 AS macroF1,
       confirmations,
       CASE WHEN confirmations >= 20 THEN toFloat(inTop3) / confirmations END AS liveTop3
ORDER BY m.createdAt
```

## Statistics

### Q-60 Most frequent causes per model and engine

Used by UC-60. Groups under three cases are dropped.

```cypher
MATCH (sc:ServiceCase)-[:CONFIRMED_CAUSE]->(c:Cause)
WHERE sc.status IN ['pending', 'approved'] AND sc.date >= date($from) AND sc.date < date($to)
MATCH (sc)-[:ON_VEHICLE]->(v:Vehicle)-[:IS_MODEL]->(m:Model)<-[:MAKES]-(mf:Manufacturer)
MATCH (v)-[:POWERED_BY]->(e:Engine)
WHERE ($modelId IS NULL OR m.id = $modelId) AND ($engineId IS NULL OR e.id = $engineId)
WITH mf.name AS manufacturer, m.name + ' ' + m.generation AS model, e.code AS engine,
     c.titleEn AS causeEn, c.titleSr AS causeSr, count(sc) AS cases
WHERE cases >= 3
RETURN manufacturer, model, engine, causeEn, causeSr, cases
ORDER BY model, cases DESC
```

### Q-61 Repair cost per cause

```cypher
MATCH (sc:ServiceCase)-[:CONFIRMED_CAUSE]->(c:Cause)
WHERE sc.costRsd IS NOT NULL AND sc.status IN ['pending', 'approved']
  AND sc.date >= date($from) AND sc.date < date($to)
WITH c, count(sc) AS cases, avg(sc.costRsd) AS averageRsd, percentileCont(sc.costRsd, 0.5) AS medianRsd,
     min(sc.costRsd) AS minRsd, max(sc.costRsd) AS maxRsd
WHERE cases >= 3
RETURN c.titleEn AS causeEn, c.titleSr AS causeSr, cases,
       round(averageRsd) AS averageRsd, round(medianRsd) AS medianRsd, minRsd, maxRsd
ORDER BY cases DESC
```

### Q-62 Weekly diagnoses and confirmation rate

```cypher
MATCH (d:Diagnosis)
WHERE d.createdAt >= datetime($from) AND d.createdAt < datetime($to)
WITH date.truncate('week', d.createdAt) AS week, d
WITH week, count(d) AS diagnoses, count(CASE WHEN d.status = 'confirmed' THEN 1 END) AS confirmed
RETURN week, diagnoses, confirmed, round(100.0 * confirmed / diagnoses, 1) AS confirmationRatePct
ORDER BY week
```

```cypher
MATCH (sc:ServiceCase)-[:RESOLVES]->(d:Diagnosis)
WHERE sc.status <> 'superseded' AND sc.confirmedRank IS NOT NULL
  AND d.createdAt >= datetime($from) AND d.createdAt < datetime($to)
WITH count(sc) AS confirmations, count(CASE WHEN sc.confirmedRank <= 3 THEN 1 END) AS inTop3
RETURN confirmations,
       CASE WHEN confirmations > 0 THEN round(100.0 * inTop3 / confirmations, 1) END AS top3SharePct
```
