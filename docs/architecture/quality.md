# Quality scenarios

Each scenario makes one quality goal testable.

| Id | Quality | Stimulus | Response | Measure |
| --- | --- | --- | --- | --- |
| QS-1 | Explainability | A user opens any diagnosis result | Every cause shows its supporting codes, engine tendency and similar-case count | 100% of causes in a sample of 50 results have evidence |
| QS-2 | Correctness | An admin activates a version | Activation is refused below thresholds without a reason | Top-3 at least 70% and above baseline, or a stored reason |
| QS-3 | Security | A request arrives with an expired token | Rejected before any business logic | 401 in every API test of protected routes |
| QS-4 | Privacy | A user asks for similar cases | No text, user id or plate in the response | Contract test on the response schema |
| QS-5 | Availability | The ML service is stopped during load | Diagnoses continue as limited results | 100% of requests answered, none with 5xx |
| QS-6 | Performance | 20 concurrent users run diagnoses | Results returned | 95th percentile at most 2 s |
| QS-7 | Maintainability | Vladimir adds a new read-only endpoint | He follows the router, service, repository layout | Done in under a day, CI green on the first review round |
| QS-8 | Reproducibility | A model version is retrained from its snapshot and seed on CPU | Same metrics | Identical top-1 and top-3 |
| QS-9 | Recoverability | The production database volume is lost | Restored from the last dump | Under 30 minutes, at most one day of data lost |

## Risks

| Risk | Effect | Mitigation |
| --- | --- | --- |
| Too little training data | Weak network ranking | Data work starts in the first phase; the graph and similar cases still give answers; honest metrics in the model card |
| Vector search quality depends on the encoder | Poor similar cases in Serbian | Encoder chosen by testing Serbian examples; similarity threshold tuned |
| Single server | Downtime during maintenance | Acceptable for a course project; documented restore procedure |
| Keycloak complexity | Blocks other work early | Realm exported to a file and set up in the first phase |
| Community Edition limits | No online backup or existence constraints | Offline dumps, validation in the API |
