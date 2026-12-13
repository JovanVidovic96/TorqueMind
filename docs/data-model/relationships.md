# Relationships

Relationship direction carries meaning and is the same in every query.

| Type | From → To | Properties | Cardinality | Meaning |
| --- | --- | --- | --- | --- |
| `MAKES` | Manufacturer → Model | | 1 to many | The manufacturer builds the model |
| `HAS_ENGINE` | Model → Engine | yearFrom, yearTo | many to many | The engine was offered in the model in those years |
| `HAS_COMPONENT` | Engine → Component | | many to many | The engine contains the component |
| `PRONE_TO` | Engine → Cause | frequency: common, occasional, rare | many to many | A known weakness of the engine |
| `INDICATES` | DtcCode → Cause | probability 0 to 1 | many to many | The code points to the cause; sum per code at most 1 (BR-06) |
| `SHOWS` | Cause → Symptom | weight 0 to 1 | many to many | How strongly the cause produces the symptom |
| `AFFECTS` | Cause → Component | | many to many | Components involved in the cause |
| `FIXED_BY` | Cause → Solution | priority (1 = try first) | many to many | Recommended repairs in order |
| `OWNS` | User → Vehicle | since, until | many to many over time | Ownership; at most one open per vehicle (BR-04) |
| `IS_MODEL` | Vehicle → Model | | many to 1 | |
| `POWERED_BY` | Vehicle → Engine | | many to 1 | |
| `REQUESTED` | User → Diagnosis | | 1 to many | Who ran the diagnosis |
| `FOR_VEHICLE` | Diagnosis → Vehicle | | many to 0 or 1 | |
| `ENTERED_CODE` | Diagnosis → DtcCode | | many to many | Codes the user entered |
| `SUGGESTED` | Diagnosis → Cause | rank, score, networkScore, graphScore, caseScore | 1 to 5 | The ranked result with its parts |
| `PRODUCED_BY` | Diagnosis → ModelVersion | | many to 0 or 1 | Missing for limited results |
| `CONFIRMED_CAUSE` | ServiceCase → Cause | | many to 0 or 1 | The real fault; missing while `needs-expert` |
| `RESOLVES` | ServiceCase → Diagnosis | | many to 0 or 1 | The diagnosis this repair answers |
| `ON_VEHICLE` | ServiceCase → Vehicle | | many to 0 or 1 | |
| `RECORDED_BY` | ServiceCase → User | | many to 1 | Owner or mechanic who confirmed |
| `REPLACED` | ServiceCase → Component | partNumber, brand, qty, priceRsd | many to many | Parts replaced in the repair |
| `READ_CODE` | ServiceCase → DtcCode | | many to many | Codes the mechanic read |
| `LABELED_AS` | TrainingExample → Cause | | many to 1 | The training label |
| `DERIVED_FROM` | TrainingExample → ServiceCase | | 0 or 1 to 1 | Source of an example created in review |

## Why relationships carry properties

`INDICATES.probability`, `SHOWS.weight`, `FIXED_BY.priority`, `PRONE_TO.frequency` and `HAS_ENGINE` years describe the connection, not either end. The same cause has a different probability for each code, and the same engine is offered in a model only in some years. Keeping them on the relationship lets one traversal both find and score the path.

`SUGGESTED` keeps the three score parts so that every past result can be explained and the blend weights can be re-tuned on real confirmations.
