# Permissions

Roles are stored in Keycloak as realm roles and sent in the access token. The backend checks the role on every request and checks ownership in the graph where the table says "own".

| Action | Guest | Owner | Mechanic | Expert | Admin |
| --- | --- | --- | --- | --- | --- |
| Register, verify email, reset password | yes | | | | |
| Log in, log out, edit own profile, delete own account | | yes | yes | yes | yes |
| Manage own garage | | yes | yes | yes | yes |
| See vehicles of other users | | | by VIN or plate | | yes |
| Run a diagnosis, see similar cases | | yes | yes | yes | yes |
| See diagnoses | | own | own, and those in the history of a vehicle they open | own | all |
| Confirm the real fault | | own diagnoses | any diagnosis in the history of a vehicle they open | | yes |
| Record a service case | | | yes | | yes |
| Look up codes, browse the knowledge base | | yes | yes | yes | yes |
| Manage catalog and knowledge base | | | | yes | yes |
| Review confirmed cases, manage training examples | | | | yes | yes |
| Train, evaluate and activate model versions | | | | | yes |
| See statistics | | | yes | yes | yes |
| See model performance | | | | | yes |
| Manage users and roles | | | | | yes |

## Role assignment

- Every self-registered account is an owner (BR-01).
- An admin grants mechanic, expert or admin in UC-07. A user can hold several roles; the most permissive one applies.
- The first admin account is created from environment variables when the Keycloak realm is imported.
- The last active admin cannot lose the admin role (BR-14).
