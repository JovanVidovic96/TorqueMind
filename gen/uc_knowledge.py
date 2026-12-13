UCS = [
    {
        "id": "UC-25",
        "name": "Look up a DTC code",
        "actor": "Any registered user",
        "owner": "Vladimir",
        "priority": "Must",
        "req": ["FR-30", "NFR-09"],
        "br": ["BR-05", "BR-12"],
        "goal": "A user finds out what a fault code means and what usually causes it.",
        "stakeholders": [
            ("Owner", "has a code from a reader and wants to know how serious it is."),
            ("Mechanic", "wants the causes ordered by how often they produce the code."),
        ],
        "pre": ["The user is logged in."],
        "trigger": "The user types a code in **Code lookup** or selects a code anywhere in the app.",
        "main": [
            "The user enters a code, for example `p0420`.",
            "The web app requests `GET /api/v1/dtc/P0420`.",
            "The API validates the format and loads the code with Q-30: description in the user's language, severity 1 to 5, system, the causes it indicates with their probability, the components of those causes, and related symptoms.",
            "The web app shows the code, a severity label, and the causes ordered by probability.",
            "The user may select **Diagnose with this code**, which opens [UC-20](uc-20.md) with the code filled in.",
        ],
        "alt": [
            ("3a", "Valid format but not in the knowledge base", [
                "The API returns 404 with what the code structure says: P for powertrain, 0 for a generic code, 1 for a manufacturer code, and the subsystem from the third character.",
                "The web app shows that explanation and suggests a diagnosis with symptoms.",
            ]),
        ],
        "exc": [
            ("E1", "Invalid format", "The API returns 422. The web app shows the expected format, for example `P0300`."),
            ("E2", "Archived code", "Users other than experts and admins get the same answer as 3a."),
        ],
        "post_ok": "The user has seen the code's meaning and likely causes.",
        "post_min": "Nothing is changed.",
        "seq": """
sequenceDiagram
    actor U as User
    participant W as Web app
    participant A as API
    participant G as Neo4j
    U->>W: Enter p0420
    W->>A: GET /api/v1/dtc/P0420
    A->>A: Upper case, validate format
    A->>G: Q-30 code, causes, components, symptoms
    G-->>A: Code details
    A-->>W: Details in user's language
    W-->>U: Severity, causes by probability
    U->>W: Diagnose with this code
    W->>W: UC-20 with code filled in
""",
        "act": """
flowchart TD
    S((Start)) --> A[Enter code]
    A --> B{Format valid?}
    B -- no --> B1[Show expected format] --> A
    B -- yes --> C{In knowledge base and active?}
    C -- no --> C1[Explain code structure, suggest diagnosis] --> E((End))
    C -- yes --> D[Show severity and causes]
    D --> F{Diagnose with this code?}
    F -- yes --> G[UC-20 prefilled] --> E
    F -- no --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/dtc/{code}`"),
            ("Queries", "Q-30 code lookup"),
            ("Screen", "Code lookup"),
        ],
        "tests": [
            ("Look up `p0420`", "Normalized to `P0420`, causes ordered by probability"),
            ("Look up `P0999` not in the knowledge base", "404 with structure explanation"),
            ("Look up `X1234`", "422"),
            ("Look up an archived code as an owner", "Same as unknown"),
        ],
    },
    {
        "id": "UC-26",
        "name": "Browse the knowledge base",
        "actor": "Any registered user",
        "owner": "Vladimir",
        "priority": "Should",
        "req": ["FR-31", "NFR-09"],
        "br": ["BR-12"],
        "goal": "A user explores faults by system, component or cause to learn what can go wrong.",
        "stakeholders": [("Owner", "wants to understand a problem without a specific code."), ("Expert", "wants to see the knowledge base the way users see it.")],
        "pre": ["The user is logged in."],
        "trigger": "The user opens **Knowledge base**.",
        "main": [
            "The user opens **Knowledge base**.",
            "The web app requests `GET /api/v1/kb/systems` and shows systems such as ignition, fuel, air intake, exhaust, cooling, EGR and turbo, with the number of causes in each.",
            "The user picks a system. The web app requests `GET /api/v1/kb/systems/{system}/causes` (Q-31).",
            "The user opens a cause. The web app requests `GET /api/v1/kb/causes/{id}`.",
            "The web app shows the cause: description, symptoms by weight, codes that indicate it, affected components, solutions with cost and time, and engines prone to it.",
        ],
        "alt": [
            ("2a", "Search", [
                "The user types words such as `trza na leru`.",
                "The web app requests `GET /api/v1/kb/search?q=`. The API uses the full-text index over symptoms, causes and codes in both languages.",
                "The user opens a result at step 5.",
            ]),
        ],
        "exc": [
            ("E1", "Archived cause", "Users other than experts and admins get 404."),
        ],
        "post_ok": "The user has seen the items they looked for.",
        "post_min": "Nothing is changed. Archived items stay hidden from ordinary users.",
        "seq": """
sequenceDiagram
    actor U as User
    participant W as Web app
    participant A as API
    participant G as Neo4j
    U->>W: Open Knowledge base
    W->>A: GET /api/v1/kb/systems
    A->>G: Systems with cause counts
    A-->>W: Systems
    U->>W: Pick system
    W->>A: GET /api/v1/kb/systems/system/causes
    A->>G: Q-31 causes in system
    A-->>W: Causes
    U->>W: Open cause
    W->>A: GET /api/v1/kb/causes/id
    A->>G: Cause with symptoms, codes, parts, solutions, engines
    A-->>W: Cause detail
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open Knowledge base]
    A --> B{Search or browse?}
    B -- search --> C[Full-text search] --> D[Pick result]
    B -- browse --> F[Pick system] --> G[Pick cause] --> D
    D --> H{Archived and user not expert?}
    H -- yes --> X[404] --> E((End))
    H -- no --> I[Show cause detail] --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/kb/systems`, `GET /api/v1/kb/systems/{system}/causes`, `GET /api/v1/kb/causes/{id}`, `GET /api/v1/kb/search?q=`"),
            ("Queries", "Q-31 causes by system, Q-32 full-text search"),
            ("Screen", "Knowledge base"),
        ],
        "tests": [
            ("Open ignition", "Causes listed with counts matching the graph"),
            ("Search `trza na leru`", "Rough idle and misfire related items first"),
            ("Search `kocnica`", "Matches `kočnica`"),
            ("Open an archived cause as an owner", "404"),
        ],
    },
    {
        "id": "UC-40",
        "name": "Manage the vehicle catalog",
        "actor": "Expert",
        "secondary": "Admin",
        "owner": "Vladimir",
        "priority": "Must",
        "req": ["FR-33", "NFR-15", "NFR-17"],
        "br": ["BR-12"],
        "goal": "An expert keeps manufacturers, models and engines correct, so users can pick their exact car.",
        "stakeholders": [
            ("Owner", "wants their car in the lists."),
            ("Diagnosis engine", "depends on correct model to engine links and engine faults."),
        ],
        "pre": ["The user has the `expert` or `admin` role."],
        "trigger": "The expert opens **Admin, Catalog**.",
        "main": [
            "The expert opens **Catalog** and picks a type: manufacturer, model or engine.",
            "The web app lists items of that type with search.",
            "The expert selects **New** or an item to edit and fills in the form. Manufacturer: name, country. Model: manufacturer, name, generation, years. Engine: code, family, fuel, displacement, power, aspiration.",
            "The web app sends `POST /api/v1/admin/catalog/{type}` or `PATCH /api/v1/admin/catalog/{type}/{id}`.",
            "The API validates: required fields, `yearFrom` not after `yearTo`, unique manufacturer name, unique model name and generation per manufacturer, unique engine code.",
            "The API saves the item and its relationship to the parent (`MAKES` for a model) with Q-40 and writes an audit record.",
            "The web app shows the saved item. Engines are attached to models with years in [UC-43](uc-43.md).",
        ],
        "alt": [
            ("3a", "Archive an item", [
                "The expert selects **Archive**.",
                "If nothing refers to the item, the API deletes it. Otherwise it sets `archived` to true, which hides it from pickers but keeps history intact.",
            ]),
            ("3b", "Restore an archived item", ["The expert filters by archived and selects **Restore**."]),
        ],
        "exc": [
            ("E1", "Duplicate", "The API returns 409 naming the existing item."),
            ("E2", "Invalid years or values", "The API returns 422 with field errors."),
            ("E3", "Wrong role", "The API returns 403."),
        ],
        "post_ok": "The catalog item is saved or archived, and the change is audited.",
        "post_min": "Invalid input changes nothing. History that refers to an item is never deleted.",
        "seq": """
sequenceDiagram
    actor Ex as Expert
    participant W as Web app
    participant A as API
    participant G as Neo4j
    Ex->>W: Catalog, pick type
    W->>A: GET /api/v1/admin/catalog/type
    A->>G: List items
    A-->>W: Items
    Ex->>W: New or edit, Save
    W->>A: POST or PATCH /api/v1/admin/catalog/type
    A->>A: Validate, check role
    A->>G: Q-40 merge item and parent link
    G-->>A: Item
    A->>A: Audit record
    A-->>W: Saved item
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open Catalog, pick type]
    A --> B{Action}
    B -- new or edit --> C[Fill form]
    C --> D{Valid and unique?}
    D -- invalid --> D1[422 field errors] --> C
    D -- duplicate --> D2[409 existing item] --> C
    D -- yes --> F[Save with parent link, audit] --> E((End))
    B -- archive --> G{Referenced anywhere?}
    G -- no --> G1[Delete] --> E
    G -- yes --> G2[Set archived, audit] --> E
    B -- restore --> H[Clear archived, audit] --> E
""",
        "impl": [
            ("Endpoints", "`GET`, `POST`, `PATCH`, `DELETE /api/v1/admin/catalog/{type}`"),
            ("Queries", "Q-40 catalog item upsert and archive"),
            ("Screen", "Admin, Catalog"),
        ],
        "tests": [
            ("Create Golf generation 8", "Saved with `MAKES` from Volkswagen"),
            ("Create a second Golf 7", "409"),
            ("Model with `yearFrom` 2020 and `yearTo` 2012", "422"),
            ("Archive an engine used by vehicles", "Archived, still linked to those vehicles, hidden in Add vehicle"),
            ("Call as owner", "403"),
        ],
    },
    {
        "id": "UC-41",
        "name": "Manage DTC codes",
        "actor": "Expert",
        "secondary": "Admin",
        "owner": "Vladimir",
        "priority": "Must",
        "req": ["FR-34", "NFR-15", "NFR-17"],
        "br": ["BR-05", "BR-12"],
        "goal": "An expert keeps fault codes complete and correctly described in both languages.",
        "stakeholders": [("User", "wants accurate meanings in their language."), ("Diagnosis engine", "needs codes to exist so they can point to causes.")],
        "pre": ["The user has the `expert` or `admin` role."],
        "trigger": "The expert opens **Admin, Fault codes**.",
        "main": [
            "The expert opens **Fault codes** and searches or selects **New**.",
            "The expert fills in code, English and Serbian description, severity 1 to 5, system and whether it is a generic code.",
            "The web app sends `POST /api/v1/admin/dtc` or `PATCH /api/v1/admin/dtc/{code}`.",
            "The API validates: format `^[PBCU][0-3][0-9A-F]{3}$`, English description present, severity in range, code unique.",
            "The API saves the code with Q-41 and writes an audit record.",
            "The web app shows the code. Links to causes are added in [UC-43](uc-43.md).",
        ],
        "alt": [
            ("1a", "Import from CSV", [
                "The expert uploads a CSV file with the same columns.",
                "The API validates every row in a dry run and returns a report: new, changed, invalid rows.",
                "The expert confirms. The API imports valid rows in one transaction and writes one audit record.",
            ]),
            ("1b", "Archive a code", ["As in [UC-40](uc-40.md), alternative 3a."]),
        ],
        "exc": [
            ("E1", "Invalid code or fields", "The API returns 422 with field errors, or row errors for an import."),
            ("E2", "Duplicate code", "The API returns 409."),
        ],
        "post_ok": "The code is saved, imported or archived, and audited.",
        "post_min": "A failed import changes nothing.",
        "seq": """
sequenceDiagram
    actor Ex as Expert
    participant W as Web app
    participant A as API
    participant G as Neo4j
    Ex->>W: New code, Save
    W->>A: POST /api/v1/admin/dtc
    A->>A: Validate format and fields
    A->>G: Q-41 create code
    G-->>A: Code
    A->>A: Audit record
    A-->>W: 201 Code
    Ex->>W: Upload CSV
    W->>A: POST /api/v1/admin/dtc/import?dryRun=true
    A-->>W: Report of new, changed, invalid rows
    Ex->>W: Confirm import
    W->>A: POST /api/v1/admin/dtc/import
    A->>G: Q-41 import valid rows in one transaction
    A-->>W: Import done
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open Fault codes]
    A --> B{Action}
    B -- single --> C[Fill form]
    C --> D{Valid and unique?}
    D -- no --> D1[Errors] --> C
    D -- yes --> F[Save, audit] --> E((End))
    B -- import --> G[Upload CSV, dry run]
    G --> H[Report new, changed, invalid]
    H --> I{Confirm?}
    I -- no --> E
    I -- yes --> J[Import valid rows in one transaction] --> E
    B -- archive --> K[Archive or delete as in UC-40] --> E
""",
        "impl": [
            ("Endpoints", "`GET`, `POST`, `PATCH`, `DELETE /api/v1/admin/dtc`, `POST /api/v1/admin/dtc/import?dryRun=`"),
            ("Queries", "Q-41 code upsert and import"),
            ("Screen", "Admin, Fault codes"),
        ],
        "tests": [
            ("Create `P0171` with both descriptions", "Saved and visible in Code lookup"),
            ("Create `p0171` again", "409 after normalization"),
            ("Import a CSV with 50 valid and 2 invalid rows", "Dry run shows 2 errors, import saves 50"),
            ("Create a code without English text", "422"),
        ],
    },
    {
        "id": "UC-42",
        "name": "Manage symptoms, causes, components and solutions",
        "actor": "Expert",
        "secondary": "Admin",
        "owner": "Vladimir",
        "priority": "Must",
        "req": ["FR-35", "NFR-09", "NFR-17"],
        "br": ["BR-12"],
        "goal": "An expert writes and maintains the knowledge items that diagnoses are built from.",
        "stakeholders": [
            ("User", "wants clear, correct texts and realistic costs."),
            ("ML owner", "needs to know when a new cause appears, because the network cannot predict it until retrained."),
        ],
        "pre": ["The user has the `expert` or `admin` role."],
        "trigger": "The expert opens **Admin, Knowledge base**.",
        "main": [
            "The expert picks a type: symptom, cause, component or solution, and searches or selects **New**.",
            "The expert fills in the form. Every type has English and Serbian text and a system. A solution also has steps, difficulty, cost range in RSD and time in hours.",
            "The web app sends `POST /api/v1/admin/kb/{type}` or `PATCH /api/v1/admin/kb/{type}/{id}`.",
            "The API validates: English text present, minimum cost not above maximum, time above zero.",
            "The API saves the item with Q-42 and writes an audit record.",
            "For a new cause, the API marks it `notInModel`. The diagnosis engine can rank it from the graph and similar cases, but not from the network, until a model version trained with it is active.",
            "The web app shows the item with a link to manage its relationships ([UC-43](uc-43.md)).",
        ],
        "alt": [
            ("1a", "Archive an item", [
                "As in [UC-40](uc-40.md), alternative 3a.",
                "An archived cause is removed from new diagnosis results at once, even if the active model still predicts it.",
            ]),
        ],
        "exc": [
            ("E1", "Invalid fields", "The API returns 422 with field errors."),
            ("E2", "Wrong role", "The API returns 403."),
        ],
        "post_ok": "The item is saved or archived and audited. New causes are flagged for the next training run.",
        "post_min": "Invalid input changes nothing.",
        "seq": """
sequenceDiagram
    actor Ex as Expert
    participant W as Web app
    participant A as API
    participant G as Neo4j
    Ex->>W: Pick type, New or edit, Save
    W->>A: POST or PATCH /api/v1/admin/kb/type
    A->>A: Validate, check role
    A->>G: Q-42 save item
    opt New cause
        A->>G: Set notInModel
    end
    A->>A: Audit record
    A-->>W: Saved item
    W-->>Ex: Item with Links tab
""",
        "act": """
flowchart TD
    S((Start)) --> A[Pick type]
    A --> B{Action}
    B -- new or edit --> C[Fill English and Serbian fields]
    C --> D{Valid?}
    D -- no --> D1[422] --> C
    D -- yes --> F[Save, audit]
    F --> G{New cause?}
    G -- yes --> G1[Mark notInModel]
    G -- no --> H
    G1 --> H[Open Links tab, UC-43] --> E((End))
    B -- archive --> I{Referenced?}
    I -- no --> I1[Delete] --> E
    I -- yes --> I2[Archive, hide from new results] --> E
""",
        "impl": [
            ("Endpoints", "`GET`, `POST`, `PATCH`, `DELETE /api/v1/admin/kb/{type}`"),
            ("Queries", "Q-42 knowledge item upsert and archive"),
            ("Screen", "Admin, Knowledge base"),
        ],
        "tests": [
            ("Create a cause", "Saved with `notInModel` true"),
            ("Solution with minimum cost 20,000 and maximum 5,000", "422"),
            ("Archive a cause that appears in diagnoses", "Archived, absent from new results, old results unchanged"),
            ("Create a symptom with only Serbian text", "422"),
        ],
    },
    {
        "id": "UC-43",
        "name": "Link knowledge base items",
        "actor": "Expert",
        "secondary": "Admin",
        "owner": "Vladimir",
        "priority": "Must",
        "req": ["FR-36", "NFR-17"],
        "br": ["BR-06"],
        "goal": "An expert connects codes, symptoms, causes, components, solutions and engines, with weights that the diagnosis engine uses.",
        "stakeholders": [
            ("Diagnosis engine", "scores causes from these links and their attributes."),
            ("Course professor", "sees typed relationships with properties, the core of the graph model."),
        ],
        "pre": ["The user has the `expert` or `admin` role.", "Both items exist and are active."],
        "trigger": "The expert opens the **Links** tab of an item.",
        "main": [
            "The expert opens **Links** and selects **Add link**.",
            "The web app offers only the link types valid for this item: `INDICATES` (code to cause, probability), `SHOWS` (cause to symptom, weight), `AFFECTS` (cause to component), `FIXED_BY` (cause to solution, priority), `PRONE_TO` (engine to cause, frequency), `HAS_ENGINE` (model to engine, years), `HAS_COMPONENT` (engine to component).",
            "The expert picks the type, searches the target and enters the attributes.",
            "The web app sends `POST /api/v1/admin/kb/links`.",
            "The API validates the endpoints for that type and the attribute ranges. For `INDICATES` it checks that the code's probabilities stay at most 1.",
            "The API merges the relationship and sets its attributes with Q-43, then writes an audit record.",
            "The web app shows the link in the list.",
        ],
        "alt": [
            ("3a", "The link already exists", ["The API updates its attributes instead of creating a second one, and the web app shows it as edited."]),
            ("1a", "Remove a link", ["The expert selects **Remove** and confirms. The API deletes the relationship and audits it. Past diagnoses keep their stored scores."]),
        ],
        "exc": [
            ("E1", "Probabilities over 1", "The API returns 422 with the current sum and the most that can be added."),
            ("E2", "Invalid type for these items", "The API returns 422."),
            ("E3", "Target archived", "The API returns 422."),
        ],
        "post_ok": "The relationship exists with valid attributes and is audited. The next diagnosis uses it.",
        "post_min": "Invalid links are never stored.",
        "seq": """
sequenceDiagram
    actor Ex as Expert
    participant W as Web app
    participant A as API
    participant G as Neo4j
    Ex->>W: Add link, type, target, attributes
    W->>A: POST /api/v1/admin/kb/links
    A->>A: Validate type and ranges
    opt INDICATES
        A->>G: Sum probabilities for the code
        G-->>A: Current sum
    end
    A->>G: Q-43 merge relationship, set attributes
    A->>A: Audit record
    A-->>W: Link
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open Links tab]
    A --> B{Add or remove?}
    B -- remove --> R[Confirm, delete, audit] --> E((End))
    B -- add --> C[Pick type, target, attributes]
    C --> D{Valid type, target active, ranges OK?}
    D -- no --> D1[422] --> C
    D -- yes --> F{INDICATES?}
    F -- yes --> G{Sum stays at most 1?}
    G -- no --> G1[422 with current sum] --> C
    G -- yes --> H
    F -- no --> H{Link exists?}
    H -- yes --> H1[Update attributes]
    H -- no --> H2[Create link]
    H1 --> I[Audit] --> E
    H2 --> I
""",
        "impl": [
            ("Endpoints", "`POST /api/v1/admin/kb/links`, `DELETE /api/v1/admin/kb/links/{id}`"),
            ("Queries", "Q-43 merge link with probability check"),
            ("Screen", "Admin, Knowledge base, Links tab"),
        ],
        "tests": [
            ("Link `P0420` to worn catalyst with 0.6, then rear oxygen sensor with 0.3", "Both stored, sum 0.9"),
            ("Add a third link with 0.2", "422 with sum 0.9"),
            ("Add the same link again with 0.5", "Existing link updated"),
            ("Link a symptom to a solution", "422"),
        ],
    },
]
