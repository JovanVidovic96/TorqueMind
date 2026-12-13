UCS = [
    {
        "id": "UC-20",
        "name": "Run a diagnosis",
        "actor": "Owner",
        "secondary": "ML service",
        "owner": "Jovan",
        "priority": "Must",
        "req": ["FR-20", "FR-21", "FR-24", "FR-28", "NFR-05", "NFR-06", "NFR-09"],
        "br": ["BR-05", "BR-07", "BR-08", "BR-16", "BR-17"],
        "goal": "A user describes what the car is doing, adds fault codes if they have them, and gets ranked likely causes.",
        "stakeholders": [
            ("Owner", "wants an answer in seconds, in plain language, for their exact car."),
            ("Mechanic", "wants suggestions grounded in codes and typical faults of the engine."),
            ("Admin", "wants every result traceable to the model version that produced it."),
            ("Team", "wants diagnosis to keep working when the ML service is down."),
        ],
        "pre": [
            "The user is logged in and has accepted the current disclaimer ([UC-61](uc-61.md)).",
            "The knowledge base has at least one active cause.",
        ],
        "trigger": "The user selects **New diagnosis**.",
        "main": [
            "The user selects **New diagnosis**.",
            "The web app shows the form: vehicle (optional, from the garage), symptom text, and a field for fault codes.",
            "The user describes the symptoms, adds codes, picks a vehicle and selects **Diagnose**.",
            "The web app sends `POST /api/v1/diagnoses`.",
            "The API validates the input: text of 10 to 1,000 characters, at most 10 codes in the OBD-II format, the vehicle belongs to the user. It transliterates Cyrillic to Latin script and normalizes the text.",
            "The API calls the ML service `POST /predict` with the text, codes and the vehicle's engine family. The ML service returns a probability per cause and the text embedding.",
            "The API computes a graph score per cause with Q-20: causes that the entered codes `INDICATE`, weighted by probability, and causes the engine is `PRONE_TO`, weighted by frequency.",
            "The API finds up to 20 similar confirmed cases with the vector index (Q-21) and computes a case score per cause from their similarity.",
            "The API blends the three scores with the configured weights ([ADR-007](../architecture/decisions/adr-007.md)), keeps the top five causes and marks the result low-confidence if the best score is under the threshold.",
            "The API stores the `Diagnosis` with its embedding, `ENTERED_CODE`, `FOR_VEHICLE`, `SUGGESTED` (rank and all three scores) and `PRODUCED_BY` in one transaction (Q-22).",
            "The API returns the diagnosis id. The web app opens the result ([UC-21](uc-21.md)).",
        ],
        "alt": [
            ("3a", "No vehicle chosen", ["The engine family is left empty. The ML service predicts without it and Q-20 uses only the codes."]),
            ("5a", "A code has a valid format but is not in the knowledge base", ["The API keeps it in the diagnosis as an unknown code and continues. The result lists it as not recognized."]),
            ("6a", "ML service down or slower than 3 seconds", [
                "The API skips the network score and spreads its weight over the graph and case scores.",
                "Without an embedding, step 8 is skipped as well, and only the graph score remains.",
                "The diagnosis is stored and shown as a limited result.",
            ]),
        ],
        "exc": [
            ("E1", "Invalid input", "The API returns 422 with field errors. Nothing is stored."),
            ("E2", "Vehicle not owned by the user", "The API returns 404. Nothing is stored."),
            ("E3", "Disclaimer not accepted", "The API returns 403 with code `DISCLAIMER_REQUIRED`. The web app opens [UC-61](uc-61.md) and keeps the form input."),
            ("E4", "Graph unavailable", "The API returns 503. Nothing is stored. The web app keeps the input and offers **Try again**."),
        ],
        "post_ok": "A diagnosis with its input, up to five ranked causes, all scores and the model version is stored and linked to the user.",
        "post_min": "If storing fails, no partial diagnosis remains.",
        "seq": """
sequenceDiagram
    actor U as Owner
    participant W as Web app
    participant A as API
    participant M as ML service
    participant G as Neo4j
    U->>W: Symptoms, codes, vehicle, Diagnose
    W->>A: POST /api/v1/diagnoses
    A->>G: Check vehicle ownership and disclaimer
    A->>A: Validate, transliterate, normalize
    A->>M: POST /predict text, codes, engine family
    M-->>A: Probabilities per cause, embedding
    A->>G: Q-20 graph score per cause
    G-->>A: Scores from codes and engine
    A->>G: Q-21 similar confirmed cases by vector
    G-->>A: Cases with similarity
    A->>A: Blend scores, top 5, threshold check
    A->>G: Q-22 store Diagnosis and SUGGESTED
    G-->>A: Diagnosis id
    A-->>W: 201 diagnosis id
    W->>W: Open result, UC-21
""",
        "act": """
flowchart TD
    S((Start)) --> A[New diagnosis]
    A --> B{Disclaimer accepted?}
    B -- no --> B1[UC-61] --> B
    B -- yes --> C[Enter text, codes, optional vehicle]
    C --> D{Input valid?}
    D -- no --> D1[Field errors] --> C
    D -- yes --> F[Transliterate and normalize]
    F --> G{ML service answers in 3 s?}
    G -- yes --> H[Network scores and embedding]
    G -- no --> H1[No network score, limited result]
    H --> I[Graph score from codes and engine]
    H1 --> I
    I --> J{Embedding available?}
    J -- yes --> K[Similar cases score]
    J -- no --> L[Blend scores]
    K --> L
    L --> M{Best score above threshold?}
    M -- yes --> N[Normal result]
    M -- no --> N1[Low-confidence result]
    N --> O[Store diagnosis]
    N1 --> O
    O --> P{Stored?}
    P -- no --> P1[503, keep input] --> C
    P -- yes --> Q[Open result UC-21] --> E((End))
""",
        "impl": [
            ("Endpoints", "`POST /api/v1/diagnoses`; ML service `POST /predict`"),
            ("Queries", "Q-20 graph score, Q-21 similar cases, Q-22 store diagnosis"),
            ("Configuration", "Blend weights, low-confidence threshold (default 0.35), ML timeout (3 s), stored as settings"),
            ("Screen", "New diagnosis"),
        ],
        "tests": [
            ("Text about misfire with `P0302` on a Golf 7 1.4 TSI", "Ignition coil or spark plug causes in the top 3, all three scores stored"),
            ("Same request with the ML service stopped", "Result returned, marked limited, network score empty"),
            ("Text with 9 characters", "422"),
            ("11 codes", "422"),
            ("Cyrillic text", "Stored transliterated, same causes as the Latin version"),
            ("Vehicle id of another user", "404"),
            ("User who has not accepted the disclaimer", "403 `DISCLAIMER_REQUIRED`"),
            ("Valid unknown code `P3499`", "Diagnosis stored, code listed as not recognized"),
            ("20 concurrent diagnoses on the reference server", "95th percentile at most 2 s"),
        ],
    },
    {
        "id": "UC-21",
        "name": "View a diagnosis result and its explanation",
        "actor": "Owner",
        "secondary": "Mechanic, Admin",
        "owner": "Jovan",
        "priority": "Must",
        "req": ["FR-21", "FR-22", "FR-27", "NFR-09"],
        "br": ["BR-08", "BR-18"],
        "goal": "A user understands which causes are likely, why, what to replace and what it may cost.",
        "stakeholders": [
            ("Owner", "wants a short, readable answer and an idea of the cost."),
            ("Mechanic", "wants the evidence: which codes and similar cases point to each cause."),
            ("Team", "wants the user never to read a suggestion as a guarantee."),
        ],
        "pre": ["The diagnosis exists and the user may see it."],
        "trigger": "A diagnosis finishes ([UC-20](uc-20.md)), or the user opens one from history.",
        "main": [
            "The web app requests `GET /api/v1/diagnoses/{id}`.",
            "The API checks access and loads the diagnosis with Q-23: for each suggested cause its components (`AFFECTS`), solutions in priority order (`FIXED_BY`), the cost range from its solutions, and the evidence: entered codes that indicate it, whether the engine is prone to it, and how many similar cases confirmed it.",
            "The API returns texts in the user's language, with English where Serbian is missing.",
            "The web app shows up to five cause cards with a confidence bar, the evidence, components, solutions and cost range.",
            "The web app shows the disclaimer under the results and the actions **Confirm real fault** ([UC-24](uc-24.md)) and **Similar cases** ([UC-22](uc-22.md)).",
        ],
        "alt": [
            ("4a", "Low-confidence result", [
                "The web app shows a banner that there is not enough information.",
                "It lists symptoms linked to the top three causes that the text did not mention (Q-26), as things to check.",
            ]),
            ("4b", "Limited result", ["The web app shows that the neural network was unavailable and the result comes from the graph only."]),
            ("4c", "Unknown codes", ["The web app lists codes that are not in the knowledge base."]),
            ("4d", "Already confirmed", ["The confirmed cause is marked, with who confirmed it and when."]),
        ],
        "exc": [
            ("E1", "Not found or no access", "The API returns 404."),
        ],
        "post_ok": "The user has seen the explained result. Nothing is changed.",
        "post_min": "Nothing outside the user's access is returned.",
        "seq": """
sequenceDiagram
    actor U as Owner
    participant W as Web app
    participant A as API
    participant G as Neo4j
    W->>A: GET /api/v1/diagnoses/id
    A->>G: Check access
    A->>G: Q-23 causes with components, solutions, cost, evidence
    G-->>A: Result
    opt Low confidence
        A->>G: Q-26 symptoms to check
        G-->>A: Symptoms
    end
    A-->>W: Result in user's language
    W-->>U: Cause cards, evidence, disclaimer, actions
""",
        "act": """
flowchart TD
    S((Start)) --> A[Load diagnosis]
    A --> B{Access allowed?}
    B -- no --> X[404] --> E((End))
    B -- yes --> C[Cause cards with evidence, parts, solutions, cost]
    C --> D{Low confidence?}
    D -- yes --> D1[Banner and symptoms to check]
    D -- no --> F
    D1 --> F{Limited result?}
    F -- yes --> F1[Network unavailable notice]
    F -- no --> G
    F1 --> G{Unknown codes?}
    G -- yes --> G1[List unrecognized codes]
    G -- no --> H
    G1 --> H[Disclaimer and actions]
    H --> I{User action}
    I -- confirm --> J[UC-24] --> E
    I -- similar --> K[UC-22] --> E
    I -- leave --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/diagnoses/{id}`"),
            ("Queries", "Q-23 diagnosis detail, Q-26 symptoms to check"),
            ("Screen", "Diagnosis result"),
        ],
        "tests": [
            ("Open a normal result", "Up to five cards ordered by score, each with evidence, parts, solutions and cost"),
            ("Open a low-confidence result", "Banner and at least one symptom to check"),
            ("Open in Serbian a cause without Serbian text", "English text shown"),
            ("Open another owner's diagnosis as an owner", "404"),
            ("Open the same diagnosis as a mechanic", "Shown"),
        ],
    },
    {
        "id": "UC-22",
        "name": "View similar confirmed cases",
        "actor": "Owner",
        "secondary": "Mechanic",
        "owner": "Jovan",
        "priority": "Should",
        "req": ["FR-23", "NFR-04"],
        "br": ["BR-18"],
        "goal": "A user sees real repairs where someone described a similar problem, and what the fault turned out to be.",
        "stakeholders": [
            ("Owner", "wants proof from real cars, not only a model's opinion."),
            ("People who confirmed cases", "do not want their texts or identity shown to others."),
        ],
        "pre": ["The diagnosis exists, the user may see it and it has an embedding."],
        "trigger": "The user selects **Similar cases** on a result.",
        "main": [
            "The user selects **Similar cases**.",
            "The web app requests `GET /api/v1/diagnoses/{id}/similar`.",
            "The API takes the diagnosis embedding and queries the vector index of service cases (Q-21) for the 5 nearest with cosine similarity of at least 0.6, preferring the same engine family.",
            "The API returns for each case: model, engine, year, mileage rounded to 10,000 km, confirmed cause, replaced parts, cost and similarity. Symptom texts and people are not returned.",
            "The web app shows the cases as a list, with the cases whose cause is among the suggested causes highlighted.",
        ],
        "alt": [
            ("4a", "No case above the similarity threshold", ["The web app shows that no similar confirmed case exists yet."]),
            ("3a", "Diagnosis has no embedding (limited result)", ["The API returns an empty list with a reason. The web app explains it."]),
        ],
        "exc": [
            ("E1", "No access", "The API returns 404."),
        ],
        "post_ok": "The user has seen up to five anonymized similar cases.",
        "post_min": "No text or identity of another user is returned.",
        "seq": """
sequenceDiagram
    actor U as Owner
    participant W as Web app
    participant A as API
    participant G as Neo4j
    U->>W: Similar cases
    W->>A: GET /api/v1/diagnoses/id/similar
    A->>G: Check access, read embedding
    A->>G: Q-21 vector search on ServiceCase, k=5
    G-->>A: Cases with scores
    A->>A: Drop under 0.6, anonymize
    A-->>W: Cases
    W-->>U: List, matching causes highlighted
""",
        "act": """
flowchart TD
    S((Start)) --> A[Select Similar cases]
    A --> B{Access allowed?}
    B -- no --> X[404] --> E((End))
    B -- yes --> C{Embedding exists?}
    C -- no --> C1[Explain limited result] --> E
    C -- yes --> D[Vector search, 5 nearest]
    D --> F{Any above 0.6?}
    F -- no --> F1[No similar case yet] --> E
    F -- yes --> G[Anonymize and show list] --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/diagnoses/{id}/similar`"),
            ("Queries", "Q-21 similar cases"),
            ("Screen", "Diagnosis result, Similar cases tab"),
        ],
        "tests": [
            ("Diagnosis close to three confirmed cases", "Three cases, highest similarity first"),
            ("Diagnosis far from all cases", "Empty state"),
            ("Check the response body", "No symptom text, user id or plate"),
            ("Limited diagnosis without embedding", "Empty list with reason"),
        ],
    },
    {
        "id": "UC-23",
        "name": "View own diagnosis history",
        "actor": "Owner",
        "secondary": "Mechanic",
        "owner": "Vladimir",
        "priority": "Must",
        "req": ["FR-25"],
        "br": ["BR-18"],
        "goal": "A user finds a diagnosis they ran earlier.",
        "stakeholders": [("Owner", "wants to go back to a result, for example to confirm the real fault after the repair.")],
        "pre": ["The user is logged in."],
        "trigger": "The user opens **My diagnoses**.",
        "main": [
            "The user opens **My diagnoses**.",
            "The web app requests `GET /api/v1/diagnoses?page=1`.",
            "The API runs Q-24 for the user's diagnoses, newest first, 20 per page.",
            "The web app lists date, vehicle, the start of the symptom text, the top cause and the status: open or confirmed.",
            "The user opens one. The flow continues in [UC-21](uc-21.md).",
        ],
        "alt": [
            ("4a", "Filter", ["The user filters by vehicle or status. The web app repeats step 2 with the filter."]),
            ("4b", "No diagnoses", ["The web app shows an empty state with **New diagnosis**."]),
        ],
        "exc": [],
        "post_ok": "The user has found the diagnosis. Nothing is changed.",
        "post_min": "Only the user's own diagnoses are listed.",
        "seq": """
sequenceDiagram
    actor U as Owner
    participant W as Web app
    participant A as API
    participant G as Neo4j
    U->>W: My diagnoses
    W->>A: GET /api/v1/diagnoses?page=1
    A->>G: Q-24 user's diagnoses
    G-->>A: Page
    A-->>W: List
    U->>W: Open one
    W->>W: UC-21
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open My diagnoses]
    A --> B{Any diagnoses?}
    B -- no --> B1[Empty state with New diagnosis] --> E((End))
    B -- yes --> C[List, newest first]
    C --> D{Filter?}
    D -- yes --> C
    D -- no --> F[Open one, UC-21] --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/diagnoses?vehicle=&status=&page=`"),
            ("Queries", "Q-24 own diagnoses"),
            ("Screen", "My diagnoses"),
        ],
        "tests": [
            ("User with 25 diagnoses", "Two pages, newest first"),
            ("Filter by status confirmed", "Only confirmed ones"),
            ("Another user's diagnoses", "Never listed"),
        ],
    },
    {
        "id": "UC-24",
        "name": "Confirm the real fault after repair",
        "actor": "Owner",
        "secondary": "Mechanic",
        "owner": "Vladimir",
        "priority": "Must",
        "req": ["FR-26", "FR-23"],
        "br": ["BR-09", "BR-10", "BR-13"],
        "goal": "After the repair, a user records what the fault really was, so others benefit and the model can learn.",
        "stakeholders": [
            ("Owner", "wants this to take seconds."),
            ("Future users", "get a new similar case."),
            ("Expert", "wants confirmations to wait for review before becoming training data."),
        ],
        "pre": ["The diagnosis exists and the user is its owner, or a mechanic who opened it from a vehicle's history."],
        "trigger": "The user selects **Confirm real fault** on a result.",
        "main": [
            "The user selects **Confirm real fault**.",
            "The web app shows the suggested causes and a search over all active causes.",
            "The user picks the cause and may add repair date, mileage, cost and a note, then selects **Confirm**.",
            "The web app sends `PUT /api/v1/diagnoses/{id}/confirmation`.",
            "The API checks access and the rules: no mechanic confirmation exists yet for an owner, and mileage is not below the vehicle's last recorded value.",
            "In one transaction (Q-25) the API creates a `ServiceCase` with source `owner` or `mechanic`, links it with `CONFIRMED_CAUSE`, `RESOLVES`, `ON_VEHICLE` and `RECORDED_BY`, copies the diagnosis embedding, and stores the rank the confirmed cause had in the result.",
            "The case enters the review queue with status `pending` ([UC-44](uc-44.md)). It is already searchable as a similar case.",
            "The web app marks the diagnosis as confirmed and thanks the user.",
        ],
        "alt": [
            ("3a", "The real cause is not in the list", [
                "The user selects **Not listed** and describes the cause in a few words.",
                "The case is stored with status `needs-expert` and no `CONFIRMED_CAUSE`, and is not searchable until an expert links a cause.",
            ]),
            ("1a", "A mechanic confirms after an owner did", ["The mechanic's confirmation replaces the owner's: the old case is marked `superseded` and leaves the vector index."]),
        ],
        "exc": [
            ("E1", "A mechanic already confirmed", "An owner gets 409 with the mechanic's confirmed cause shown."),
            ("E2", "No access", "The API returns 404."),
            ("E3", "Mileage below last recorded", "The API returns 422 with the last value."),
        ],
        "post_ok": "A service case with the confirmed cause exists, is pending review and is found by similar-case search.",
        "post_min": "On error nothing is stored and the diagnosis stays open.",
        "seq": """
sequenceDiagram
    actor U as Owner
    participant W as Web app
    participant A as API
    participant G as Neo4j
    U->>W: Confirm real fault
    W->>A: GET suggested and active causes
    A-->>W: Causes
    U->>W: Pick cause, optional date, mileage, cost
    W->>A: PUT /api/v1/diagnoses/id/confirmation
    A->>G: Check access, earlier confirmations, mileage
    A->>G: Q-25 create ServiceCase, links, embedding, rank
    G-->>A: Case id
    A-->>W: 200 confirmed
    W-->>U: Confirmed badge
""",
        "act": """
flowchart TD
    S((Start)) --> A[Select Confirm real fault]
    A --> B{Access allowed?}
    B -- no --> X[404] --> E((End))
    B -- yes --> C{Mechanic already confirmed?}
    C -- yes, user is owner --> C1[409, show mechanic's cause] --> E
    C -- no --> D{Cause in list?}
    D -- no --> D1[Describe cause, status needs-expert] --> G
    D -- yes --> F[Pick cause, optional details]
    F --> M{Mileage valid?}
    M -- no --> M1[422 with last value] --> F
    M -- yes --> G[Store ServiceCase in one transaction]
    G --> H{Earlier owner confirmation?}
    H -- yes --> H1[Mark it superseded]
    H -- no --> I
    H1 --> I[Pending review, searchable if cause known]
    I --> J[Show confirmed] --> E
""",
        "impl": [
            ("Endpoints", "`PUT /api/v1/diagnoses/{id}/confirmation`"),
            ("Queries", "Q-25 confirm cause"),
            ("Screen", "Diagnosis result, Confirm dialog"),
        ],
        "tests": [
            ("Owner confirms the second suggested cause", "Case created, rank 2 stored, status pending, found by similar search"),
            ("Owner confirms after a mechanic did", "409"),
            ("Mechanic confirms after the owner did", "Owner's case superseded and removed from search"),
            ("Confirm with Not listed", "Case `needs-expert`, not in similar search"),
            ("Mileage below last recorded", "422"),
        ],
    },
    {
        "id": "UC-61",
        "name": "Accept the disclaimer before the first diagnosis",
        "actor": "Owner",
        "secondary": "Mechanic",
        "owner": "Vladimir",
        "priority": "Must",
        "req": ["FR-27"],
        "br": ["BR-16"],
        "goal": "A user acknowledges that results are recommendations, not a guarantee, before relying on them.",
        "stakeholders": [
            ("User", "wants to understand the limits of the tool once, without friction later."),
            ("Team", "wants a recorded acceptance of the current text."),
        ],
        "pre": ["The user is logged in and has not accepted the current disclaimer version."],
        "trigger": "The user opens **New diagnosis**, or the API answers `DISCLAIMER_REQUIRED`.",
        "main": [
            "The web app requests `GET /api/v1/disclaimer` and gets the current version and text in the user's language.",
            "The web app shows the text in a dialog with a checkbox **I understand** and **Accept**.",
            "The user ticks the checkbox and selects **Accept**.",
            "The web app sends `PUT /api/v1/me/disclaimer` with the version.",
            "The API stores the accepted version and time on the `User` node (Q-05).",
            "The web app continues to the diagnosis form.",
        ],
        "alt": [
            ("3a", "The user declines", ["The web app returns to the dashboard. Every feature except diagnosis stays available."]),
        ],
        "exc": [
            ("E1", "A newer version was published meanwhile", "The API returns 409. The web app shows the new text and repeats from step 2."),
        ],
        "post_ok": "The user's acceptance of the current version and its time are stored.",
        "post_min": "Without acceptance no diagnosis can be run.",
        "seq": """
sequenceDiagram
    actor U as Owner
    participant W as Web app
    participant A as API
    participant G as Neo4j
    U->>W: New diagnosis
    W->>A: GET /api/v1/disclaimer
    A-->>W: Version and text
    W-->>U: Disclaimer dialog
    U->>W: I understand, Accept
    W->>A: PUT /api/v1/me/disclaimer
    A->>G: Q-05 store version and time
    A-->>W: 204
    W-->>U: Diagnosis form
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open New diagnosis]
    A --> B{Current version accepted?}
    B -- yes --> F[Diagnosis form] --> E((End))
    B -- no --> C[Show disclaimer]
    C --> D{Accept?}
    D -- no --> D1[Back to dashboard] --> E
    D -- yes --> G{Still current version?}
    G -- no --> C
    G -- yes --> H[Store acceptance] --> F
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/disclaimer`, `PUT /api/v1/me/disclaimer`"),
            ("Queries", "Q-05 store disclaimer acceptance"),
            ("Screen", "Disclaimer dialog"),
        ],
        "tests": [
            ("New user opens New diagnosis", "Dialog shown, form after acceptance"),
            ("Accept button without the checkbox", "Disabled"),
            ("Publish version 2, then open New diagnosis", "Dialog shown again"),
            ("Accept an outdated version", "409"),
        ],
    },
]
