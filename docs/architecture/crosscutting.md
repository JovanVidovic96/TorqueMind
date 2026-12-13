# Cross-cutting concepts

## Authentication and authorization

- The web app logs in with OIDC Authorization Code and PKCE through the public client `torquemind-web`. Tokens stay in memory; the refresh token is refreshed in the background.
- The API accepts only `Authorization: Bearer` tokens issued by the TorqueMind realm. It verifies the signature with Keycloak's public keys (cached for 10 minutes and refreshed when an unknown key id appears), plus issuer, audience and expiry.
- Roles come from the token's realm roles. `require_role("expert")` guards routes; ownership is checked in the service layer against the graph.
- A missing or invalid token gives 401, a wrong role 403, and an object the user may not see 404, so ids cannot be probed.
- The training script and the API's Keycloak admin calls use separate confidential service-account clients with the smallest set of roles.

## Privacy

| Data | Where | Who sees it | On account deletion |
| --- | --- | --- | --- |
| Email, password | Keycloak only | The user, admins (email) | Deleted |
| Display name, language | Keycloak and `User` node | The user, admins | Deleted |
| VIN, plate | `Vehicle` node | Owner, mechanics, admins | Plate cleared, VIN kept with the vehicle |
| Symptom texts | `Diagnosis`, `ServiceCase` | Owner, mechanics, admins, experts during review | Kept without a link to the person |
| Training texts | `TrainingExample` | Experts, admins | Redacted during review |

Similar cases and statistics never return texts or people, and statistics hide groups smaller than 3.

## Error responses

Errors use the problem details format (RFC 9457):

```json
{
  "type": "https://torquemind.app/problems/disclaimer-required",
  "title": "Disclaimer not accepted",
  "status": 403,
  "code": "DISCLAIMER_REQUIRED",
  "detail": "Accept the current disclaimer before running a diagnosis.",
  "instance": "/api/v1/diagnoses",
  "requestId": "6f0c7d2e9b1a4c83"
}
```

Validation errors add an `errors` list with field, message and code. The web app shows `title` and field messages in the user's language using `code`.

## Localization

- Interface texts live in `sr.json` and `en.json` in the web app. The language comes from the user's profile, then the browser, then Serbian.
- Knowledge base items have `...En` and `...Sr` properties. Queries return both; the API picks the user's language and falls back to English.
- Input in Cyrillic is transliterated to Latin before processing (BR-17).
- Dates are stored in UTC and shown in the browser's time zone. Amounts are in RSD.

## Transactions and consistency

- Each use case runs in one Neo4j write transaction opened by the service layer. Either all nodes and relationships of a step are written or none.
- Rules that span several nodes, such as the probability sum (BR-06) or one active model (BR-11), take a write lock on the node they protect before reading, so concurrent requests are serialized.
- Calls to Keycloak or the ML service happen outside the Neo4j transaction. Use cases that touch both order the calls so a failure leaves a consistent state (see [UC-06](../use-cases/uc-06.md)).

## Logging, monitoring and auditing

- Every service writes JSON logs to standard output with time, level, service, request id, user id where known, route, status and duration. Caddy adds the request id header; services pass it on.
- Symptom texts, tokens and emails are never logged.
- `AuditEvent` nodes record security-relevant actions: role changes, account deletion, vehicle searches by mechanics, knowledge base archiving, link changes and model activation.
- Health endpoints feed Docker health checks.

## Validation

All request bodies are Pydantic models with explicit limits. Business rules that need the database are checked in services. The database adds uniqueness constraints as the last line of defence.

## Configuration

All settings are environment variables read by `pydantic-settings`, with safe defaults for development. Secrets are never committed; production values live in an `.env` file on the server readable only by the deploy user. Tunable diagnosis settings (weights, threshold, timeouts) are stored in the graph as a `Settings` node and changed by admins.
