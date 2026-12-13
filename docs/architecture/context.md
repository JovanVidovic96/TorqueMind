# System context

TorqueMind is used by four kinds of people and depends on three external systems. The diagram is C4 level 1.

```mermaid
flowchart TB
    Owner([Vehicle owner<br/>runs diagnoses, keeps a garage])
    Mechanic([Mechanic<br/>finds vehicles, records repairs])
    Expert([Expert<br/>maintains knowledge and training data])
    Admin([Admin<br/>users, roles, model versions])

    TM[TorqueMind<br/>smart car diagnostics]

    Mail[Mail server<br/>delivers account emails]
    VPIC[NHTSA vPIC<br/>public VIN decoding API]
    NHTSA[NHTSA complaints data<br/>public dataset, used offline for training]

    Owner --> TM
    Mechanic --> TM
    Expert --> TM
    Admin --> TM
    TM -->|verification and reset emails| Mail
    TM -->|VIN details, 3 s timeout| VPIC
    NHTSA -.->|downloaded and mapped by hand| TM
```

| Neighbour | Interface | Data exchanged |
| --- | --- | --- |
| Users | Browser, HTTPS | Everything in the use cases |
| Mail server | SMTP, from Keycloak | Verification and password reset emails |
| NHTSA vPIC | HTTPS REST, from the backend | A VIN goes out, decoded fields come back. No user data is sent. |
| NHTSA complaints dataset | File download, offline | Complaint texts used as auxiliary training data. Not connected at runtime. |

Out of context: OBD-II adapters, payment providers and large language model APIs.
