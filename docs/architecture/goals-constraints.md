# Goals and constraints

## Quality goals

The five quality goals in order of priority. When two goals conflict, the higher one wins.

| Priority | Goal | What it means for TorqueMind |
| --- | --- | --- |
| 1 | Explainability and correctness | Every suggested cause shows the evidence behind it. The model is activated only when it meets measured thresholds (NFR-13). |
| 2 | Security and privacy | Every request is authenticated and authorized on the server. No personal data leaks through similar cases, statistics or search (NFR-01 to NFR-04). |
| 3 | Availability of diagnosis | Diagnosis keeps working from the graph when the ML service is down (NFR-06). |
| 4 | Maintainability | Two developers with different experience can work on the code in parallel: one layout, linting, typing and tests in CI (NFR-10). |
| 5 | Reproducibility | Any model version can be rebuilt from its data snapshot and configuration (NFR-14). |

## Constraints

| Constraint | Kind | Consequence |
| --- | --- | --- |
| NoSQL Databases course | Organizational | The core data store is a NoSQL database, and the documentation shows modelling, queries, traversal, indexing and aggregation. |
| Two developers, one of them new to Python and React | Organizational | Conventional, well-documented tools; one backend layout to copy; automated checks on every PR, reviewed and merged by the project lead. |
| Defense in April 2027 | Organizational | Feature freeze on April 4, 2027. Scope is controlled by use case priorities. |
| No budget | Organizational | Only free and open-source tools and free public data. One small server for the public deployment. |
| Neo4j Community Edition | Technical | No node key or property existence constraints, no clustering, no online backup. Uniqueness constraints and offline dumps are used instead. |
| Embeddings stored as lists of floats | Technical | Community Edition indexes `LIST<FLOAT>` properties with the vector index, not the native vector type. |
| Serbian and English | Technical | Bilingual content, a multilingual sentence encoder and a full-text analyzer that folds diacritics. |
| Training on a developer machine | Technical | Training runs outside the deployed system; the server only serves a model file. |
