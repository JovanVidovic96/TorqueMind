UCS = [
    {
        "id": "UC-30",
        "name": "Record a service case",
        "actor": "Mechanic",
        "secondary": "ML service",
        "owner": "Vladimir",
        "priority": "Must",
        "req": ["FR-32", "FR-23", "NFR-17"],
        "br": ["BR-09", "BR-10", "BR-13"],
        "goal": "A mechanic records a real repair: what the fault was, which parts were replaced and what it cost.",
        "stakeholders": [
            ("Mechanic", "wants a quick form that fits the workshop routine."),
            ("Owner", "wants the repair in the car's history."),
            ("Future users and the model", "gain a trustworthy confirmed case."),
        ],
        "pre": ["The user has the `mechanic` or `admin` role.", "The vehicle was found ([UC-14](uc-14.md)) or created for service."],
        "trigger": "The mechanic selects **Record service case** on a vehicle.",
        "main": [
            "The mechanic selects **Record service case**.",
            "The web app shows the form: date, mileage, reported symptoms (free text), fault codes read, confirmed cause, replaced parts (component, part number, brand, quantity, unit price), labor cost, note, and the vehicle's open diagnoses from the last 90 days to link.",
            "The mechanic fills in the form and selects **Save**.",
            "The web app sends `POST /api/v1/service-cases`.",
            "The API validates: date not in the future, mileage not below the last recorded value, prices and quantities not negative, cause active.",
            "If a diagnosis is linked, the API copies its embedding. Otherwise, if reported symptoms are filled in, it asks the ML service `POST /embed` for one.",
            "The API creates the `ServiceCase` with source `mechanic` and links `CONFIRMED_CAUSE`, `ON_VEHICLE`, `RECORDED_BY`, `REPLACED` per part and `RESOLVES` to the linked diagnosis, and updates the vehicle mileage, all in one transaction (Q-33).",
            "If the linked diagnosis had an owner confirmation, it is marked `superseded`.",
            "The case enters the review queue as `pending` ([UC-44](uc-44.md)) and appears in the vehicle's history.",
        ],
        "alt": [
            ("3a", "Cause not in the knowledge base", ["The mechanic selects **Not listed** and describes it. The case gets status `needs-expert`."]),
            ("6a", "ML service unavailable", ["The case is saved without an embedding and flagged `embeddingPending`. A background job adds the embedding when the service is back."]),
            ("6b", "No symptom text and no linked diagnosis", ["The case is saved without an embedding. It counts in statistics but is not found by similar-case search."]),
        ],
        "exc": [
            ("E1", "Invalid input", "The API returns 422 with field errors, including the last recorded mileage."),
            ("E2", "Wrong role", "The API returns 403."),
            ("E3", "Vehicle not found", "The API returns 404."),
        ],
        "post_ok": "The repair is stored with its parts and cost, linked to the vehicle and cause, and waits for review.",
        "post_min": "On error nothing is stored and the vehicle mileage is unchanged.",
        "seq": """
sequenceDiagram
    actor Me as Mechanic
    participant W as Web app
    participant A as API
    participant M as ML service
    participant G as Neo4j
    Me->>W: Record service case, Save
    W->>A: POST /api/v1/service-cases
    A->>G: Check role, vehicle, last mileage
    A->>A: Validate
    alt Diagnosis linked
        A->>G: Read diagnosis embedding
    else Symptom text only
        A->>M: POST /embed
        M-->>A: Embedding
    end
    A->>G: Q-33 create ServiceCase, links, parts, mileage
    G-->>A: Case id
    A-->>W: 201 Case
    W-->>Me: Case in vehicle history
""",
        "act": """
flowchart TD
    S((Start)) --> A[Record service case]
    A --> B[Fill form]
    B --> C{Valid?}
    C -- no --> C1[422 with errors] --> B
    C -- yes --> D{Cause listed?}
    D -- no --> D1[Status needs-expert]
    D -- yes --> D2[Status pending]
    D1 --> F
    D2 --> F{Diagnosis linked?}
    F -- yes --> G[Copy embedding]
    F -- no --> H{Symptom text?}
    H -- no --> H1[No embedding]
    H -- yes --> I{ML service up?}
    I -- yes --> I1[Embed text]
    I -- no --> I2[Flag embeddingPending]
    G --> J[Store case, parts, mileage in one transaction]
    H1 --> J
    I1 --> J
    I2 --> J
    J --> K{Owner confirmation on linked diagnosis?}
    K -- yes --> K1[Mark it superseded] --> L
    K -- no --> L[Show in history, queue for review] --> E((End))
""",
        "impl": [
            ("Endpoints", "`POST /api/v1/service-cases`, `GET /api/v1/service-cases/{id}`; ML service `POST /embed`"),
            ("Queries", "Q-33 create service case"),
            ("Screen", "Vehicle detail, Record service case"),
        ],
        "tests": [
            ("Case linked to an owner-confirmed diagnosis", "Owner case superseded, mechanic case pending and searchable"),
            ("Case with two replaced parts", "Two `REPLACED` links with part number, quantity and price"),
            ("Mileage below the last value", "422"),
            ("ML service stopped, symptom text present", "Saved with `embeddingPending`, embedding added after restart"),
            ("Owner calls the endpoint", "403"),
        ],
    },
    {
        "id": "UC-44",
        "name": "Review confirmed cases for training",
        "actor": "Expert",
        "owner": "Jovan",
        "priority": "Should",
        "req": ["FR-40", "NFR-04", "NFR-17"],
        "br": ["BR-10"],
        "goal": "An expert decides which confirmed cases are reliable enough to train the next model version.",
        "stakeholders": [
            ("ML owner", "wants clean, correctly labelled data."),
            ("Users who confirmed cases", "do not want personal details in training data."),
        ],
        "pre": ["The user has the `expert` or `admin` role."],
        "trigger": "The expert opens **Review queue**.",
        "main": [
            "The expert opens **Review queue**.",
            "The web app requests `GET /api/v1/review/cases?status=pending`.",
            "The API lists cases with Q-44: symptom text, codes, engine, confirmed cause, source, and the rank the cause had in the original result.",
            "The expert opens a case and may edit the text to remove personal details such as names or phone numbers.",
            "The expert chooses **Approve**, **Relabel and approve** with another cause, or **Reject** with a reason.",
            "The web app sends `PUT /api/v1/review/cases/{id}`.",
            "On approval the API creates a `TrainingExample` with source `app`, `LABELED_AS` the cause and `DERIVED_FROM` the case. On rejection it marks the case `rejected` and removes it from similar-case search. Both are audited (Q-44).",
            "The web app opens the next case.",
        ],
        "alt": [
            ("3a", "Case needs an expert", [
                "The expert links an existing cause, or creates one in [UC-42](uc-42.md) first.",
                "The case becomes searchable and the flow continues at step 5.",
            ]),
        ],
        "exc": [
            ("E1", "Already reviewed", "Another expert reviewed the case meanwhile. The API returns 409 and the web app moves on."),
            ("E2", "Wrong role", "The API returns 403."),
        ],
        "post_ok": "Each reviewed case is approved as training data or rejected, with an audit record.",
        "post_min": "Unreviewed cases never reach training data.",
        "seq": """
sequenceDiagram
    actor Ex as Expert
    participant W as Web app
    participant A as API
    participant G as Neo4j
    Ex->>W: Review queue
    W->>A: GET /api/v1/review/cases?status=pending
    A->>G: Q-44 pending cases
    A-->>W: Cases
    Ex->>W: Edit text, Approve
    W->>A: PUT /api/v1/review/cases/id
    A->>G: Check still pending
    A->>G: Q-44 create TrainingExample, LABELED_AS, DERIVED_FROM
    A->>A: Audit record
    A-->>W: Next case
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open Review queue]
    A --> B{Any pending?}
    B -- no --> B1[Queue empty] --> E((End))
    B -- yes --> C[Open case, redact personal details]
    C --> D{Needs expert?}
    D -- yes --> D1[Link or create cause] --> F
    D -- no --> F{Decision}
    F -- approve --> G[Create training example]
    F -- relabel --> G1[Change cause] --> G
    F -- reject --> H[Mark rejected, remove from search]
    G --> I{Still pending?}
    H --> I
    I -- no --> I1[409, skip] --> A
    I -- yes --> J[Save and audit] --> A
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/review/cases`, `PUT /api/v1/review/cases/{id}`"),
            ("Queries", "Q-44 review queue and decision"),
            ("Screen", "Admin, Review queue"),
        ],
        "tests": [
            ("Approve a case", "Training example with source app linked to the case"),
            ("Relabel and approve", "Example labelled with the new cause, case cause updated"),
            ("Reject a case", "Case no longer in similar-case search"),
            ("Two experts approve the same case", "Second gets 409, one example only"),
        ],
    },
    {
        "id": "UC-60",
        "name": "View statistics",
        "actor": "Mechanic",
        "secondary": "Expert, Admin",
        "owner": "Vladimir",
        "priority": "Should",
        "req": ["FR-50", "NFR-04"],
        "br": [],
        "goal": "A mechanic, expert or admin sees which faults are frequent on which cars, what repairs cost and how often diagnoses are confirmed.",
        "stakeholders": [
            ("Mechanic", "wants to know typical faults of the cars they see."),
            ("Expert", "wants to see where the knowledge base is thin."),
            ("Course professor", "sees aggregation queries on real data."),
            ("Users", "do not want to be identifiable through small groups."),
        ],
        "pre": ["The user has the `mechanic`, `expert` or `admin` role."],
        "trigger": "The user opens **Statistics**.",
        "main": [
            "The user opens **Statistics** and picks a period and optionally a manufacturer, model or engine.",
            "The web app requests `GET /api/v1/stats/overview` with the filters.",
            "The API runs Q-60 (most frequent confirmed causes per model and engine), Q-61 (average and median repair cost per cause) and Q-62 (diagnoses per week, confirmation rate, share of confirmations where the real cause was in the top 3).",
            "The API hides every group with fewer than 3 cases.",
            "The web app shows charts and tables.",
        ],
        "alt": [
            ("5a", "Export", ["The user selects **Export CSV**. The web app downloads the shown tables."]),
            ("3a", "No data for the filters", ["The web app shows an empty state per chart."]),
        ],
        "exc": [("E1", "Wrong role", "The API returns 403.")],
        "post_ok": "The user has seen aggregated statistics. Nothing is changed.",
        "post_min": "No group smaller than 3 cases is ever returned.",
        "seq": """
sequenceDiagram
    actor U as Mechanic
    participant W as Web app
    participant A as API
    participant G as Neo4j
    U->>W: Statistics, period and model
    W->>A: GET /api/v1/stats/overview
    A->>G: Q-60 frequent causes per model and engine
    A->>G: Q-61 repair cost per cause
    A->>G: Q-62 weekly diagnoses and confirmation rate
    G-->>A: Aggregates
    A->>A: Hide groups under 3 cases
    A-->>W: Statistics
    W-->>U: Charts and tables
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open Statistics]
    A --> B{Role allowed?}
    B -- no --> X[403] --> E((End))
    B -- yes --> C[Pick period and filters]
    C --> D[Run aggregations]
    D --> F[Hide groups under 3 cases]
    F --> G{Any data?}
    G -- no --> G1[Empty states] --> E
    G -- yes --> H[Charts and tables]
    H --> I{Export?}
    I -- yes --> J[Download CSV] --> E
    I -- no --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/stats/overview?from=&to=&manufacturer=&model=&engine=`"),
            ("Queries", "Q-60, Q-61, Q-62"),
            ("Screen", "Statistics"),
        ],
        "tests": [
            ("Seeded data, last 90 days", "Values match hand-computed totals"),
            ("Filter to a model with 2 cases", "That group hidden"),
            ("Owner opens Statistics", "403"),
        ],
    },
]
