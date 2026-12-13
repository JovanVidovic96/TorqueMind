# Runtime views

The most important runtime behaviour. Login and the other flows are drawn in their [use cases](../use-cases/index.md).

## Diagnosis pipeline

The full flow is in [UC-20](../use-cases/uc-20.md). Inside the diagnosis engine:

```mermaid
flowchart LR
    IN[Text, codes, engine] --> N[Normalize<br/>Cyrillic to Latin, lower case, codes upper case]
    N --> P[Network score<br/>ML service]
    N --> G[Graph score<br/>Q-20]
    P --> EMB[Embedding]
    EMB --> C[Case score<br/>Q-21 vector search]
    P --> B[Blend]
    G --> B
    C --> B
    B --> F[Drop archived causes<br/>top 5, threshold]
    F --> OUT[Ranked causes with evidence]
```

The three scores for a cause `c`:

```text
network(c) = softmax probability of c from the active model, 0 if c is not in the model

graph(c)   = 0.7 * (sum of INDICATES.probability from entered codes to c) / (number of entered codes)
           + 0.3 * frequency(engine PRONE_TO c)      where common = 1.0, occasional = 0.5, rare = 0.2

case(c)    = (sum of similarity of the 20 nearest confirmed cases whose cause is c)
           / (sum of similarity of all 20 nearest confirmed cases)

score(c)   = wN * network(c) + wG * graph(c) + wC * case(c)
```

Default weights are `wN = 0.5`, `wG = 0.3`, `wC = 0.2`. They are tuned on the validation set for each model version ([ADR-007](decisions/adr-007.md)). When a part is missing (no network answer, no codes and no engine, or no similar case), its weight is shared among the others in proportion. A result is low-confidence when the best score is below 0.35.

## ML service unavailable

```mermaid
sequenceDiagram
    participant A as API
    participant CB as Circuit breaker
    participant M as ML service
    participant G as Neo4j
    A->>CB: predict
    CB->>M: POST /predict
    M--xCB: timeout after 3 s
    CB-->>A: unavailable
    Note over CB: after 3 failures, open for 30 s
    A->>G: Q-20 graph score only
    A->>A: Blend with wG = 1, mark result limited
    A->>G: Q-22 store diagnosis without embedding
```

## Learning loop

How a real repair improves later diagnoses.

```mermaid
flowchart LR
    D[Diagnosis<br/>UC-20] --> C[Confirmation<br/>UC-24 or UC-30]
    C --> S[ServiceCase<br/>pending]
    S -->|searchable at once| SIM[Similar cases<br/>UC-22]
    S --> R{Expert review<br/>UC-44}
    R -->|approve| T[TrainingExample]
    R -->|reject| X[Excluded from search]
    T --> TR[Train version<br/>UC-51]
    TR --> AC{Activate<br/>UC-52}
    AC -->|meets thresholds| M[Active model]
    M --> D
    SIM --> D
```

A confirmed case helps at once as a similar case, and later, after review and retraining, through the network.

## Model activation

```mermaid
sequenceDiagram
    actor Ad as Admin
    participant A as API
    participant M as ML service
    participant G as Neo4j
    Ad->>A: Activate version v4
    A->>A: Thresholds met or reason given
    A->>M: POST /admin/load v4
    M->>M: Load artifact into memory beside v3
    M->>M: Smoke test on fixed examples
    alt Smoke test passes
        M->>M: Swap active pointer to v4
        M-->>A: Ready
        A->>G: Q-51 v4 active, v3 retired, notInModel flags
    else Smoke test fails
        M-->>A: Error, v3 still active
        A-->>Ad: 502
    end
```

Diagnoses already in flight finish with the version they started with; each stores the version that produced it.
