# Functional requirements

Each requirement is implemented by the listed use cases and verified by their test cases.

## Account and access

| Id | Requirement | Priority | Use cases |
| --- | --- | --- | --- |
| FR-01 | A guest can register with email and display name and sets the password after verifying the email. The new account gets the owner role. | Must | UC-01 |
| FR-02 | The system sends a verification email after registration. An account cannot log in until its email is verified. | Must | UC-02 |
| FR-03 | A user logs in and out through Keycloak. Logging out ends the session in the web app and in Keycloak. | Must | UC-03 |
| FR-04 | A guest can reset a forgotten password through a link sent by email. | Must | UC-04 |
| FR-05 | A user can change display name and preferred language (Serbian or English). | Should | UC-05 |
| FR-06 | A user can delete their own account. Personal data is removed or anonymized. | Must | UC-06 |
| FR-07 | An admin can list users, change their roles and disable or enable accounts. | Must | UC-07 |

## Garage

| Id | Requirement | Priority | Use cases |
| --- | --- | --- | --- |
| FR-10 | An owner can add a vehicle by choosing manufacturer, model, engine and model year, with optional plate and mileage. | Must | UC-10 |
| FR-11 | An owner can start adding a vehicle from its VIN. The system validates it, derives manufacturer and model year, and narrows the model and engine choices. | Should | UC-11 |
| FR-12 | An owner can edit a vehicle's plate and mileage and remove a vehicle from the garage. Removal keeps the vehicle's history. | Must | UC-12 |
| FR-13 | A vehicle's history lists its diagnoses and service cases, newest first. | Must | UC-13 |
| FR-14 | A mechanic can find any vehicle by VIN or plate. | Must | UC-14 |

## Diagnosis

| Id | Requirement | Priority | Use cases |
| --- | --- | --- | --- |
| FR-20 | A user can submit a diagnosis request with symptom text, optional fault codes and an optional vehicle from their garage. | Must | UC-20 |
| FR-21 | The system returns up to five ranked causes, each with a confidence, affected components, solutions in priority order, a cost range and the evidence behind it. | Must | UC-20, UC-21 |
| FR-22 | When confidence is low, the result says so and lists symptoms worth checking. | Must | UC-21 |
| FR-23 | The system shows up to five similar confirmed cases for a diagnosis. | Should | UC-22 |
| FR-24 | Every diagnosis is stored with its input, results and the model version that produced it. | Must | UC-20 |
| FR-25 | A user can list and reopen their own diagnoses. | Must | UC-23 |
| FR-26 | The owner of a diagnosis, or a mechanic, can confirm which cause was the real fault after the repair. | Must | UC-24 |
| FR-27 | A user must accept the disclaimer before the first diagnosis. Every result repeats it. | Must | UC-61 |
| FR-28 | If the ML service is unavailable, diagnosis still works from the graph and similar cases, and the result is marked as limited. | Should | UC-20 |

## Knowledge base

| Id | Requirement | Priority | Use cases |
| --- | --- | --- | --- |
| FR-30 | Any user can look up a fault code and see its description, severity and possible causes. | Must | UC-25 |
| FR-31 | Any user can browse the knowledge base by system, component and cause. | Should | UC-26 |
| FR-33 | An expert can create, edit and archive manufacturers, models and engines. | Must | UC-40 |
| FR-34 | An expert can create, edit and archive fault codes. | Must | UC-41 |
| FR-35 | An expert can create, edit and archive symptoms, causes, components and solutions, in English and Serbian. | Must | UC-42 |
| FR-36 | An expert can link knowledge base items and set the link's attributes (probability, weight, priority, frequency, years). | Must | UC-43 |

## Experience base

| Id | Requirement | Priority | Use cases |
| --- | --- | --- | --- |
| FR-32 | A mechanic can record a service case for a vehicle: date, mileage, confirmed cause, replaced parts, cost and notes. | Must | UC-30 |
| FR-40 | An expert can review confirmed cases and approve them as training examples or reject them. | Should | UC-44 |

## Machine learning

| Id | Requirement | Priority | Use cases |
| --- | --- | --- | --- |
| FR-41 | An expert can create, edit, label, import and exclude training examples. | Must | UC-50 |
| FR-42 | An admin can train a new model version from approved examples with a command-line script. | Must | UC-51 |
| FR-43 | Every model version stores its metrics. An admin can compare versions, activate one and roll back. | Must | UC-52 |
| FR-44 | An admin can see model metrics across versions and the confirmation rate of live diagnoses. | Could | UC-53 |

## Statistics

| Id | Requirement | Priority | Use cases |
| --- | --- | --- | --- |
| FR-50 | Mechanics, experts and admins can see statistics: most frequent causes per model and engine, average repair cost per cause, confirmation rate and diagnoses per week. | Should | UC-60 |
