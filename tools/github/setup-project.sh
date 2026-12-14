#!/usr/bin/env bash
# Creates labels, milestones (phases), issues and a GitHub Project board for TorqueMind.
#
# Usage:
#   VLADIMIR=<his-github-login> ./tools/github/setup-project.sh
#   DRY_RUN=1 ./tools/github/setup-project.sh        # only prints what it would do
#
# Safe to run again: existing labels are updated, existing milestones and issues
# (same title) are skipped. Set PROJECT_NUMBER to reuse an existing project.

set -euo pipefail

OWNER="${OWNER:-JovanVidovic96}"
REPO="${REPO:-TorqueMind}"
JOVAN="${JOVAN:-JovanVidovic96}"
VLADIMIR="${VLADIMIR:-}"
DOCS="https://jovanvidovic96.github.io/TorqueMind"
FULL="$OWNER/$REPO"

if [[ "${DRY_RUN:-0}" == "1" ]]; then
  gh() {
    echo "gh $*" >&2
    case "$*" in
      "project create"*) echo 99 ;;
      "issue create"*) echo "https://github.com/$FULL/issues/0" ;;
    esac
  }
fi

# ---------------------------------------------------------------- labels
echo "== Labels"
while IFS='|' read -r name color desc; do
  [[ -z "$name" ]] && continue
  gh label create "$name" --repo "$FULL" --color "$color" --description "$desc" --force >/dev/null
done <<'EOF'
area:infra|5319e7|Repository, Docker, CI, deployment
area:db|0e8a16|Neo4j schema, migrations, queries
area:auth|b60205|Keycloak, tokens, accounts, roles
area:garage|1d76db|Vehicles, VIN, history
area:diagnosis|d93f0b|Diagnosis engine and results
area:knowledge|0052cc|Catalog and knowledge base
area:experience|006b75|Service cases, review, statistics
area:ml|fbca04|Neural network, training, ML service
area:frontend|c5def5|React app shell and shared UI
area:docs|bfdadc|Documentation
type:feature|a2eeef|Use case or feature
type:chore|ededed|Setup and maintenance
type:learning|f9d0c4|Learning a technology
priority:must|b60205|Required for v1
priority:should|fbca04|Planned for v1
priority:could|c2e0c6|Only if time allows
EOF

# ---------------------------------------------------------------- milestones
echo "== Milestones"
existing_ms="$(gh api "repos/$FULL/milestones?state=all&per_page=100" --jq '.[].title' 2>/dev/null || true)"
while IFS='|' read -r title due desc; do
  [[ -z "$title" ]] && continue
  if grep -qxF "$title" <<<"$existing_ms"; then
    echo "   skip $title"
    continue
  fi
  gh api "repos/$FULL/milestones" -f title="$title" -f due_on="${due}T21:59:59Z" -f description="$desc" >/dev/null
done <<'EOF'
Phase 0 Foundation|2027-01-10|Docs v0.1 build in CI, docker compose up starts every container, login redirects to Keycloak
Phase 1 Core|2027-02-14|Register, verify, log in, add a vehicle; expert edits the knowledge base
Phase 2 Diagnosis|2027-03-14|First end-to-end diagnosis from text and codes, with explanation
Phase 3 Experience|2027-04-04|Confirmed case shows up as a similar case; model trained with app data is active. Feature freeze.
Phase 4 Release|2027-04-25|Public deployment, PDF documentation and slides ready
EOF

# ---------------------------------------------------------------- project
echo "== Project"
if [[ -z "${PROJECT_NUMBER:-}" ]]; then
  PROJECT_NUMBER="$(gh project create --owner "$OWNER" --title "TorqueMind" --format json --jq '.number')"
  gh project link "$PROJECT_NUMBER" --owner "$OWNER" --repo "$FULL" >/dev/null
fi
echo "   project number $PROJECT_NUMBER"

# ---------------------------------------------------------------- issues
# Format: milestone | owner (J, V or empty) | labels | title | use case id or empty
echo "== Issues"
existing_issues="$(gh issue list --repo "$FULL" --state all --limit 500 --json title --jq '.[].title' 2>/dev/null || true)"

