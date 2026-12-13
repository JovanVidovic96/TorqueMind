# Glossary

| Term | Meaning |
| --- | --- |
| Baseline | A simple model (TF-IDF features and logistic regression) that every neural network version must beat. |
| Cause | The root reason for a fault, for example "worn spark plugs". The neural network predicts causes. |
| Component | A part of the engine or its systems, for example "ignition coil". |
| Confidence | The blended score of the best cause, from 0 to 1. |
| Confirmed case | A diagnosis or service case where the real cause is known after the repair. |
| Cypher | The query language of Neo4j. |
| DTC | Diagnostic Trouble Code, an OBD-II fault code such as `P0300`. |
| Embedding | A list of numbers that represents the meaning of a text. Similar texts have close embeddings. |
| Experience base | All confirmed cases and service records in the graph. |
| JWT | JSON Web Token. Keycloak issues one after login; the backend checks it on every request. |
| Knowledge base | Fault codes, symptoms, causes, components, solutions and the links between them. |
| Model version | One trained neural network with its metrics. Only one version is active. |
| OBD-II | On-Board Diagnostics, the standard that defines fault codes and the diagnostic port. |
| OIDC | OpenID Connect, the login protocol between the web app and Keycloak. |
| Similar case | A confirmed case whose symptom text is close to the current one, found with the vector index. |
| Top-3 accuracy | Share of test examples where the true cause is among the three highest-ranked causes. |
| Training example | A symptom text with optional codes and the cause it belongs to. |
| VIN | Vehicle Identification Number, 17 characters. |
| WMI | World Manufacturer Identifier, the first three characters of a VIN. |
