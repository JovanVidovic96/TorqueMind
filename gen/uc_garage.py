UCS = [
    {
        "id": "UC-10",
        "name": "Add a vehicle manually",
        "actor": "Owner",
        "owner": "Vladimir",
        "priority": "Must",
        "req": ["FR-10"],
        "br": ["BR-04"],
        "goal": "An owner adds their car to the garage, so diagnoses can use its exact engine.",
        "stakeholders": [
            ("Owner", "wants to pick the car in a few clicks without knowing engine codes."),
            ("Diagnosis engine", "needs the exact engine to apply its typical faults."),
        ],
        "pre": ["The user is logged in.", "The vehicle catalog contains the car's model and engine."],
        "trigger": "The owner selects **Add vehicle** in **Garage**.",
        "main": [
            "The owner selects **Add vehicle**.",
            "The web app loads manufacturers with `GET /api/v1/catalog/manufacturers`.",
            "The owner picks the manufacturer and model year.",
            "The web app loads the models built in that year, then the engines offered in the chosen model in that year (Q-11).",
            "The owner picks model and engine and may enter plate, mileage and a nickname.",
            "The web app sends `POST /api/v1/vehicles`.",
            "The API validates the input: the engine is offered in that model in that year, the plate matches the Serbian format, mileage is 0 to 2,000,000 km.",
            "The API creates the `Vehicle` with `IS_MODEL`, `POWERED_BY` and `OWNS` (with `since`) in one transaction (Q-10).",
            "The web app shows the new vehicle in the garage.",
        ],
        "alt": [
            ("1a", "The owner has the VIN at hand", ["The owner selects **Add by VIN**. The flow continues in [UC-11](uc-11.md)."]),
            ("4a", "The car is not in the catalog", ["The owner selects **My car is not listed**.", "The web app shows the supported models and explains that diagnosis without a vehicle is still possible."]),
        ],
        "exc": [
            ("E1", "Engine not offered in that model and year", "The API returns 422. The form highlights the engine field."),
            ("E2", "Catalog item archived meanwhile", "The API returns 422 and the web app reloads the lists."),
            ("E3", "Invalid plate or mileage", "The API returns 422 with the field errors."),
        ],
        "post_ok": "The vehicle exists, is linked to its model and engine, and the owner is its current owner.",
        "post_min": "Invalid input creates nothing.",
        "seq": """
sequenceDiagram
    actor O as Owner
    participant W as Web app
    participant A as API
    participant G as Neo4j
    O->>W: Add vehicle
    W->>A: GET /api/v1/catalog/manufacturers
    A->>G: List manufacturers
    A-->>W: Manufacturers
    O->>W: Manufacturer and year
    W->>A: GET models and engines for year
    A->>G: Q-11 models and engines
    A-->>W: Choices
    O->>W: Model, engine, plate, mileage
    W->>A: POST /api/v1/vehicles
    A->>A: Validate
    A->>G: Q-10 create Vehicle, IS_MODEL, POWERED_BY, OWNS
    G-->>A: Vehicle
    A-->>W: 201 Vehicle
    W-->>O: Vehicle card in garage
""",
        "act": """
flowchart TD
    S((Start)) --> A[Select Add vehicle]
    A --> B{Has VIN?}
    B -- yes --> V[Go to UC-11] --> E((End))
    B -- no --> C[Pick manufacturer and year]
    C --> D{Model listed?}
    D -- no --> D1[Show supported models] --> E
    D -- yes --> F[Pick model and engine, optional plate and mileage]
    F --> G{Valid?}
    G -- no --> G1[Show field errors] --> F
    G -- yes --> H[Create vehicle and ownership]
    H --> I[Show in garage] --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/catalog/manufacturers`, `GET /api/v1/catalog/models?manufacturer=&year=`, `GET /api/v1/catalog/engines?model=&year=`, `POST /api/v1/vehicles`"),
            ("Queries", "Q-10 create vehicle with ownership, Q-11 catalog choices"),
            ("Screen", "Garage, Add vehicle form"),
        ],
        "tests": [
            ("Add Golf 7 2015 with a valid engine", "201, vehicle in garage with `OWNS.since` today"),
            ("Send an engine not offered in that model", "422"),
            ("Send plate `NS123AB` and `NS 123-AB`", "Both stored as `NS 123-AB`"),
            ("Send mileage -1", "422"),
        ],
    },
    {
        "id": "UC-11",
        "name": "Add a vehicle from its VIN",
        "actor": "Owner",
        "secondary": "NHTSA vPIC",
        "owner": "Vladimir",
        "priority": "Should",
        "req": ["FR-11"],
        "br": ["BR-03", "BR-04"],
        "goal": "An owner types the VIN and gets the manufacturer, year and a short list of matching models and engines.",
        "stakeholders": [
            ("Owner", "wants less typing and fewer wrong choices."),
            ("Team", "wants the feature to work even when the external API does not."),
        ],
        "pre": ["The user is logged in."],
        "trigger": "The owner selects **Add by VIN**.",
        "main": [
            "The owner enters the VIN.",
            "The web app checks length and characters and calls `GET /api/v1/vin/{vin}/decode`.",
            "The API validates the VIN and checks that it is not registered to a current owner (Q-14).",
            "The API reads the manufacturer from the first three characters using its WMI table, and the model year from the tenth character, taking the latest year that is not in the future.",
            "The API asks NHTSA vPIC for extra fields (model name, displacement, fuel) with a 3-second timeout.",
            "The API returns manufacturer, year and the catalog's models and engines for them (Q-11), ordered by how well they match the vPIC fields.",
            "The web app shows the form prefilled. The owner confirms or changes model and engine.",
            "The flow continues as in [UC-10](uc-10.md), step 6, with the VIN included.",
        ],
        "alt": [
            ("5a", "vPIC slow, down or without data", ["The API skips step 5 and returns the unranked lists, marked as decoded from the VIN prefix only."]),
            ("4a", "Manufacturer not supported", ["The API returns the manufacturer name with an empty list.", "The web app explains that this make is not supported yet."]),
            ("3a", "VIN already in the owner's garage", ["The web app opens that vehicle instead."]),
        ],
        "exc": [
            ("E1", "Invalid VIN", "The API returns 422 with the reason: length, or a forbidden character such as I, O or Q."),
            ("E2", "VIN registered to another current owner", "The API returns 409 without revealing who owns it. The message asks the previous owner to remove the car from their garage first."),
        ],
        "post_ok": "The vehicle is created as in UC-10 and carries its VIN.",
        "post_min": "Decoding alone creates nothing. A failed external call never blocks the owner.",
        "seq": """
sequenceDiagram
    actor O as Owner
    participant W as Web app
    participant A as API
    participant G as Neo4j
    participant V as NHTSA vPIC
    O->>W: Enter VIN
    W->>A: GET /api/v1/vin/VIN/decode
    A->>A: Validate VIN
    A->>G: Q-14 VIN already owned?
    G-->>A: Not owned
    A->>A: WMI to manufacturer, char 10 to year
    A->>V: DecodeVinValues, 3 s timeout
    V-->>A: Model, displacement, fuel if known
    A->>G: Q-11 models and engines for manufacturer and year
    A-->>W: Prefill with ranked choices
    O->>W: Confirm model and engine
    W->>A: POST /api/v1/vehicles with VIN
    A->>G: Q-10 create vehicle
    A-->>W: 201 Vehicle
""",
        "act": """
flowchart TD
    S((Start)) --> A[Enter VIN]
    A --> B{Format valid?}
    B -- no --> B1[Show reason] --> A
    B -- yes --> C{Already owned?}
    C -- by this owner --> C1[Open existing vehicle] --> E((End))
    C -- by someone else --> C2[409, ask previous owner to remove] --> E
    C -- no --> D{Manufacturer supported?}
    D -- no --> D1[Explain make not supported] --> E
    D -- yes --> F{vPIC answers in 3 s?}
    F -- yes --> G[Rank choices by vPIC fields]
    F -- no --> H[Unranked choices, marked]
    G --> I[Owner confirms model and engine]
    H --> I
    I --> J[Create vehicle as in UC-10] --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/vin/{vin}/decode`, `POST /api/v1/vehicles`"),
            ("Queries", "Q-14 find vehicle by VIN, Q-11 catalog choices, Q-10 create vehicle"),
            ("External", "NHTSA vPIC `DecodeVinValues`, called by the backend only"),
            ("Screen", "Garage, Add by VIN"),
        ],
        "tests": [
            ("Decode a real Golf 7 VIN", "Volkswagen, correct year, Golf 7 first in the list"),
            ("Decode with vPIC blocked", "Same manufacturer and year, unranked list, warning shown"),
            ("Decode `WVWZZZ1KZ6W00000O`", "422, forbidden character"),
            ("Decode a VIN owned by another user", "409 without owner details"),
        ],
    },
    {
        "id": "UC-12",
        "name": "Edit or remove a vehicle",
        "actor": "Owner",
        "owner": "Vladimir",
        "priority": "Must",
        "req": ["FR-12", "NFR-04"],
        "br": ["BR-04", "BR-13"],
        "goal": "An owner keeps plate and mileage current, or removes a car they no longer own.",
        "stakeholders": [
            ("Owner", "wants accurate data and to hand the car over cleanly when selling it."),
            ("Next owner", "wants the car's service history to stay with the VIN."),
        ],
        "pre": ["The user is the vehicle's current owner."],
        "trigger": "The owner selects **Edit** or **Remove** on a vehicle.",
        "main": [
            "The owner opens a vehicle and selects **Edit**.",
            "The owner changes plate, mileage or nickname and selects **Save**.",
            "The web app sends `PATCH /api/v1/vehicles/{id}`.",
            "The API checks ownership and validates: mileage is not lower than the last service case mileage.",
            "The API saves the change (Q-12).",
            "The web app shows the updated vehicle.",
        ],
        "alt": [
            ("1a", "Remove the vehicle", [
                "The owner selects **Remove** and confirms.",
                "The web app sends `DELETE /api/v1/vehicles/{id}`.",
                "The API sets `until` on the current `OWNS` and clears the plate (Q-12). The vehicle, its service cases and other owners' data stay.",
                "The vehicle disappears from the garage. The owner's own diagnoses stay in their history.",
            ]),
        ],
        "exc": [
            ("E1", "Not the current owner", "The API returns 404, so it does not reveal that the vehicle exists."),
            ("E2", "Mileage lower than the last service case", "The API returns 422 with the last recorded value."),
        ],
        "post_ok": "Edit: new values saved. Remove: the owner no longer owns the vehicle and its history is kept.",
        "post_min": "On error nothing changes.",
        "seq": """
sequenceDiagram
    actor O as Owner
    participant W as Web app
    participant A as API
    participant G as Neo4j
    O->>W: Edit vehicle, Save
    W->>A: PATCH /api/v1/vehicles/id
    A->>G: Check current OWNS and last service mileage
    G-->>A: Owner OK, last mileage
    A->>G: Q-12 update vehicle
    A-->>W: Updated vehicle
    O->>W: Remove, confirm
    W->>A: DELETE /api/v1/vehicles/id
    A->>G: Q-12 close OWNS, clear plate
    A-->>W: 204
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open vehicle]
    A --> B{Edit or Remove?}
    B -- edit --> C[Change plate, mileage, nickname]
    C --> D{Current owner?}
    D -- no --> X[404] --> E((End))
    D -- yes --> F{Mileage not below last service?}
    F -- no --> F1[422 with last value] --> C
    F -- yes --> G[Save] --> E
    B -- remove --> H{Confirmed?}
    H -- no --> E
    H -- yes --> I{Current owner?}
    I -- no --> X
    I -- yes --> J[Close OWNS, clear plate, keep history] --> E
""",
        "impl": [
            ("Endpoints", "`PATCH /api/v1/vehicles/{id}`, `DELETE /api/v1/vehicles/{id}`"),
            ("Queries", "Q-12 update vehicle or close ownership"),
            ("Screen", "Vehicle detail"),
        ],
        "tests": [
            ("Update mileage upward", "Saved"),
            ("Update mileage below the last service case", "422"),
            ("Remove a vehicle", "Gone from garage, `OWNS.until` set, service cases still linked to the vehicle"),
            ("Edit another user's vehicle", "404"),
        ],
    },
    {
        "id": "UC-13",
        "name": "View a vehicle's history",
        "actor": "Owner",
        "secondary": "Mechanic, Admin",
        "owner": "Vladimir",
        "priority": "Must",
        "req": ["FR-13", "NFR-04"],
        "br": ["BR-18"],
        "goal": "A user sees everything that happened to a car: diagnoses and repairs, newest first.",
        "stakeholders": [
            ("Owner", "wants to see what was found and fixed, and when."),
            ("Mechanic", "wants the car's past repairs before deciding what to check."),
            ("Previous owners", "do not want their diagnosis texts shown to the next owner."),
        ],
        "pre": ["The user is the vehicle's current owner, or a mechanic or admin who found it (UC-14)."],
        "trigger": "The user opens the **History** tab of a vehicle.",
        "main": [
            "The user opens **History**.",
            "The web app requests `GET /api/v1/vehicles/{id}/history?page=1`.",
            "The API checks access and runs Q-13. An owner gets every service case of the vehicle and only their own diagnoses. Mechanics and admins get every entry.",
            "The API returns entries sorted by date, newest first, 20 per page.",
            "The web app shows a timeline: diagnoses with the top cause and the confirmed cause, service cases with mileage, cause, parts and cost.",
            "The user opens an entry: a diagnosis opens [UC-21](uc-21.md), a service case opens its detail.",
        ],
        "alt": [
            ("5a", "Filter", ["The user shows only diagnoses or only service cases. The web app repeats step 2 with a type filter."]),
            ("5b", "No entries", ["The web app shows an empty state with **Run a diagnosis**."]),
        ],
        "exc": [
            ("E1", "No access", "The API returns 404."),
        ],
        "post_ok": "The user has seen the history they are allowed to see. Nothing is changed.",
        "post_min": "Nothing outside the user's access is returned.",
        "seq": """
sequenceDiagram
    actor U as User
    participant W as Web app
    participant A as API
    participant G as Neo4j
    U->>W: Open History
    W->>A: GET /api/v1/vehicles/id/history
    A->>G: Check owner or role
    A->>G: Q-13 diagnoses and service cases, filtered by role
    G-->>A: Entries
    A-->>W: Page of entries
    W-->>U: Timeline
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open History]
    A --> B{Access allowed?}
    B -- no --> X[404] --> E((End))
    B -- yes --> C{Role}
    C -- owner --> D[All service cases, own diagnoses]
    C -- mechanic or admin --> F[All entries]
    D --> G{Any entries?}
    F --> G
    G -- no --> H[Empty state with Run a diagnosis] --> E
    G -- yes --> I[Timeline, newest first]
    I --> J[Open entry or change filter] --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/vehicles/{id}/history?type=&page=`"),
            ("Queries", "Q-13 vehicle history"),
            ("Screen", "Vehicle detail, History tab"),
        ],
        "tests": [
            ("Owner opens history of a car bought second-hand", "Previous owner's diagnoses hidden, service cases visible"),
            ("Mechanic opens the same history", "All entries"),
            ("Owner opens another user's vehicle id", "404"),
            ("Vehicle with 45 entries", "3 pages, newest first"),
        ],
    },
    {
        "id": "UC-14",
        "name": "Find a vehicle by VIN or plate",
        "actor": "Mechanic",
        "secondary": "Admin",
        "owner": "Vladimir",
        "priority": "Must",
        "req": ["FR-14", "NFR-04", "NFR-17"],
        "br": ["BR-03"],
        "goal": "A mechanic finds the car in front of them to see its history or record a repair.",
        "stakeholders": [
            ("Mechanic", "wants to find the car with whatever the customer gives: VIN or plate."),
            ("Owner", "wants only real mechanics to find their car, and no browsing of other cars."),
        ],
        "pre": ["The user has the `mechanic` or `admin` role."],
        "trigger": "The mechanic opens **Find vehicle**.",
        "main": [
            "The mechanic enters a full VIN or a full plate.",
            "The web app sends `GET /api/v1/vehicles/search?q=`.",
            "The API normalizes the input (upper case, no spaces or dashes) and runs Q-14 for an exact match on VIN or current plate.",
            "The API writes an audit record of the search and returns the vehicle: model, engine, year, mileage, last service date and whether it has a current owner. Owner personal data is not returned.",
            "The mechanic opens the history ([UC-13](uc-13.md)) or records a service case ([UC-30](uc-30.md)).",
        ],
        "alt": [
            ("3a", "No vehicle found", [
                "The web app offers **Create vehicle for service**.",
                "The mechanic adds the vehicle as in [UC-11](uc-11.md) or [UC-10](uc-10.md), without an owner.",
            ]),
        ],
        "exc": [
            ("E1", "Partial input", "The API returns 422. Only full VINs and full plates are searched, so no one can browse vehicles."),
            ("E2", "Wrong role", "The API returns 403."),
        ],
        "post_ok": "The mechanic has the vehicle and the search is in the audit log.",
        "post_min": "Nothing beyond one exact match is ever returned.",
        "seq": """
sequenceDiagram
    actor Me as Mechanic
    participant W as Web app
    participant A as API
    participant G as Neo4j
    Me->>W: Enter VIN or plate
    W->>A: GET /api/v1/vehicles/search?q=value
    A->>A: Check role, normalize input
    A->>G: Q-14 exact match on VIN or current plate
    G-->>A: Vehicle or none
    A->>A: Audit record
    A-->>W: Vehicle summary without owner data
    W-->>Me: Vehicle with History and Record service case
""",
        "act": """
flowchart TD
    S((Start)) --> A[Enter VIN or plate]
    A --> B{Mechanic or admin?}
    B -- no --> X[403] --> E((End))
    B -- yes --> C{Full VIN or full plate?}
    C -- no --> C1[422] --> A
    C -- yes --> D[Exact match search, audit record]
    D --> F{Found?}
    F -- no --> G[Offer Create vehicle for service]
    G --> G1[Add without owner, UC-10 or UC-11] --> E
    F -- yes --> H[Show summary]
    H --> I[Open history or record service case] --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/vehicles/search?q=`, `POST /api/v1/vehicles` with `ownerless=true` for mechanics"),
            ("Queries", "Q-14 find vehicle by VIN or plate"),
            ("Screen", "Find vehicle"),
        ],
        "tests": [
            ("Search a known plate with spaces and lower case", "Vehicle found"),
            ("Search the first 8 characters of a VIN", "422"),
            ("Search as an owner", "403"),
            ("Check the audit log after a search", "Record with mechanic, input and time"),
            ("Search an unknown VIN and create for service", "Vehicle without `OWNS` created"),
        ],
    },
]