create_issue() {
  local ms="$1" who="$2" labels="$3" title="$4" uc="$5"
  if grep -qxF "$title" <<<"$existing_issues"; then
    echo "   skip $title"
    return
  fi
  local body=""
  if [[ -n "$uc" ]]; then
    local n="${uc#UC-}"
    body+="Specification: [$uc]($DOCS/use-cases/uc-$n/)"$'\n\n'
    body+="## Definition of done"$'\n'
    body+="- [ ] API endpoints with request and response models"$'\n'
    body+="- [ ] Business rules and Cypher queries as specified"$'\n'
    body+="- [ ] Screen in Serbian and English"$'\n'
    body+="- [ ] Test cases from the specification pass"$'\n'
    body+="- [ ] Use case page updated if anything changed"$'\n'
  else
    body+="See the roadmap in the [documentation]($DOCS/)."$'\n\n'
    body+="## Definition of done"$'\n'
    body+="- [ ] Work done and reviewed in a pull request"$'\n'
    body+="- [ ] Documentation updated where affected"$'\n'
  fi
  local args=(issue create --repo "$FULL" --title "$title" --body "$body" --label "$labels" --milestone "$ms")
  case "$who" in
    J) args+=(--assignee "$JOVAN") ;;
    V) [[ -n "$VLADIMIR" ]] && args+=(--assignee "$VLADIMIR") ;;
  esac
  local url
  url="$(gh "${args[@]}")"
  gh project item-add "$PROJECT_NUMBER" --owner "$OWNER" --url "$url" >/dev/null
  echo "   + $title"
}

