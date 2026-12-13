# Business rules

Business rules are facts of the domain that the system enforces, whatever screen or endpoint is used.

| Id | Rule | Enforced in |
| --- | --- | --- |
| BR-01 | Self-registration always creates the owner role. Other roles are granted only by an admin. | Keycloak realm, UC-01, UC-07 |
| BR-02 | An account with an unverified email cannot log in. | Keycloak, UC-02, UC-03 |
| BR-03 | A VIN has 17 characters from A to Z and 0 to 9, without I, O and Q. A VIN belongs to at most one vehicle. | API validation, uniqueness constraint |
| BR-04 | A vehicle has at most one current owner: one `OWNS` relationship without an end date. | Service layer |
| BR-05 | A fault code matches `^[PBCU][0-3][0-9A-F]{3}$` and is stored in upper case. | API validation, constraint |
| BR-06 | For one fault code, the probabilities on its `INDICATES` links add up to at most 1. | Service layer, UC-43 |
| BR-07 | Symptom text is 10 to 1,000 characters. A diagnosis has at most 10 fault codes. | API validation |
| BR-08 | A result is low-confidence when the best cause scores below the configured threshold (default 0.35). | Diagnosis engine |
| BR-09 | A diagnosis has at most one confirmed cause. A mechanic's service case for the same repair replaces an owner's confirmation. | Service layer, UC-24, UC-30 |
| BR-10 | A confirmed case becomes training data only after an expert approves it. | UC-44 |
| BR-11 | Exactly one model version is active. Activation requires the NFR-13 thresholds, unless an admin overrides them with a written reason. | UC-52 |
| BR-12 | A knowledge base item used by a diagnosis, service case or approved training example cannot be deleted, only archived. Archived items are hidden from new diagnoses and pickers. | Service layer |
| BR-13 | A service case's mileage cannot be lower than the vehicle's last recorded mileage. | Service layer, UC-30 |
| BR-14 | The last active admin cannot be demoted, disabled or deleted. | UC-06, UC-07 |
| BR-15 | Deleting an account anonymizes the user node, closes ownership of their vehicles and clears plates. Diagnoses stay for statistics without personal data. | UC-06 |
| BR-16 | Disclaimer acceptance is stored with the disclaimer version. A new version must be accepted again. | UC-61 |
| BR-17 | Cyrillic input is transliterated to Latin script before processing. | Diagnosis engine |
| BR-18 | Only the owner of a diagnosis, mechanics and admins can see it. | API authorization |
