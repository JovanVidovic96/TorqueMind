# Stakeholders and actors

## Stakeholders

| Stakeholder | Interest |
| --- | --- |
| Vehicle owner | A quick, understandable idea of what is wrong and what it may cost, before visiting a workshop |
| Mechanic | Faster triage, a record of repairs per vehicle, suggestions grounded in typical faults of the engine |
| Expert | A correct, well-linked knowledge base and clean training data |
| Administrator | Control over users, roles and which model version is live |
| Course professor | A clear demonstration of NoSQL modelling, queries, indexing and aggregation |
| Development team | A maintainable system that can be built, tested and deployed in four months |

## Actors

| Actor | Kind | Description |
| --- | --- | --- |
| Guest | Human | Not logged in. Can register, verify email, log in and reset a password. |
| Owner | Human | Registered user. Keeps vehicles, runs diagnoses, confirms outcomes. Every self-registered account starts as an owner. |
| Mechanic | Human | Owner rights plus: finds any vehicle by VIN or plate and records service cases. |
| Expert | Human | Maintains the vehicle catalog and knowledge base, reviews confirmed cases and manages training examples. |
| Admin | Human | Manages users and roles, trains, evaluates and activates model versions, sees all statistics. |
| Keycloak | System | Identity provider. Handles registration, login, email verification, password reset and tokens. |
| ML service | System | Internal service that embeds text and predicts causes. Called only by the backend. |
| NHTSA vPIC | External system | Public VIN decoding API. |
| Mail server | External system | Delivers emails sent by Keycloak. Mailpit in development. |

Roles are cumulative in the way described in [Permissions](../use-cases/permissions.md): a mechanic can do everything an owner can, and so on.
