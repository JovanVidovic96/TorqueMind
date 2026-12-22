UCS = [
    {
        "id": "UC-01",
        "name": "Register an account",
        "actor": "Guest",
        "secondary": "Keycloak, mail server",
        "owner": "Jovan",
        "priority": "Must",
        "req": ["FR-01", "FR-02", "NFR-02"],
        "br": ["BR-01"],
        "goal": "A visitor creates a TorqueMind account so they can keep vehicles and run diagnoses.",
        "stakeholders": [
            ("Guest", "wants a short form and a clear next step."),
            ("Admin", "wants every account to start with the lowest role and a verified email."),
            ("Email owner", "wants no one else to set a password for an account under their address."),
            ("Team", "wants no password to ever reach the backend."),
        ],
        "pre": ["The guest is not logged in.", "The registration page of the Keycloak realm is enabled."],
        "trigger": "The guest selects **Create account** on the landing page.",
        "main": [
            "The guest selects **Create account**.",
            "The web app redirects to the Keycloak registration page in the language currently selected in the web app.",
            "The guest enters email and display name.",
            "Keycloak checks that the email is not taken and that the display name has 2 to 50 characters.",
            "Keycloak creates the account with the `owner` role, an unverified email and no password.",
            "Keycloak sends a verification email and shows a page asking the guest to check their inbox. The password is set after the email is verified, in [UC-02](uc-02.md).",
        ],
        "alt": [
            ("2a", "The guest already has an account", [
                "The guest selects **Log in** on the registration page.",
                "The flow continues in [UC-03](uc-03.md).",
            ]),
            ("6a", "The email does not arrive", [
                "The guest selects the link to send the email again on the same page.",
                "Keycloak sends a new verification email. The flow continues in [UC-02](uc-02.md).",
            ]),
        ],
        "exc": [
            ("E1", "Email already registered", "Keycloak marks the email field as already used by an account. Nothing is created."),
            ("E2", "Display name too short or too long", "Keycloak marks the display name field. Nothing is created."),
            ("E3", "Mail server unreachable", "The account is created. The guest sees the verification page and can request the email again from it once mail works."),
        ],
        "post_ok": "An account with the `owner` role, an unverified email and no password exists in Keycloak, and a verification email has been sent.",
        "post_min": "Invalid input creates nothing. The backend and the graph are not touched: the `User` node is created on the first login (UC-03).",
        "seq": """
sequenceDiagram
    actor G as Guest
    participant W as Web app
    participant K as Keycloak
    participant M as Mail server
    G->>W: Create account
    W->>K: Redirect to registration page
    K-->>G: Registration form
    G->>K: Email and display name
    K->>K: Check email is free and display name length
    K->>K: Create user, role owner, email unverified, no password
    K->>M: Send verification email
    K-->>G: Check your inbox page
""",
        "act": """
flowchart TD
    S((Start)) --> A[Guest selects Create account]
    A --> B[Keycloak registration form]
    B --> C{Has an account already?}
    C -- yes --> L[Go to UC-03 Log in]
    C -- no --> D[Enter email and display name]
    D --> F{Email free?}
    F -- no --> F1[Mark email as already used] --> D
    F -- yes --> P{Display name 2 to 50 characters?}
    P -- no --> P1[Mark display name field] --> D
    P -- yes --> K[Create account, role owner, unverified, no password]
    K --> M{Mail sent?}
    M -- yes --> V[Show check your inbox]
    M -- no --> V2[Show inbox page with resend option]
    V --> E((End))
    V2 --> E
    L --> E
""",
        "impl": [
            ("Endpoint", "None in the backend. Keycloak registration page"),
            ("Configuration", "Realm file `infra/keycloak/torquemind-realm.json`: registration allowed, email as username, verify email on, default role `owner`, display name 2 to 50 characters. With email verification on, Keycloak asks for the password only after the email is verified (UC-02)"),
            ("Screen", "Keycloak registration page with the TorqueMind theme, in Serbian and English"),
        ],
        "tests": [
            ("Register with a new email and display name", "Account exists with role owner, email unverified and no password, a message is waiting in Mailpit"),
            ("Register with an email that already exists", "Error shown, no second account"),
            ("Register with a 1-character display name", "Field error, no account"),
            ("Register while Mailpit is stopped", "Account created, resend works after Mailpit starts"),
            ("Inspect backend logs and graph after registration", "No request reached the API and no `User` node exists yet"),
        ],
    },
    {
        "id": "UC-02",
        "name": "Verify email address",
        "actor": "Guest",
        "secondary": "Keycloak, mail server",
        "owner": "Jovan",
        "priority": "Must",
        "req": ["FR-02"],
        "br": ["BR-02"],
        "goal": "A newly registered person proves they own the email address and sets a password, so the account can be used.",
        "stakeholders": [
            ("Guest", "wants one click from the email to a working account."),
            ("Admin", "wants no unverified accounts using the system."),
        ],
        "pre": ["The account exists and its email is not verified (UC-01)."],
        "trigger": "The guest opens the verification email.",
        "main": [
            "The guest opens the email and selects the verification link.",
            "Keycloak checks the link's token: it belongs to this account and has not expired (valid for 24 hours).",
            "Keycloak marks the email as verified and asks for a new password twice.",
            "The guest enters the password twice.",
            "Keycloak checks the realm policy: at least 10 characters, at least one digit, not equal to the email.",
            "Keycloak stores the password, signs the guest in and redirects to the web app.",
            "The web app completes the login as in [UC-03](uc-03.md), steps 5 to 8.",
        ],
        "alt": [
            ("1a", "The email is lost and the inbox page is closed", [
                "The guest selects **Forgot password** on the login page and enters the email, as in [UC-04](uc-04.md).",
                "The guest follows the link from that email. Keycloak sees that the email is not verified and sends a new verification email.",
                "The flow continues at step 1.",
            ]),
            ("5a", "The password does not meet the policy", [
                "Keycloak marks the password field with the rule that failed and stores nothing.",
                "The flow continues at step 4.",
            ]),
        ],
        "exc": [
            ("E1", "Link expired", "Keycloak shows that the action expired. The account stays unverified, and the guest gets a new link as in 1a."),
            ("E2", "Link already used", "Keycloak shows that the email is already verified and offers **Log in**."),
            ("E3", "Link changed or invalid", "Keycloak shows a generic invalid link page. Nothing changes."),
        ],
        "post_ok": "The email is verified, the account has a password that meets the policy, and the user is logged in.",
        "post_min": "An expired or invalid link changes nothing on the account. A password that fails the policy is not stored.",
        "seq": """
sequenceDiagram
    actor G as Guest
    participant M as Mail inbox
    participant K as Keycloak
    participant W as Web app
    G->>M: Open verification email
    G->>K: Follow verification link
    K->>K: Validate token and expiry
    K->>K: Mark email verified
    K-->>G: New password form
    G->>K: Password twice
    K->>K: Check password policy and store password
    K-->>W: Redirect with authorization code
    W->>W: Complete login as in UC-03
    W-->>G: Dashboard
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open email and follow link]
    A --> B{Token valid?}
    B -- invalid --> X[Show invalid link page] --> E((End))
    B -- expired --> R[Show action expired]
    R --> R1[Forgot password sends a new verification link] --> A
    B -- already used --> U[Show already verified, offer login] --> E
    B -- yes --> V[Mark email verified]
    V --> P[Enter password twice]
    P --> Q{Meets policy?}
    Q -- no --> Q1[Mark password field] --> P
    Q -- yes --> L[Store password, sign in and redirect to web app]
    L --> D[Dashboard] --> E
""",
        "impl": [
            ("Endpoint", "None in the backend. Keycloak verification action"),
            ("Configuration", "Email verification action token lifespan: 24 hours. Password policy `length(10) and digits(1) and notEmail`"),
            ("Screen", "Keycloak info and update password pages with the TorqueMind theme"),
        ],
        "tests": [
            ("Follow a fresh link and set a valid password", "Email verified, user lands on the dashboard"),
            ("Follow a link after 24 hours", "Expired page, account still unverified"),
            ("Follow the same link twice", "Second time shows already verified"),
            ("Close the inbox page, then use Forgot password", "New verification email in Mailpit, its link works"),
            ("Set a 9-character password, then one without a digit", "Rule error each time, no password stored"),
        ],
    },
    {
        "id": "UC-03",
        "name": "Log in and log out",
        "actor": "Any registered user",
        "secondary": "Keycloak",
        "owner": "Jovan",
        "priority": "Must",
        "req": ["FR-03", "NFR-01", "NFR-02"],
        "br": ["BR-02"],
        "goal": "A user starts a session to use TorqueMind and ends it when done.",
        "stakeholders": [
            ("User", "wants a fast login that remembers the language they use."),
            ("Admin", "wants disabled accounts and brute-force attempts stopped."),
            ("Team", "wants the backend to trust only tokens signed by Keycloak."),
        ],
        "pre": ["The account exists, is enabled and its email is verified."],
        "trigger": "The user selects **Log in**, or opens a page that needs a session.",
        "main": [
            "The user selects **Log in**.",
            "The web app redirects to Keycloak using the Authorization Code flow with PKCE.",
            "The user enters email and password.",
            "Keycloak checks the credentials and redirects back with an authorization code.",
            "The web app exchanges the code for an access token (5 minutes) and a refresh token (30 minutes of inactivity).",
            "The web app calls `GET /api/v1/me` with the access token.",
            "The API validates the token signature against Keycloak's public keys, then creates or updates the user's `User` node with Q-01 and returns profile, roles, language and disclaimer status.",
            "The web app shows the dashboard in the user's language.",
            "Later, the user selects **Log out**.",
            "The web app drops its tokens and redirects to Keycloak's logout endpoint.",
            "Keycloak ends the session and redirects to the landing page.",
        ],
        "alt": [
            ("3a", "Email not verified", ["The flow continues in [UC-02](uc-02.md), alternative 1a."]),
            ("3b", "Forgotten password", ["The user selects **Forgot password**. The flow continues in [UC-04](uc-04.md)."]),
            ("8a", "Access token expires during work", [
                "The web app refreshes the token in the background with the refresh token.",
                "If the refresh fails, the web app returns to step 2 and then to the page the user was on.",
            ]),
        ],
        "exc": [
            ("E1", "Wrong credentials", "Keycloak shows a generic invalid credentials message. After 5 failures in 15 minutes the account is locked for 15 minutes."),
            ("E2", "Account disabled", "Keycloak shows that the account is disabled and to contact an administrator."),
            ("E3", "API unavailable", "The web app shows an error page with **Try again**. The Keycloak session stays valid."),
        ],
        "post_ok": "After login: a valid session, a `User` node with an updated `lastLoginAt`. After logout: no session in the web app or in Keycloak.",
        "post_min": "A failed login creates no session and no `User` node.",
        "seq": """
sequenceDiagram
    actor U as User
    participant W as Web app
    participant K as Keycloak
    participant A as API
    participant G as Neo4j
    U->>W: Log in
    W->>K: Authorization request with PKCE
    U->>K: Email and password
    K-->>W: Redirect with authorization code
    W->>K: Exchange code for tokens
    K-->>W: Access and refresh token
    W->>A: GET /api/v1/me with bearer token
    A->>K: Fetch signing keys, cached
    A->>G: Q-01 merge User by keycloakId
    G-->>A: User profile
    A-->>W: Profile, roles, language, disclaimer status
    W-->>U: Dashboard
    U->>W: Log out
    W->>K: End session
    K-->>U: Landing page
""",
        "act": """
flowchart TD
    S((Start)) --> A[Select Log in]
    A --> B[Keycloak login form]
    B --> C{Forgot password?}
    C -- yes --> R[Go to UC-04] --> E((End))
    C -- no --> D[Enter credentials]
    D --> F{Credentials valid?}
    F -- no --> F1{5 failures in 15 min?}
    F1 -- yes --> F2[Lock account 15 min] --> E
    F1 -- no --> B
    F -- yes --> G{Email verified and account enabled?}
    G -- not verified --> V[Go to UC-02] --> E
    G -- disabled --> X[Show account disabled] --> E
    G -- yes --> H[Tokens issued]
    H --> I[GET me, sync User node]
    I --> J{API reachable?}
    J -- no --> J1[Error page with retry] --> I
    J -- yes --> K[Dashboard in user's language]
    K --> L[Work, tokens refreshed in background]
    L --> M[Log out]
    M --> N[Keycloak ends session] --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/me`"),
            ("Queries", "Q-01 merge `User` by Keycloak id"),
            ("Configuration", "Keycloak client `torquemind-web`: public client, PKCE S256, valid redirect URIs. Brute force detection on. Access token 5 min, SSO idle 30 min"),
            ("Screen", "Keycloak login page, dashboard"),
        ],
        "tests": [
            ("Log in with valid credentials", "Dashboard shown, `User` node created on first login and updated on the next"),
            ("Call any API endpoint without a token", "401"),
            ("Call the API with a token signed by another key", "401"),
            ("Fail login 5 times", "Account locked for 15 minutes"),
            ("Log in as a disabled user", "Disabled message, no session"),
            ("Log out, then press Back in the browser", "Landing page, no data shown, API calls return 401"),
            ("Wait past access token expiry while using the app", "Token refreshed without interrupting the user"),
        ],
    },
    {
        "id": "UC-04",
        "name": "Reset a forgotten password",
        "actor": "Guest",
        "secondary": "Keycloak, mail server",
        "owner": "Jovan",
        "priority": "Must",
        "req": ["FR-04", "NFR-02"],
        "br": [],
        "goal": "A user who forgot the password sets a new one and gets back into the account.",
        "stakeholders": [
            ("Guest", "wants to regain access quickly."),
            ("Admin", "wants the reset to reveal nothing about which emails have accounts."),
        ],
        "pre": ["The guest is on the Keycloak login page."],
        "trigger": "The guest selects **Forgot password**.",
        "main": [
            "The guest selects **Forgot password** and enters an email.",
            "Keycloak shows the same confirmation message whether or not the email has an account.",
            "If the account exists, Keycloak emails a reset link valid for 30 minutes.",
            "The guest follows the link.",
            "Keycloak asks for a new password twice and checks the realm policy.",
            "Keycloak saves the new password, ends the account's other sessions and signs the guest in.",
            "The web app completes the login as in [UC-03](uc-03.md), steps 5 to 8.",
        ],
        "alt": [
            ("3a", "No account for that email", ["No email is sent. The guest sees the same message as in step 2."]),
        ],
        "exc": [
            ("E1", "Link expired or used", "Keycloak shows that the link is invalid and offers to start again."),
            ("E2", "New password fails the policy", "Keycloak shows the failed rule. The old password stays valid."),
        ],
        "post_ok": "The account has a new password and every older session is ended.",
        "post_min": "Without a completed reset, the old password keeps working and nothing reveals whether the email exists.",
        "seq": """
sequenceDiagram
    actor G as Guest
    participant K as Keycloak
    participant M as Mail server
    participant W as Web app
    G->>K: Forgot password with email
    K-->>G: Same confirmation for any email
    K->>M: Reset link, if the account exists
    G->>K: Follow reset link
    K-->>G: New password form
    G->>K: New password twice
    K->>K: Check policy, save, end other sessions
    K-->>W: Redirect with authorization code
    W-->>G: Dashboard
""",
        "act": """
flowchart TD
    S((Start)) --> A[Select Forgot password]
    A --> B[Enter email]
    B --> C[Show same confirmation]
    C --> D{Account exists?}
    D -- no --> E((End))
    D -- yes --> F[Email reset link]
    F --> G[Follow link]
    G --> H{Link valid?}
    H -- no --> H1[Show invalid link, start again] --> A
    H -- yes --> I[Enter new password twice]
    I --> J{Policy met?}
    J -- no --> I
    J -- yes --> K[Save, end other sessions]
    K --> L[Signed in, dashboard] --> E
""",
        "impl": [
            ("Endpoint", "None in the backend. Keycloak reset credentials flow"),
            ("Configuration", "Forgot password on. Reset action token lifespan 30 minutes"),
            ("Screen", "Keycloak forgot password and update password pages"),
        ],
        "tests": [
            ("Reset with an existing email", "Email in Mailpit, new password works, old one fails"),
            ("Reset with an unknown email", "Same message, no email sent"),
            ("Use the link after 30 minutes", "Invalid link page"),
            ("Reset while logged in on another browser", "Other session ended"),
        ],
    },
    {
        "id": "UC-05",
        "name": "Edit profile and preferred language",
        "actor": "Any registered user",
        "secondary": "Keycloak",
        "owner": "Jovan",
        "priority": "Should",
        "req": ["FR-05", "NFR-09"],
        "br": [],
        "goal": "A user changes how their name appears and which language the interface uses.",
        "stakeholders": [
            ("User", "wants the change to apply at once, in every session."),
            ("Team", "wants Keycloak and the graph to hold the same values."),
        ],
        "pre": ["The user is logged in."],
        "trigger": "The user opens **Profile**.",
        "main": [
            "The user opens **Profile**.",
            "The web app loads the profile with `GET /api/v1/me`.",
            "The user changes the display name, the language, or both, and selects **Save**.",
            "The web app sends `PATCH /api/v1/me`.",
            "The API validates the input: display name 2 to 50 characters, language `sr` or `en`.",
            "The API updates the user in Keycloak through the admin API (first name and `locale` attribute).",
            "The API updates the `User` node with Q-04.",
            "The web app switches the interface language if it changed and shows **Saved**.",
        ],
        "alt": [
            ("3a", "The user wants to change email or password", [
                "The user selects **Security settings**.",
                "The web app opens the Keycloak account console, where email changes require a new verification.",
            ]),
        ],
        "exc": [
            ("E1", "Invalid input", "The API returns 422 with the field errors. Nothing changes."),
            ("E2", "Keycloak admin API fails", "The API returns 502 and does not touch the graph. The form keeps the user's input."),
        ],
        "post_ok": "Keycloak and the `User` node hold the new display name and language. The interface uses the new language.",
        "post_min": "On any error both stores keep the old values.",
        "seq": """
sequenceDiagram
    actor U as User
    participant W as Web app
    participant A as API
    participant K as Keycloak
    participant G as Neo4j
    U->>W: Open Profile
    W->>A: GET /api/v1/me
    A-->>W: Profile
    U->>W: Change name or language, Save
    W->>A: PATCH /api/v1/me
    A->>A: Validate
    A->>K: Update user via admin API
    K-->>A: OK
    A->>G: Q-04 update User
    A-->>W: Updated profile
    W-->>U: Saved, interface in new language
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open Profile]
    A --> B{Change email or password?}
    B -- yes --> C[Open Keycloak account console] --> E((End))
    B -- no --> D[Edit name or language, Save]
    D --> F{Input valid?}
    F -- no --> F1[Show field errors] --> D
    F -- yes --> G{Keycloak update OK?}
    G -- no --> G1[Show error, keep input] --> D
    G -- yes --> H[Update User node]
    H --> I[Apply language, show Saved] --> E
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/me`, `PATCH /api/v1/me`"),
            ("Queries", "Q-04 update `User` profile"),
            ("Screen", "Profile"),
        ],
        "tests": [
            ("Change language to English", "Interface switches at once, Keycloak `locale` is `en`, login page shows English next time"),
            ("Save a 1-character display name", "422, nothing changes"),
            ("Keycloak unreachable during save", "502, graph unchanged"),
        ],
    },
    {
        "id": "UC-06",
        "name": "Delete own account",
        "actor": "Any registered user",
        "secondary": "Keycloak",
        "owner": "Jovan",
        "priority": "Must",
        "req": ["FR-06", "NFR-04", "NFR-17"],
        "br": ["BR-14", "BR-15"],
        "goal": "A user removes their account and personal data from TorqueMind.",
        "stakeholders": [
            ("User", "wants their personal data gone, with a clear warning first."),
            ("Expert and admin", "want anonymous diagnoses and confirmed cases to stay for statistics and training."),
            ("Admin", "wants the system never left without an admin."),
        ],
        "pre": ["The user is logged in."],
        "trigger": "The user selects **Delete account** in **Profile**.",
        "main": [
            "The user selects **Delete account**.",
            "The web app explains what is deleted and what is kept anonymously, and asks the user to type their email to confirm.",
            "The user types the email and confirms.",
            "The web app sends `DELETE /api/v1/me`.",
            "The API checks that the user is not the last active admin.",
            "The API disables the account in Keycloak, so no new token can be issued.",
            "The API runs Q-02 in one transaction: the `User` node loses display name and Keycloak id and gets `deletedAt`, every current `OWNS` gets an end date, and the plates of those vehicles are cleared.",
            "The API deletes the account in Keycloak and writes an audit record.",
            "The web app logs out and shows a confirmation page.",
        ],
        "alt": [
            ("3a", "The user cancels", ["Nothing changes. The web app returns to **Profile**."]),
        ],
        "exc": [
            ("E1", "Last active admin", "The API returns 409 and explains that another admin must exist first. Nothing changes."),
            ("E2", "Graph transaction fails", "The API re-enables the Keycloak account and returns 500. Nothing else changes."),
            ("E3", "Keycloak delete fails after the graph change", "The account stays disabled in Keycloak and is listed for admin cleanup in the audit log. The user is logged out and sees the confirmation."),
        ],
        "post_ok": "The user cannot log in. No personal data remains in the graph. Diagnoses and confirmed cases stay without a link to a person.",
        "post_min": "If deletion fails before the graph change, the account works as before.",
        "seq": """
sequenceDiagram
    actor U as User
    participant W as Web app
    participant A as API
    participant K as Keycloak
    participant G as Neo4j
    U->>W: Delete account, type email
    W->>A: DELETE /api/v1/me
    A->>K: Count active admins if user is admin
    A->>K: Disable user
    A->>G: Q-02 anonymize User, close OWNS, clear plates
    G-->>A: Committed
    A->>K: Delete user
    A->>A: Audit record
    A-->>W: 204
    W->>K: End session
    W-->>U: Account deleted page
""",
        "act": """
flowchart TD
    S((Start)) --> A[Select Delete account]
    A --> B[Show consequences, ask for email]
    B --> C{Confirmed?}
    C -- no --> E((End))
    C -- yes --> D{Last active admin?}
    D -- yes --> D1[409, explain] --> E
    D -- no --> F[Disable in Keycloak]
    F --> G{Graph anonymization OK?}
    G -- no --> G1[Re-enable account, 500] --> E
    G -- yes --> H{Keycloak delete OK?}
    H -- no --> H1[Keep disabled, flag for admin cleanup] --> I
    H -- yes --> I[Audit record]
    I --> J[Log out, show confirmation] --> E
""",
        "impl": [
            ("Endpoints", "`DELETE /api/v1/me`"),
            ("Queries", "Q-02 anonymize user"),
            ("Screen", "Profile, delete confirmation dialog"),
        ],
        "tests": [
            ("Delete an owner with two vehicles and diagnoses", "Cannot log in, `User` anonymized, both `OWNS` closed, plates empty, diagnoses still counted in statistics"),
            ("Delete the only admin", "409, nothing changes"),
            ("Fail the graph transaction on purpose", "Account re-enabled and usable"),
            ("Type a wrong email in the confirmation", "Delete button stays disabled"),
        ],
    },
    {
        "id": "UC-07",
        "name": "Manage users and roles",
        "actor": "Admin",
        "secondary": "Keycloak",
        "owner": "Jovan",
        "priority": "Must",
        "req": ["FR-07", "NFR-17"],
        "br": ["BR-01", "BR-14"],
        "goal": "An admin finds users, grants or removes roles and disables or enables accounts.",
        "stakeholders": [
            ("Admin", "wants to promote mechanics and experts quickly and stop misuse."),
            ("Affected user", "wants the change to apply without logging in again."),
        ],
        "pre": ["The admin is logged in with the `admin` role."],
        "trigger": "The admin opens **Users**.",
        "main": [
            "The admin opens **Users**.",
            "The web app requests `GET /api/v1/admin/users` with an optional search text and page.",
            "The API reads users from the Keycloak admin API and adds vehicle and diagnosis counts from the graph with Q-03.",
            "The admin selects a user and changes roles (mechanic, expert, admin) or the enabled flag, then selects **Save**.",
            "The web app sends `PUT /api/v1/admin/users/{id}/roles` or `PUT /api/v1/admin/users/{id}/enabled`.",
            "The API checks that the change does not remove the last active admin.",
            "The API applies the change in Keycloak and writes an audit record with actor, target, old and new value.",
            "The web app shows the updated user. The change reaches the user's session at the next token refresh, within 5 minutes.",
        ],
        "alt": [
            ("2a", "Search", ["The admin types part of an email or name. The list filters as in step 3."]),
            ("4a", "Admin removes their own admin role", ["The web app asks for confirmation. If another active admin exists, the flow continues at step 5."]),
        ],
        "exc": [
            ("E1", "Last active admin", "The API returns 409. Nothing changes."),
            ("E2", "User no longer exists", "The API returns 404 and the list reloads."),
            ("E3", "Keycloak admin API fails", "The API returns 502. Nothing changes and no audit record is written."),
        ],
        "post_ok": "The user's roles or enabled flag are changed in Keycloak, and the change is in the audit log.",
        "post_min": "On any error the user's access is unchanged.",
        "seq": """
sequenceDiagram
    actor Ad as Admin
    participant W as Web app
    participant A as API
    participant K as Keycloak
    participant G as Neo4j
    Ad->>W: Open Users
    W->>A: GET /api/v1/admin/users
    A->>K: List users with roles
    A->>G: Q-03 counts per user
    A-->>W: Users page
    Ad->>W: Change roles, Save
    W->>A: PUT /api/v1/admin/users/id/roles
    A->>K: Count active admins
    A->>K: Update role mappings
    A->>A: Audit record
    A-->>W: Updated user
""",
        "act": """
flowchart TD
    S((Start)) --> A[Open Users]
    A --> B[List users, optional search]
    B --> C[Select user, change roles or enabled]
    C --> D{Removes last active admin?}
    D -- yes --> D1[409, explain] --> C
    D -- no --> F{Own admin role removed?}
    F -- yes --> F1{Confirmed?}
    F1 -- no --> C
    F1 -- yes --> G
    F -- no --> G[Apply in Keycloak]
    G --> H{Keycloak OK?}
    H -- no --> H1[502, nothing changed] --> C
    H -- yes --> I[Audit record]
    I --> J[Show updated user] --> E((End))
""",
        "impl": [
            ("Endpoints", "`GET /api/v1/admin/users`, `PUT /api/v1/admin/users/{id}/roles`, `PUT /api/v1/admin/users/{id}/enabled`"),
            ("Queries", "Q-03 counts per user"),
            ("Screen", "Admin, Users"),
        ],
        "tests": [
            ("Grant mechanic to an owner", "Role visible in Keycloak, user can search vehicles after the next token refresh"),
            ("Disable a user", "User cannot log in, refresh fails within 5 minutes"),
            ("Remove admin from the only admin", "409"),
            ("Call the endpoints as an expert", "403"),
            ("Check the audit log after a change", "Record with actor, target, old and new roles"),
        ],
    },
]
