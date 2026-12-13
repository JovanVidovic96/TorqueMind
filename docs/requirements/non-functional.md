# Non-functional requirements

Targets are measured on the reference server: 4 vCPU, 8 GB RAM, all containers on one host.

| Id | Category | Requirement | Verified by |
| --- | --- | --- | --- |
| NFR-01 | Security | Every API endpoint except health checks requires a valid Keycloak access token. Roles and ownership are checked on the server. | API tests with missing, expired and wrong-role tokens |
| NFR-02 | Security | The application never receives or stores passwords. Keycloak handles all credentials. | Code review, data inventory |
| NFR-03 | Security | All input is validated with Pydantic. Every Cypher query uses parameters. CORS allows only the web app origin. Security headers are set by the reverse proxy. | Tests, static analysis, header scan |
| NFR-04 | Privacy | VIN and plate are visible only to the vehicle's owner, mechanics and admins. Deleting an account removes personal data at once. | API tests, privacy checklist |
| NFR-05 | Performance | A diagnosis returns within 2 s at the 95th percentile with 20 concurrent users. Other reads return within 500 ms at the 95th percentile. | Load test in the Release phase |
| NFR-06 | Availability | When the ML service is down, diagnosis still answers from the graph and similar cases (FR-28). | Fault injection test |
| NFR-07 | Usability | A diagnosis takes at most three screens from the dashboard. Layout works from 375 px wide screens. | Playwright flow, manual check |
| NFR-08 | Accessibility | Main flows meet WCAG 2.1 AA: contrast, labels, keyboard use. | Automated accessibility scan, manual check |
| NFR-09 | Localization | The interface is available in Serbian (Latin script) and English. Content falls back to English when Serbian text is missing. Cyrillic input is accepted. | UI tests in both languages |
| NFR-10 | Maintainability | CI runs linting, type checks and tests on every pull request. Backend services and repositories have at least 80% line coverage. | CI report |
| NFR-11 | Portability | The whole system starts with `docker compose up` on Linux with 16 GB RAM. | Fresh-machine setup test |
| NFR-12 | Observability | Every service writes structured JSON logs with a request id and exposes a health endpoint. | Log review, health checks |
| NFR-13 | ML quality | A model version can be activated only if its top-3 accuracy on the held-out test set is at least 70% and it beats the baseline. | Evaluation report per version |
| NFR-14 | Reproducibility | Every training run records the data snapshot hash, random seed, parameters and library versions. | MLflow run record |
| NFR-15 | Data integrity | Uniqueness constraints protect natural keys. Schema changes are versioned migrations. | Migration tests |
| NFR-16 | Recoverability | The production Neo4j database is dumped daily and the restore procedure is tested once before release. | Restore drill |
| NFR-17 | Auditability | Role changes, account deletions, model activations and knowledge base archiving are logged with actor and time. | Audit log tests |
