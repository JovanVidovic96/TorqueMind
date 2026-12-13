UCS = [
    {
        "id": "UC-50",
        "name": "Manage training examples",
        "actor": "Expert",
        "secondary": "Admin",
        "owner": "Jovan",
        "priority": "Must",
        "req": ["FR-41", "NFR-14"],
        "br": ["BR-12"],
        "goal": "An expert builds the labelled dataset the neural network learns from: 30 to 50 phrasings per cause.",
        "stakeholders": [
            ("ML owner", "wants enough varied examples per cause, in the way real people write."),
            ("Admin", "wants every example traceable to its source."),
        ],
        "pre": ["The user has the `expert` or `admin` role."],
        "trigger": "The expert opens **Training data**.",
        "main": [
            "The expert opens **Training data**. The web app shows counts per cause, with causes under 30 examples highlighted.",
            "The expert filters by cause, source (`manual`, `nhtsa`, `app`) or status and selects **New**.",
            "The expert writes the symptom text the way a driver would, adds typical codes and an optional engine family, and picks the cause.",
            "The web app sends `POST /api/v1/training-examples`.",
            "The API validates: text of 10 to 1,000 characters, cause active, no identical normalized text for the same cause.",
            "The API stores the `TrainingExample` with source `manual`, status `approved` and `LABELED_AS` the cause (Q-50).",
            "The web app updates the counts.",
        ],
        "alt": [
            ("2a", "Import a file", [
                "The expert uploads CSV or JSONL with text, codes, engine family, cause key and source.",
                "The API validates in a dry run and reports new, duplicate and invalid rows.",
                "The expert confirms. Valid rows are stored in one transaction.",
            ]),
            ("2b", "Edit, relabel or exclude", ["The expert changes an example or sets it to `excluded`. Excluded examples stay for audit but never reach training."]),
        ],
        "exc": [
            ("E1", "Invalid input", "The API returns 422."),
            ("E2", "Duplicate", "The API returns 409 with the existing example."),
        ],
        "post_ok": "The example is stored, labelled and counted for its cause.",
        "post_min": "Invalid or duplicate examples are never stored.",
        "seq": """
sequenceDiagram
    actor Ex as Expert
    participant W as Web app
    participant A as API
    participant G as Neo4j
    Ex->>W: Training data
    W->>A: GET /api/v1/training-examples/summary
    A->>G: Count examples per cause
    A-->>W: Counts
    Ex->>W: New example, Save
    W->>A: POST /api/v1/training-examples
    A->>A: Validate, normalize
    A->>G: Duplicate check
    A->>G: Q-50 create TrainingExample, LABELED_AS
    A-->>W: 201 Example
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open Training data]
    A --> B{Action}
    B -- new --> C[Write text, codes, cause]
    C --> D{Valid?}
    D -- no --> D1[422] --> C
    D -- yes --> F{Duplicate?}
    F -- yes --> F1[409] --> C
    F -- no --> G[Store approved example] --> H[Update counts] --> E((End))
    B -- import --> I[Upload file, dry run report]
    I --> J{Confirm?}
    J -- no --> E
    J -- yes --> K[Store valid rows] --> H
    B -- edit or exclude --> L[Save change] --> H
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/training-examples`, `GET /api/v1/training-examples/summary`, `POST`, `PATCH /api/v1/training-examples`, `POST /api/v1/training-examples/import?dryRun=`"),
            ("Queries", "Q-50 training examples"),
            ("Screen", "Admin, Training data"),
        ],
        "tests": [
            ("Create an example", "Stored as manual and approved, count rises"),
            ("Create the same text with different case and spaces", "409"),
            ("Import 200 rows with 5 invalid", "195 stored"),
            ("Exclude an example, then export the dataset", "Example not exported"),
        ],
    },
    {
        "id": "UC-51",
        "name": "Train a model version",
        "actor": "Admin",
        "secondary": "Training script, MLflow",
        "owner": "Jovan",
        "priority": "Must",
        "req": ["FR-42", "NFR-13", "NFR-14"],
        "br": ["BR-10"],
        "goal": "An admin trains a new neural network version from the approved examples and registers it with its metrics.",
        "stakeholders": [
            ("Admin", "wants a repeatable command that produces a comparable result."),
            ("Course and team", "want every run reproducible: same data and seed give the same model."),
        ],
        "pre": [
            "The user has the `admin` role and a machine with the training environment.",
            "At least two causes have at least 10 approved examples each.",
        ],
        "trigger": "The admin decides to train, for example after a batch of reviewed cases.",
        "main": [
            "The admin runs `tm-train export`. The script calls `GET /api/v1/admin/ml/dataset`, which returns approved examples and active causes (Q-50), and saves a snapshot file with its hash.",
            "The admin runs `tm-train fit --config configs/default.yaml`.",
            "The script splits the data 70 / 15 / 15 into training, validation and test sets, stratified by cause, with a fixed seed. Causes under 10 examples are left out and listed.",
            "The script trains the baseline (TF-IDF and logistic regression), then the network: the frozen encoder produces embeddings and the classifier is trained with early stopping on validation loss.",
            "The script evaluates both on the test set: top-1 and top-3 accuracy, macro F1, a per-cause report and the most confused cause pairs.",
            "The script logs parameters, metrics, data hash, seed and library versions to MLflow and writes the artifact: weights, label map and config.",
            "The admin runs `tm-train register`. The script calls `POST /api/v1/admin/model-versions` with metrics and artifact location, and the API creates a `ModelVersion` with status `candidate` (Q-51).",
            "The version appears in **Model versions** ([UC-52](uc-52.md)).",
        ],
        "alt": [
            ("4a", "A supported GPU is present", ["The script trains on the GPU. Results with the same seed stay within normal numeric tolerance of CPU results."]),
        ],
        "exc": [
            ("E1", "Not enough data", "The script stops before training and prints which causes need examples. Nothing is registered."),
            ("E2", "Training fails or diverges", "The script stops, keeps the MLflow run marked failed and registers nothing."),
            ("E3", "Registration fails", "The artifact stays on disk. `tm-train register` can be run again."),
        ],
        "post_ok": "A candidate model version exists with its metrics, data hash and artifact, comparable to earlier versions.",
        "post_min": "A failed run never creates a model version or changes the active one.",
        "seq": """
sequenceDiagram
    actor Ad as Admin
    participant T as Training script
    participant A as API
    participant G as Neo4j
    participant F as MLflow
    Ad->>T: tm-train export
    T->>A: GET /api/v1/admin/ml/dataset
    A->>G: Q-50 approved examples, active causes
    A-->>T: Dataset
    T->>T: Save snapshot and hash
    Ad->>T: tm-train fit
    T->>T: Stratified split with seed
    T->>T: Train baseline and network
    T->>T: Evaluate on test set
    T->>F: Log params, metrics, hash, artifact
    Ad->>T: tm-train register
    T->>A: POST /api/v1/admin/model-versions
    A->>G: Q-51 create ModelVersion candidate
    A-->>T: Version id
""",
        "act": """
flowchart TD
    S((Start)) --> A[Export dataset snapshot]
    A --> B{Two or more causes with 10 examples?}
    B -- no --> B1[Stop, list missing causes] --> E((End))
    B -- yes --> C[Stratified split, fixed seed]
    C --> D[Train baseline]
    D --> F{GPU available?}
    F -- yes --> F1[Train network on GPU]
    F -- no --> F2[Train network on CPU]
    F1 --> G{Training succeeded?}
    F2 --> G
    G -- no --> G1[Mark run failed] --> E
    G -- yes --> H[Evaluate, log to MLflow, write artifact]
    H --> I{Register OK?}
    I -- no --> I1[Keep artifact, retry later] --> E
    I -- yes --> J[Candidate version listed] --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/admin/ml/dataset`, `POST /api/v1/admin/model-versions`"),
            ("Queries", "Q-50 dataset export, Q-51 model versions"),
            ("Tools", "`tm-train` command in the `ml` folder, MLflow tracking server on the admin's machine"),
        ],
        "tests": [
            ("Train twice on the same snapshot and seed on CPU", "Same metrics"),
            ("Dataset with one cause only", "Stops before training"),
            ("Register a run", "Candidate version with metrics and data hash"),
            ("Cause with 8 examples", "Left out of training and listed"),
        ],
    },
    {
        "id": "UC-52",
        "name": "Evaluate and activate a model version",
        "actor": "Admin",
        "secondary": "ML service",
        "owner": "Jovan",
        "priority": "Must",
        "req": ["FR-43", "NFR-13", "NFR-17"],
        "br": ["BR-11"],
        "goal": "An admin compares a candidate with the active version and makes it live, or rolls back.",
        "stakeholders": [
            ("Users", "want results never to get worse after an update."),
            ("Admin", "wants a safe switch and a quick way back."),
        ],
        "pre": ["The user has the `admin` role.", "At least one candidate or retired version exists."],
        "trigger": "The admin opens **Model versions**.",
        "main": [
            "The admin opens **Model versions**. The web app lists versions with top-1, top-3 and macro F1, the baseline and the active version for comparison.",
            "The admin opens a candidate: per-cause metrics, most confused pairs and which causes it covers.",
            "The admin selects **Activate**.",
            "The web app sends `POST /api/v1/admin/model-versions/{id}/activate`.",
            "The API checks the thresholds: top-3 accuracy at least 70% and better than the baseline.",
            "The API asks the ML service to load the version. The ML service loads it and runs a smoke test on fixed examples.",
            "On success, the API makes the version `active` and the previous one `retired`, and updates the causes' `notInModel` flags from the version's label map, in one transaction (Q-51). It writes an audit record.",
            "New diagnoses use the new version and store it in `PRODUCED_BY`.",
        ],
        "alt": [
            ("5a", "Thresholds not met", [
                "The web app offers **Activate anyway** with a required reason.",
                "The API stores the reason with the activation and continues at step 6.",
            ]),
            ("3a", "Roll back", ["The admin activates a retired version. The flow is the same from step 4."]),
        ],
        "exc": [
            ("E1", "Smoke test or loading fails", "The ML service keeps the current version. The API returns 502 and nothing changes."),
            ("E2", "Thresholds not met and no reason", "The API returns 422."),
        ],
        "post_ok": "Exactly one version is active, the switch is audited and diagnoses use it.",
        "post_min": "On any failure the previously active version keeps serving.",
        "seq": """
sequenceDiagram
    actor Ad as Admin
    participant W as Web app
    participant A as API
    participant M as ML service
    participant G as Neo4j
    Ad->>W: Model versions
    W->>A: GET /api/v1/admin/model-versions
    A->>G: Versions with metrics
    A-->>W: List
    Ad->>W: Activate candidate
    W->>A: POST /api/v1/admin/model-versions/id/activate
    A->>A: Check thresholds or reason
    A->>M: Load version
    M->>M: Load artifact, smoke test
    M-->>A: Ready
    A->>G: Q-51 set active, retire previous, update notInModel
    A->>A: Audit record
    A-->>W: Active version
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open Model versions]
    A --> B[Open candidate or retired version]
    B --> C[Activate]
    C --> D{Thresholds met?}
    D -- no --> D1{Reason given?}
    D1 -- no --> D2[422] --> B
    D1 -- yes --> F
    D -- yes --> F[ML service loads and smoke-tests]
    F --> G{OK?}
    G -- no --> G1[502, old version keeps serving] --> E((End))
    G -- yes --> H[Activate, retire previous, update causes, audit] --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/admin/model-versions`, `GET /api/v1/admin/model-versions/{id}`, `POST /api/v1/admin/model-versions/{id}/activate`; ML service `POST /admin/load`"),
            ("Queries", "Q-51 model versions"),
            ("Screen", "Admin, Model versions"),
        ],
        "tests": [
            ("Activate a candidate with top-3 of 0.78 and better than baseline", "Active, previous retired, diagnoses use it"),
            ("Activate a candidate with 0.62 without reason", "422"),
            ("Same with a reason", "Active, reason in audit"),
            ("Corrupt artifact", "502, old version still answers"),
            ("Roll back to the previous version", "Previous active again"),
        ],
    },
    {
        "id": "UC-53",
        "name": "View model performance over time",
        "actor": "Admin",
        "owner": "Jovan",
        "priority": "Could",
        "req": ["FR-44"],
        "br": [],
        "goal": "An admin sees whether the model gets better with each version and how it does on real confirmed cases.",
        "stakeholders": [("Admin and team", "want evidence that retraining on app data helps."), ("Course", "sees aggregation over versions and time.")],
        "pre": ["The user has the `admin` role."],
        "trigger": "The admin opens **Model performance**.",
        "main": [
            "The admin opens **Model performance**.",
            "The web app requests `GET /api/v1/admin/ml/performance`.",
            "The API runs Q-52: offline metrics per version, and live metrics per version from confirmed diagnoses: number of confirmations and the share where the confirmed cause was ranked in the top 3, per week.",
            "The web app shows a chart of offline and live top-3 accuracy per version, a weekly trend and a table of causes with the weakest live accuracy.",
        ],
        "alt": [("3a", "Fewer than 20 confirmations for a version", ["The live value is shown as not enough data."])],
        "exc": [("E1", "Wrong role", "The API returns 403.")],
        "post_ok": "The admin has seen offline and live performance. Nothing is changed.",
        "post_min": "Nothing is changed.",
        "seq": """
sequenceDiagram
    actor Ad as Admin
    participant W as Web app
    participant A as API
    participant G as Neo4j
    Ad->>W: Model performance
    W->>A: GET /api/v1/admin/ml/performance
    A->>G: Q-52 offline and live metrics per version
    G-->>A: Aggregates
    A-->>W: Metrics
    W-->>Ad: Charts and weakest causes
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open Model performance]
    A --> B{Admin?}
    B -- no --> X[403] --> E((End))
    B -- yes --> C[Offline and live metrics per version]
    C --> D{20 or more confirmations?}
    D -- yes --> F[Show live value]
    D -- no --> F1[Show not enough data]
    F --> G[Charts and weakest causes] --> E
    F1 --> G
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/admin/ml/performance`"),
            ("Queries", "Q-52 model performance"),
            ("Screen", "Admin, Model performance"),
        ],
        "tests": [
            ("Two versions with confirmations", "Both offline and live values shown"),
            ("Version with 5 confirmations", "Live value shown as not enough data"),
            ("Expert opens the page", "403"),
        ],
    },
]