while IFS='|' read -r ms who labels title uc; do
  [[ -z "$ms" || "$ms" == \#* ]] && continue
  create_issue "$ms" "$who" "$labels" "$title" "$uc"
done <<'EOF'
# ---------- Phase 0 Foundation
Phase 0 Foundation|J|area:infra,type:chore,priority:must|Repository layout: frontend, backend, ml, shared, infra, docs|
Phase 0 Foundation|J|area:infra,type:chore,priority:must|Docker Compose with Neo4j, Keycloak, PostgreSQL and Mailpit|
Phase 0 Foundation|J|area:auth,type:chore,priority:must|Keycloak realm export: clients, roles, password policy, email settings|
Phase 0 Foundation|J|area:infra,type:chore,priority:must|Backend skeleton: FastAPI app, settings, health, Neo4j driver|
Phase 0 Foundation|J|area:db,type:chore,priority:must|Migration runner and migrations V001 to V004 (constraints, indexes, full-text, vector)|
Phase 0 Foundation|J|area:infra,type:chore,priority:must|CI: lint, type checks and tests for backend and frontend|
Phase 0 Foundation|J|area:auth,type:feature,priority:must|Web app login redirect to Keycloak with OIDC and PKCE|
Phase 0 Foundation|V|area:frontend,type:chore,priority:must|Frontend skeleton: Vite, React, TypeScript, Mantine, routing|
Phase 0 Foundation|V|area:frontend,type:chore,priority:must|App shell: layout, navigation by role, Serbian and English texts|
Phase 0 Foundation|V|area:knowledge,type:chore,priority:must|List of supported models and engines for the catalog|
Phase 0 Foundation|J|area:ml,type:chore,priority:must|Agree the cause list (network labels) with Vladimir|
Phase 0 Foundation|J|area:ml,type:chore,priority:must|Download and explore the NHTSA complaints dataset|
Phase 0 Foundation|J|area:docs,type:chore,priority:must|Confirm Neo4j with the professor|
Phase 0 Foundation|J|area:docs,type:chore,priority:should|Docs part 2: API, ML, security, operations|
Phase 0 Foundation|V|area:docs,type:chore,priority:should|Docs part 2: test plan and user manual outline|
Phase 0 Foundation|V|area:frontend,type:learning,priority:must|Learn Python basics and the backend layout|
Phase 0 Foundation|V|area:frontend,type:learning,priority:must|Learn React and TypeScript basics|
Phase 0 Foundation|J|area:ml,type:learning,priority:must|Learn PyTorch basics and train a toy classifier|
# ---------- Phase 1 Core
Phase 1 Core|J|area:auth,type:feature,priority:must|UC-01 Register an account|UC-01
Phase 1 Core|J|area:auth,type:feature,priority:must|UC-02 Verify email address|UC-02
Phase 1 Core|J|area:auth,type:feature,priority:must|UC-03 Log in and log out|UC-03
Phase 1 Core|J|area:auth,type:feature,priority:must|UC-04 Reset a forgotten password|UC-04
Phase 1 Core|J|area:auth,type:feature,priority:should|UC-05 Edit profile and preferred language|UC-05
Phase 1 Core|J|area:auth,type:feature,priority:must|UC-06 Delete own account|UC-06
Phase 1 Core|J|area:auth,type:feature,priority:must|UC-07 Manage users and roles|UC-07
Phase 1 Core|J|area:infra,type:feature,priority:must|Audit log writer and AuditEvent listing|
Phase 1 Core|V|area:garage,type:feature,priority:must|UC-10 Add a vehicle manually|UC-10
Phase 1 Core|V|area:garage,type:feature,priority:must|UC-12 Edit or remove a vehicle|UC-12
Phase 1 Core|V|area:garage,type:feature,priority:must|UC-13 View a vehicle's history|UC-13
Phase 1 Core|V|area:garage,type:feature,priority:must|UC-14 Find a vehicle by VIN or plate|UC-14
Phase 1 Core|V|area:knowledge,type:feature,priority:must|UC-25 Look up a DTC code|UC-25
Phase 1 Core|V|area:knowledge,type:feature,priority:must|UC-40 Manage the vehicle catalog|UC-40
Phase 1 Core|V|area:knowledge,type:feature,priority:must|UC-41 Manage DTC codes|UC-41
Phase 1 Core|V|area:knowledge,type:feature,priority:must|UC-42 Manage symptoms, causes, components and solutions|UC-42
Phase 1 Core|V|area:knowledge,type:feature,priority:must|UC-43 Link knowledge base items|UC-43
Phase 1 Core|V|area:knowledge,type:chore,priority:must|Seed data import for catalog and knowledge base|
Phase 1 Core|V|area:frontend,type:chore,priority:must|Shared components and typed API client from OpenAPI|
Phase 1 Core|J|area:ml,type:chore,priority:must|Training examples for the first cause groups|
Phase 1 Core|J|area:ml,type:feature,priority:must|TF-IDF baseline with evaluation report|
# ---------- Phase 2 Diagnosis
Phase 2 Diagnosis|J|area:ml,type:chore,priority:must|Choose the multilingual encoder by testing Serbian examples|
Phase 2 Diagnosis|J|area:ml,type:feature,priority:must|Network v1: training, evaluation and MLflow tracking|
Phase 2 Diagnosis|J|area:ml,type:feature,priority:must|ML service: predict, embed, model, load, health|
Phase 2 Diagnosis|J|area:diagnosis,type:feature,priority:must|UC-20 Run a diagnosis|UC-20
Phase 2 Diagnosis|J|area:diagnosis,type:feature,priority:must|UC-21 View a diagnosis result and its explanation|UC-21
Phase 2 Diagnosis|V|area:garage,type:feature,priority:should|UC-11 Add a vehicle from its VIN|UC-11
Phase 2 Diagnosis|V|area:diagnosis,type:feature,priority:must|UC-23 View own diagnosis history|UC-23
Phase 2 Diagnosis|V|area:knowledge,type:feature,priority:should|UC-26 Browse the knowledge base|UC-26
Phase 2 Diagnosis|V|area:diagnosis,type:feature,priority:must|UC-61 Accept the disclaimer before the first diagnosis|UC-61
Phase 2 Diagnosis|V|area:infra,type:chore,priority:must|Playwright setup and first end-to-end flows|
# ---------- Phase 3 Experience
Phase 3 Experience|J|area:diagnosis,type:feature,priority:should|UC-22 View similar confirmed cases|UC-22
Phase 3 Experience|J|area:experience,type:feature,priority:should|UC-44 Review confirmed cases for training|UC-44
Phase 3 Experience|J|area:ml,type:feature,priority:must|UC-50 Manage training examples|UC-50
Phase 3 Experience|J|area:ml,type:feature,priority:must|UC-51 Train a model version|UC-51
Phase 3 Experience|J|area:ml,type:feature,priority:must|UC-52 Evaluate and activate a model version|UC-52
Phase 3 Experience|J|area:ml,type:feature,priority:could|UC-53 View model performance over time|UC-53
Phase 3 Experience|J|area:ml,type:chore,priority:must|Model card draft|
Phase 3 Experience|V|area:diagnosis,type:feature,priority:must|UC-24 Confirm the real fault after repair|UC-24
Phase 3 Experience|V|area:experience,type:feature,priority:must|UC-30 Record a service case|UC-30
Phase 3 Experience|V|area:experience,type:feature,priority:should|UC-60 View statistics|UC-60
Phase 3 Experience|V|area:docs,type:chore,priority:should|User manual draft|
# ---------- Phase 4 Release
Phase 4 Release|J|area:db,type:chore,priority:must|EXPLAIN and PROFILE before and after indexes, fill the table|
Phase 4 Release|J|area:auth,type:chore,priority:must|Security review and threat model|
Phase 4 Release|J|area:infra,type:chore,priority:must|Server deployment with Caddy, TLS and daily Neo4j dump|
Phase 4 Release|J|area:docs,type:chore,priority:must|Final architecture docs and model card|
Phase 4 Release|V|area:infra,type:chore,priority:must|End-to-end flows for the main use cases|
Phase 4 Release|V|area:docs,type:chore,priority:must|Traceability matrix and test reports|
Phase 4 Release|V|area:docs,type:chore,priority:must|Final user manual and PDF export|
Phase 4 Release|J|area:docs,type:chore,priority:must|Defense slides (together with Vladimir)|
Phase 4 Release|V|area:docs,type:chore,priority:must|Defense rehearsal (together with Jovan)|
EOF

echo
echo "Done. Open https://github.com/users/$OWNER/projects/$PROJECT_NUMBER"
