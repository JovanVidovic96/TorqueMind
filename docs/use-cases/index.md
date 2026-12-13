# Use cases

TorqueMind has 31 use cases in seven areas. Each page is a fully-dressed use case: goal, actors, stakeholders, preconditions, trigger, main success scenario, alternative flows, exceptions, postconditions, business rules, related requirements, implementation and test cases. Each has a sequence diagram of the main flow through the system and an activity diagram with every branch.

## Overview

```mermaid
flowchart LR
    Guest([Guest])
    Owner([Owner])
    Mechanic([Mechanic])
    Expert([Expert])
    Admin([Admin])

    subgraph Account["Account and access"]
        UC01[UC-01 Register]
        UC02[UC-02 Verify email]
        UC03[UC-03 Log in and out]
        UC04[UC-04 Reset password]
        UC05[UC-05 Edit profile]
        UC06[UC-06 Delete account]
        UC07[UC-07 Manage users]
    end
    subgraph Garage["Garage"]
        UC10[UC-10 Add vehicle]
        UC11[UC-11 Add from VIN]
        UC12[UC-12 Edit or remove vehicle]
        UC13[UC-13 Vehicle history]
        UC14[UC-14 Find vehicle]
    end
    subgraph Diagnosis["Diagnosis"]
        UC20[UC-20 Run diagnosis]
        UC21[UC-21 View result]
        UC22[UC-22 Similar cases]
        UC23[UC-23 Diagnosis history]
        UC24[UC-24 Confirm real fault]
        UC61[UC-61 Accept disclaimer]
    end
    subgraph Knowledge["Knowledge base"]
        UC25[UC-25 Look up code]
        UC26[UC-26 Browse]
        UC40[UC-40 Manage catalog]
        UC41[UC-41 Manage codes]
        UC42[UC-42 Manage items]
        UC43[UC-43 Link items]
    end
    subgraph Experience["Experience base"]
        UC30[UC-30 Record service case]
        UC44[UC-44 Review cases]
    end
    subgraph ML["Machine learning"]
        UC50[UC-50 Training examples]
        UC51[UC-51 Train version]
        UC52[UC-52 Activate version]
        UC53[UC-53 Model performance]
    end
    UC60[UC-60 Statistics]

    Guest --- UC01 & UC02 & UC03 & UC04
    Owner --- UC05 & UC06 & UC10 & UC11 & UC12 & UC13 & UC20 & UC21 & UC22 & UC23 & UC24 & UC61 & UC25 & UC26
    Mechanic --- UC14 & UC30 & UC60
    Expert --- UC40 & UC41 & UC42 & UC43 & UC44 & UC50
    Admin --- UC07 & UC51 & UC52 & UC53
```

Roles build on each other for everyday tasks: a mechanic, expert or admin can also do everything an owner can. The exact rules are in [Permissions](permissions.md).

## Catalog

| Id | Use case | Primary actor | Priority | Owner |
| --- | --- | --- | --- | --- |
| [UC-01](uc-01.md) | Register an account | Guest | Must | Jovan |
| [UC-02](uc-02.md) | Verify email address | Guest | Must | Jovan |
| [UC-03](uc-03.md) | Log in and log out | Any user | Must | Jovan |
| [UC-04](uc-04.md) | Reset a forgotten password | Guest | Must | Jovan |
| [UC-05](uc-05.md) | Edit profile and preferred language | Any user | Should | Jovan |
| [UC-06](uc-06.md) | Delete own account | Any user | Must | Jovan |
| [UC-07](uc-07.md) | Manage users and roles | Admin | Must | Jovan |
| [UC-10](uc-10.md) | Add a vehicle manually | Owner | Must | Vladimir |
| [UC-11](uc-11.md) | Add a vehicle from its VIN | Owner | Should | Vladimir |
| [UC-12](uc-12.md) | Edit or remove a vehicle | Owner | Must | Vladimir |
| [UC-13](uc-13.md) | View a vehicle's history | Owner, Mechanic | Must | Vladimir |
| [UC-14](uc-14.md) | Find a vehicle by VIN or plate | Mechanic | Must | Vladimir |
| [UC-20](uc-20.md) | Run a diagnosis | Owner, Mechanic | Must | Jovan |
| [UC-21](uc-21.md) | View a diagnosis result and its explanation | Owner, Mechanic | Must | Jovan |
| [UC-22](uc-22.md) | View similar confirmed cases | Owner, Mechanic | Should | Jovan |
| [UC-23](uc-23.md) | View own diagnosis history | Owner, Mechanic | Must | Vladimir |
| [UC-24](uc-24.md) | Confirm the real fault after repair | Owner, Mechanic | Must | Vladimir |
| [UC-25](uc-25.md) | Look up a DTC code | Any user | Must | Vladimir |
| [UC-26](uc-26.md) | Browse the knowledge base | Any user | Should | Vladimir |
| [UC-30](uc-30.md) | Record a service case | Mechanic | Must | Vladimir |
| [UC-40](uc-40.md) | Manage the vehicle catalog | Expert | Must | Vladimir |
| [UC-41](uc-41.md) | Manage DTC codes | Expert | Must | Vladimir |
| [UC-42](uc-42.md) | Manage symptoms, causes, components and solutions | Expert | Must | Vladimir |
| [UC-43](uc-43.md) | Link knowledge base items | Expert | Must | Vladimir |
| [UC-44](uc-44.md) | Review confirmed cases for training | Expert | Should | Jovan |
| [UC-50](uc-50.md) | Manage training examples | Expert | Must | Jovan |
| [UC-51](uc-51.md) | Train a model version | Admin | Must | Jovan |
| [UC-52](uc-52.md) | Evaluate and activate a model version | Admin | Must | Jovan |
| [UC-53](uc-53.md) | View model performance over time | Admin | Could | Jovan |
| [UC-60](uc-60.md) | View statistics | Mechanic, Expert, Admin | Should | Vladimir |
| [UC-61](uc-61.md) | Accept the disclaimer before the first diagnosis | Owner, Mechanic | Must | Vladimir |

## Template

| Section | Contents |
| --- | --- |
| Summary table | Primary and secondary actors, owner, priority, level, related requirements and business rules |
| Goal | What the actor wants, in one or two sentences |
| Stakeholders and interests | Who else cares about the outcome and why |
| Preconditions | What must be true before the use case starts |
| Trigger | The event that starts it |
| Main success scenario | Numbered steps of the normal path |
| Alternative flows | Other successful paths, numbered by the step they branch from (`3a`) |
| Exceptions | Failures and how the system responds (`E1`) |
| Postconditions | Success guarantee and minimal guarantee |
| Sequence diagram | The main scenario across web app, API, Keycloak, Neo4j and the ML service |
| Activity diagram | Every branch of the flow |
| Implementation | Endpoints, queries from the [query catalog](../data-model/queries.md) and the screen |
| Test cases | Ids, scenario and expected result |
