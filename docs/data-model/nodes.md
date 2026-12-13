# Nodes

Every label also has `id` (UUID string, unique), `createdAt` and `updatedAt` (UTC). They are not repeated below. Required properties are enforced by the API, because Community Edition has no existence constraints.

## Catalog

**Manufacturer**

| Property | Type | Required | Notes |
| --- | --- | --- | --- |
| key | string | yes | `volkswagen`, unique |
| name | string | yes | `Volkswagen`, unique |
| country | string | no | ISO 3166 alpha-2 |
| wmi | list of strings | no | World manufacturer identifiers, for VIN decoding |
| archived | boolean | yes | |

**Model**

| Property | Type | Required | Notes |
| --- | --- | --- | --- |
| key | string | yes | `vw-golf-7`, unique |
| name | string | yes | `Golf` |
| generation | string | yes | `7`, unique with name per manufacturer |
| yearFrom, yearTo | integer | yearFrom | yearTo empty while in production |
| bodyType | string | no | hatchback, sedan, wagon, SUV, van |
| archived | boolean | yes | |

**Engine**

| Property | Type | Required | Notes |
| --- | --- | --- | --- |
| key | string | yes | `vw-cxsa-1-4-tsi`, unique |
| code | string | yes | Manufacturer engine code, `CXSA` |
| family | string | yes | `EA211`; input to the network |
| fuel | string | yes | petrol, diesel, lpg |
| displacementCc | integer | yes | |
| powerKw | integer | yes | |
| aspiration | string | yes | natural, turbo |
| archived | boolean | yes | |

## Knowledge base

**DtcCode**

| Property | Type | Required | Notes |
| --- | --- | --- | --- |
| code | string | yes | `P0420`, unique, `^[PBCU][0-3][0-9A-F]{3}$` |
| descriptionEn, descriptionSr | string | En | |
| severity | integer | yes | 1 (information) to 5 (stop driving) |
| system | string | yes | ignition, fuel, air-intake, exhaust, cooling, egr, turbo, sensors, emissions |
| generic | boolean | yes | true for SAE generic codes |
| linksUpdatedAt | datetime | no | Written before `INDICATES` changes to lock the node |
| archived | boolean | yes | |

**Symptom**, **Component**

| Property | Type | Required | Notes |
| --- | --- | --- | --- |
| key | string | yes | unique |
| nameEn, nameSr | string | En | |
| descriptionEn, descriptionSr | string | no | Symptom only |
| system | string | yes | Same values as DtcCode |
| archived | boolean | yes | |

**Cause**

| Property | Type | Required | Notes |
| --- | --- | --- | --- |
| key | string | yes | `worn-spark-plugs`, unique, used as the network's label |
| titleEn, titleSr | string | En | |
| descriptionEn, descriptionSr | string | no | |
| system | string | yes | |
| notInModel | boolean | yes | True until an active model version has this cause in its label map |
| archived | boolean | yes | Archived causes are removed from new results |

**Solution**

| Property | Type | Required | Notes |
| --- | --- | --- | --- |
| key | string | yes | unique |
| titleEn, titleSr | string | En | |
| stepsEn, stepsSr | list of strings | En | Ordered repair steps |
| difficulty | string | yes | diy, workshop, specialist |
| costMinRsd, costMaxRsd | integer | yes | min not above max |
| timeHours | float | yes | Typical labour time |
| archived | boolean | yes | |

## Users and garage

**User**

| Property | Type | Required | Notes |
| --- | --- | --- | --- |
| keycloakId | string | yes until deletion | Token subject, unique |
| displayName | string | yes until deletion | |
| language | string | yes | `sr` or `en` |
| disclaimerVersion, disclaimerAcceptedAt | integer, datetime | no | BR-16 |
| lastLoginAt | datetime | no | |
| deletedAt | datetime | no | Set on anonymization (BR-15) |

**Vehicle**

| Property | Type | Required | Notes |
| --- | --- | --- | --- |
| vin | string | no | Unique when present |
| plate | string | no | Display form, `NS 123-AB` |
| plateNormalized | string | no | `NS123AB`, used for search |
| year | integer | yes | Model year |
| mileageKm | integer | no | Highest known value |
| nickname | string | no | |

## Diagnosis and experience

**Diagnosis**

| Property | Type | Required | Notes |
| --- | --- | --- | --- |
| text | string | yes | Normalized symptom text, 10 to 1,000 characters |
| language | string | yes | Detected language |
| unknownCodes | list of strings | no | Valid codes not in the knowledge base |
| embedding | list of floats | no | Missing for limited results |
| confidence | float | yes | Best blended score |
| lowConfidence, limited | boolean | yes | |
| status | string | yes | open, confirmed |

**ServiceCase**

| Property | Type | Required | Notes |
| --- | --- | --- | --- |
| source | string | yes | owner, mechanic |
| status | string | yes | pending, needs-expert, approved, rejected, superseded |
| date | date | yes | Repair date |
| mileageKm | integer | no | |
| reportedSymptoms | string | no | Mechanic's text |
| unlistedCause | string | no | Free text when the cause was not in the list |
| laborRsd, costRsd | integer | no | costRsd is the total |
| note | string | no | |
| confirmedRank | integer | no | Rank of the confirmed cause in the original result |
| embedding | list of floats | no | Indexed for similar cases |
| embeddingPending | boolean | no | |
| reviewedAt, reviewedBy | datetime, string | no | |

## Machine learning

**TrainingExample**

| Property | Type | Required | Notes |
| --- | --- | --- | --- |
| text | string | yes | |
| normalizedText | string | yes | For duplicate checks |
| codes | list of strings | no | |
| engineFamily | string | no | |
| source | string | yes | manual, nhtsa, app |
| status | string | yes | approved, excluded |

**ModelVersion**

| Property | Type | Required | Notes |
| --- | --- | --- | --- |
| version | string | yes | `v4`, unique |
| status | string | yes | candidate, active, retired |
| top1, top3, macroF1 | float | yes | Test set metrics |
| baselineTop3 | float | yes | Baseline on the same split |
| labels | list of strings | yes | Cause keys the model knows |
| weights | list of floats | yes | Tuned blend weights wN, wG, wC |
| dataHash, seed, encoder | string, integer, string | yes | Reproducibility (NFR-14) |
| artifactUri | string | yes | Location of the model files |
| activatedAt, activatedBy, overrideReason | | no | |

## System

**AuditEvent**: `actorId`, `action`, `targetType`, `targetId`, `before`, `after` (JSON strings), `at`.

**Settings** (one node): `blendWeights`, `lowConfidenceThreshold`, `mlTimeoutMs`, `similarityThreshold`, `disclaimerVersion`, `disclaimerTextEn`, `disclaimerTextSr`.
