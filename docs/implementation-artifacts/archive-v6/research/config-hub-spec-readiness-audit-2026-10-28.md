---
title: "Specification Readiness Audit — ORCIA Configuration & Settings Hub"
type: research
date: 2026-10-28
status: draft
author: "Principal System Architect (adversarial spec review)"
related:
  - docs/planning-artifacts/epics.md
  - docs/implementation-artifacts/sprint-status.yaml
  - docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md
  - docs/planning-artifacts/research/architecture-decoupling-audit-2026-10-28.md
action_item: EPIC-08-CONFIG-HUB
---

# Specification Readiness Audit — Configuration & Settings Hub

## 0. Summary

- The **Core** is well specified (dual-mode auth, federated catalog, permission broker, outbox, `ConnectorPort`, DBOS engine).
- The ***post-Day 0* administration layer** is specified nowhere: configuration today goes solely through bootstrap workflows (`init-organization`, `init-workspace`, `init-datasource`, `init-user` — Story 1.5 / `AD-16`), and no spec covers subsequent **modification**, **rotation**, or **revocation**.
- Four architectural decisions block spec drafting. They must be settled in an ADR (`AD-21`) before any story:
  1. **Admin authorization model**: the codebase relies on roles (`PLATFORM_ADMIN`, `TEAM_LEAD`…), 5 dissociated permissions, and `ScopeAccessGuard`. **There is no `admin:settings:*`-style scope.**
  2. **Write-only secrets contract**: it must reuse `DEC-SEC-01` (`SecretRef`, `SecretProviderPort`) rather than inventing a parallel mechanism.
  3. **Propagation semantics** of a parameter change to running DBOS runs (replay determinism).
  4. **Meaning of pack "activation"**: packs are discovered via `entry_points` (`AD-20`) at process startup. Hot-reloading *code* is therefore impossible by construction; only *per-scope activation* and *configuration* can be dynamic.
- Recommendation: create a **dedicated Epic 8** ("Administration, Configuration Hub & Extension Lifecycle"). Its boundaries must be explicit so it does not duplicate stories 3.3, 6.1, 6.2, and 7.1.

> [!NOTE]
> Review basis: `spec-1-1` through `spec-3-2f`, `epics.md`, `sprint-status.yaml` (including `action_items` SEC-01..03, DEC-*), `ARCHITECTURE-SPINE.md` (`AD-16`, `AD-19`, `AD-20`), and the codebase (`permissions/crypto.py`, `orchestration/engine.py`, `apps/web/src/features/admin/`, migrations `0013`/`0014`).
> For specs `2-x` and `3-2b..3-2f`, only the header and summary in `epics.md` were re-read, not the details of every I/O matrix.

---

## 1. Coverage Matrix

| Domain | Reusable Existing Assets | Missing | Architectural Risk |
|---|---|---|---|
| **1. Platform, Security & Access** | `spec-1-2`: OIDC + local Argon2id, TOTP, `JwtSessionManager`, `OrgUnit`, `TEAM_LEAD`, 5 permissions. `spec-1-4`: Passthrough / Service Principal, `PassthroughVaultCipher` (AES-256-GCM). `spec-1-5`: initial config via `init-organization`. Story 7.1 (backlog): scoped Service Principal identity. | Post-Day 0 CRUD for OIDC providers (edit, disable, test connection). Service Principal lifecycle (create, rotate, revoke) outside 7.1. Local auth policy. Key rotation (`SEC-02` open). Formal catalog of admin capabilities. | **High**. Lockout risk (disabling the only IdP while local auth is off, or removing the last `PLATFORM_ADMIN`). Scope escalation risk (a `TEAM_LEAD` modifying an ORG-scoped setting). |
| **2. Integration Hub** | `spec-1-3`: federated catalog, URI resolver, CAS. `spec-3-2e`: `ConnectorPort`, `orcia.connectors` registry, `connector_schemes` table. `spec-2-3`: incremental differential indexing. `workspace_datasources` (ERD), `init-datasource`. | Admin API for datasource **instances** (credentials, URL, project/space). `test-connection` endpoint. Sync scheduling and status (last success, error, next run). Connector credential masking contract. | **Medium**. Silent expired credentials leading to undiagnosable `[STALE_WARNING]`. Token rotation during an in-flight `ConnectorInvoker` call. |
| **3. AI Providers & Policies** | `LiteLLMAdapter` (3.2b). "2 model families" invariant at `init-organization` (`AD-16` / `AD-10`). `budget_max_usd` per root run (`engine.py:L123`). Story 6.2 (backlog): FinOps and circuit breakers. Story 4.2 (backlog): model orthogonality. | Persistent registry of models and providers (alias, family, endpoint, `SecretRef`). **Hierarchical** budgets ORG → TEAM → WORKSPACE. Guardrails (allowed models per scope). Admin screen. | **High**. Budget is a **per-run snapshot**: lowering a quota does not affect in-flight runs. Removing a model pinned in `run-lock.json` breaks resume. |
| **4. Business Pack Registry** | `AD-20`: `orcia-pack-*` packs as `uv` packages, 4 `entry_points` registries, `core-without-sdlc` CI job. `spec-3-2e`: Core / SDLC pack separation. | Distinction between **installed** (discovered via `entry_points`) and **activated per scope** (ORG / TEAM / WORKSPACE). Config schema exposed by each pack (JSON Schema). Core ↔ pack version compatibility check. Behavior on deactivation. | **Medium**. Deactivating a pack used by active runs causes DBOS resume failures. Promising "hot-reloading" code is unachievable (`entry_points` are read at startup). |
| **5. Orchestration Studio** | `spec-3-1`: workflow-as-code, templates, `run-lock.json`, `SUB_WORKFLOW <= 3`. `spec-3-2f`: `ConnectorInvoker` (retries, `Retry-After`, circuit breaker), error taxonomy. Story 3.3 (backlog): conversational composition `@xyflow/react`. Catalog promotion cycle (`spec-1-3`). | Execution policies (retries, timeouts, circuit breaker) as **versioned, editable objects**. Today they live in code. Link between editor ↔ catalog promotion. | **High** if specified as a duplicate. A parallel "studio" CRUD next to the catalog would create two sources of truth for workflow definitions. The visual editor must remain in 3.3. |
| **6. Governance, Audit & Outbox** | `spec-3-2c`: `domain_events_outbox`, `OutboxRelayPort`. Append-only triggers (`audit_ledger`, `blackboard_snapshots`). Story 6.1 (backlog): provenance ledger and export. | Audit log of **configuration changes** (who, what, before/after as hashes). Outbox console: backlog, DLQ, targeted and bounded replay. Retention policy. | **Medium**. Poorly bounded outbox replay duplicates side effects if a consumer is not idempotent. Secret leak in outbox or audit payloads (cf. `DEC-SEC-01`). |

### Unaddressed Frontend Impacts (Cross-Cutting)

- **Routes**: only `apps/web/src/features/admin/index.tsx` exists, and `apps/web/src/routes/` has no `admin` route. A `/admin` layout route is needed with typed children (`/admin/acces`, `/admin/integrations`, `/admin/ia`, `/admin/packs`, `/admin/politiques`, `/admin/gouvernance`), guarded by a `beforeLoad` check on capabilities. That guard remains UX convenience: **the backend is the authority**.
- **Forms**: synchronous validation derived from generated OpenAPI types (`openapi-fetch`). "Async" validation is limited to explicit actions (`test-connection`, `dry-run`), never per keystroke. Adding a client schema library (Zod) **is not in the spine**: decide in `AD-21` (and `lint_spine.py`) or drop it.
- **Secret fields**: dedicated `@orcia/ui` component (`SecretField`: "configured / not configured" state, fingerprint, *Replace* / *Clear* actions). It must never pre-fill a value.
- **Concurrency**: `ETag` / `If-Match`. On `412`, a conflict screen displays the server version.
- **i18n**: all strings go in `locales/{fr,en}.ts`, and RFC 9457 error codes are localized.

---

## 2. Data Model & Security Isolation

### 2.1 Where Settings Live: 3 Tiers, Each Exclusive

| Tier | Contents | Mutability | Existing Reference |
|---|---|---|---|
| **Env / infra** | DB/Redis/S3 URLs, master keys (`ORCIA_PASSTHROUGH_MASTER_KEYS`, `ORCIA_JWT_SIGNING_SECRETS`) | Redeployment only | `SEC-01` (SOPS + age), `SEC-02` (keyring) |
| **Relational system tables** | Versioned functional settings per scope (`GLOBAL / BU / TEAM / WORKSPACE`): IdP, datasources, models, budgets, pack activation, policies | Admin API, versioned, audited | To be created (`Story 8.1`) |
| **Secrets** | Git/Jira/Confluence tokens, LLM keys, OIDC client secrets, Service Principal credentials | Write-only via API | Today `PassthroughVaultCipher` (encrypted column). Target: `SecretRef` + `SecretProviderPort` (`DEC-SEC-01`) then DEK/KEK envelope (`SEC-03`) |

Rule: a settings table **never** stores a secret value, only a `secret_ref` (UUIDv7) pointing to secret storage. This isolates rotation and the future migration to Vault/KMS.

### 2.2 Formal Authorization Check

- **Finding**: no text-scope model (`admin:settings:*`, `admin:packs:*`) exists. Authorization relies on hierarchical roles, dissociated permissions, and `ScopeAccessGuard` / `RunAccessGuard`.
- **Recommendation** (to record in `AD-21`): do not introduce a second scope system. Instead, define a typed `AdminCapability` enum in `orcia_core.permissions`, resolved from role and scope:

| Capability | `PLATFORM_ADMIN` | `BU_DIRECTOR` | `TEAM_LEAD` | `READ_ONLY_OBSERVER` |
|---|---|---|---|---|
| `IDENTITY_MANAGE` (IdP, local auth) | GLOBAL | — | — | read → mutation `403 ERR_OBSERVER_MODE_READ_ONLY` |
| `PRINCIPAL_MANAGE` (Service Principals) | GLOBAL | BU | TEAM (own SPs) | same |
| `DATASOURCE_MANAGE` | GLOBAL | BU | TEAM / WORKSPACE | same |
| `AI_PROVIDER_MANAGE` / `BUDGET_MANAGE` | GLOBAL | BU (budget) | WORKSPACE (budget ≤ parent cap) | same |
| `PACK_ENABLE` | GLOBAL | BU | WORKSPACE (if enabled above) | same |
| `OUTBOX_REPLAY` | GLOBAL only | — | — | — |

- **Enforcement point**: every mutation endpoint calls `ScopeAccessGuard.require(capability, scope)` **in the domain service** (not only in the router). A programmatic call therefore cannot bypass the check.
- **Anti-lockout invariants**, verified in the same transaction:
  - at least one active `PLATFORM_ADMIN`;
  - at least one active authentication method;
  - a child's budget does not exceed the parent's cap.
- **Traceability**: each mutation writes, **in the same transaction**, a `SettingsChanged` event to `domain_events_outbox`. It contains the list of modified keys, the before/after hash, and the actor, **never any value**. Audit (`audit_ledger`, 6.1) consumes this event.

### 2.3 "Instant" Pickup by Running DBOS Workflows

Core constraint: a DBOS workflow is **deterministically replayed** on resume. Reading a mutable setting in the workflow body (outside a step) makes replay non-deterministic. Every setting must therefore be classified:

| Class | Examples | Semantics | Mechanism |
|---|---|---|---|
| **Pinned to run** | Model / alias, pack version, workflow definition, retry policy | Frozen at start, stable for the entire run (reproducibility) | `run-lock.json` (existing, `spec-3-1`). A change applies **only to new runs**. |
| **Checked at each step boundary** | Service Principal revocation, datasource deactivation, pack deactivation, kill-switch | Takes effect at the **next step**, never mid-call in flight | Synchronous check by the Permission Broker at the start of each step (already compliant with "permissions = synchronous call"). Failure is recorded as a step result, hence replayable. |
| **Checked at each costly call** | LLM quotas and budgets | Takes effect at the **next LLM call** | Replace the `root_run.budget_max_usd` snapshot (`engine.py:L123`) with a check against a hierarchical consumption ledger inside the step making the call. Coordinate with 6.2. |

- **Cache invalidation**: per-scope `settings_version` counter. Reads occur inside the step and go through an in-memory cache validated by a cheap version query. No new dependency. Redis pub/sub, already in the stack, remains a later optimization.
- **SLA to write in the spec**: "instant" means *at latest at the next step boundary or the run's next LLM call*. An already-dispatched call is not interrupted, except via the 7.4 kill-switch.
- **Removal of a pinned object** (model, pack): rejected with `409 ERR_RESOURCE_PINNED_BY_ACTIVE_RUNS`. The error returns the list of active runs and offers *Drain* (block new runs, wait for active ones to finish) or *Force* (`PLATFORM_ADMIN` only, runs transitioned to `FAILED` with an audited reason).

---

## 3. Specification Organization & Breakdown

### 3.1 Dedicated Epic or Distributed?

**Dedicated Epic: `Epic 8 — Administration, Configuration Hub & Extension Lifecycle`.** Reasons:
- all 6 domains share a common foundation (versioned settings, secret contract, `AdminCapability`, `/admin` layout, `SettingsChanged` event). Splitting them across epics would duplicate this foundation or create cross-epic dependencies;
- post-Day 0 administration is a coherent deliverable that can be demoed and prioritized independently.

**Boundaries, to avoid duplication:**

| Stays in Existing Epic | Epic 8 Provides |
|---|---|
| 3.3: visual editor / workflow composition | Versioned execution policies referenced by the editor |
| 6.1: `audit_ledger` and compliance export | `SettingsChanged` events + "configuration changes" view |
| 6.2: FinOps accounting and circuit breakers | Hierarchical budget configuration; 6.2 consumes and enforces |
| 7.1: autonomy contract and SP identity for autonomous runs | Generic SP lifecycle (create, rotate, revoke) reused by 7.1 |

### 3.2 Spec Files to Author

We keep the current flat convention `docs/implementation-artifacts/spec-{story-key}.md` (no subfolders), one Tech Lead report per story, and `8.x` numbering to avoid collisions with `spec-3-1`.

| Story | Spec File (prefix) | Scope |
|---|---|---|
| **8.0** | `spec-8-0-adr-modèle-de-configuration-autorisation-admin-…` | ADR `AD-21` + spine update: 3 storage tiers, `AdminCapability`, `SecretInput` / `SecretStatus` contract, propagation classes (§2.3), meaning of pack "activation", Zod decision. **Doc + short spike, no feature.** |
| **8.1** | `spec-8-1-socle-settings-versionnés-secretfield-layout-admin-…` | `platform_settings` migration (UUIDv7, scope, `version`, `etag`, `secret_ref`). Service and port. `SettingsChanged` via outbox. `/api/v1/admin/*` router (schemas in `apps/api/schemas/admin_*.py`). TanStack `/admin` layout. `@orcia/ui` `SecretField` component. Canary secret test. |
| **8.2** | `spec-8-2-administration-identité-accès-oidc-service-principals-…` | IdP CRUD + `test-connection`. Local auth policy. SP lifecycle (create, rotate, revocation effective at next step). Anti-lockout invariants. Depends on `SEC-02`. |
| **8.3** | `spec-8-3-hub-d-intégration-instances-datasources-synchro-…` | `workspace_datasources` instance CRUD on top of `connector_schemes`. Form driven by the config schema declared by each connector. `test-connection`. Sync scheduling and status. Credential rotation. |
| **8.4** | `spec-8-4-fournisseurs-ia-registre-de-modèles-budgets-hiérarchiques-…` | Model / provider registry (LiteLLM). 2-family invariant maintained. ORG → TEAM → WORKSPACE budgets. Enforced at next LLM call. `409` guard on pinned model. **Subject to `PROC-01`** (touches engine). |
| **8.5** | `spec-8-5-registre-des-packs-activation-par-périmètre-config-…` | Installed inventory (`entry_points`) vs activated per scope. Pack-provided config JSON Schema. Version compatibility. Drain / Force on deactivation. |
| **8.6** | `spec-8-6-politiques-d-exécution-versionnées-relances-timeouts-…` | Retry / timeout / circuit-breaker policies as catalog items (existing promotion cycle), referenced by workflows and pinned in `run-lock.json`. Read by `ConnectorInvoker`. **Subject to `PROC-01`.** |
| **8.7** | `spec-8-7-console-gouvernance-changements-config-outbox-dlq-rejeu-…` | Config changes view (on top of 6.1). Outbox monitoring (backlog, DLQ). Targeted, bounded, idempotent replay (`OUTBOX_REPLAY`). Retention. |

### 3.3 Ordering & Dependencies

```mermaid
graph LR
  ADR["8.0 ADR AD-21"] --> S1["8.1 Settings foundation"]
  SEC02["SEC-02 keyring"] --> S2
  DECSEC["DEC-SEC-01 SecretRef"] --> S1
  S1 --> S2["8.2 Identity & access"]
  S1 --> S3["8.3 Integration hub"]
  S1 --> S4["8.4 AI & budgets"]
  S1 --> S5["8.5 Packs"]
  S4 --> E62["6.2 FinOps"]
  S1 --> S6["8.6 Execution policies"]
  S2 --> E71["7.1 Autonomy contract"]
  E61["6.1 audit_ledger"] --> S7["8.7 Governance console"]
  S1 --> S7
```

**DoR (all 8.x stories)**
- `AD-21` accepted, spine updated, `lint_spine.py` at `0 findings`.
- Tech Lead report Section 1 written, GitNexus impact (`repo: "ORCIA"`) performed.
- Spec I/O matrix & edge cases covering at minimum the applicable §3.4 cases.

**DoD (all 8.x stories)**
- 5 `AD-17` layers, coverage ≥ 90%, SDK `0-diff`, RFC 9457 localized `fr` / `en`.
- `READ_ONLY_OBSERVER` → `403` tested on every mutation.
- **Canary secret test**: the value appears in no API response, log, `domain_events_outbox`, `audit_ledger`, `step_executions`, or `dbos.*`.
- `If-Match` mandatory, `412` tested.
- `SettingsChanged` emitted exactly once per mutation (replay idempotence).
- `PROC-01` for 8.4 and 8.6.
- Tech Lead report Section 3 and `gitnexus_detect_changes()`.

### 3.4 Mandatory Edge Cases for the Specs

1. **Mask round-trip**: client sends back the masked value and overwrites the secret. The `SecretInput` contract (§4.2) forbids this structurally.
2. Two admins edit concurrently: `412 ERR_SETTINGS_VERSION_CONFLICT`.
3. Disabling the last IdP or last `PLATFORM_ADMIN`: `422 ERR_ADMIN_LOCKOUT_PREVENTED`.
4. `TEAM_LEAD` writing a GLOBAL / BU scope: `403 ERR_SCOPE_ACCESS_DENIED`.
5. Budget lowered below current consumption: runs blocked at the next LLM call, notification sent, no retroactive failure.
6. Removing a model or pack pinned by active runs: `409` + Drain / Force.
7. Credential rotation during an in-flight connector call: the in-flight call keeps the old version, the next one uses the new version (keyring `SEC-02`).
8. Outbox replay on a non-idempotent consumer: replay rejected if the consumer is not declared idempotent; bounded batches.
9. Reading a setting inside a DBOS workflow body (outside a step): forbidden, with a guard test.
10. Uninstalled pack (absent from `entry_points`) yet still enabled in DB: `ORPHANED` status displayed, no startup crash.

---

## 4. Critical Contracts

### 4.1 Typical Admin Resource Envelope (Response)

```json
{
  "resource_id": "0192f3a1-7c2b-7d6e-a1ff-b9d6c8e5f9ab",
  "kind": "datasource",
  "scope": { "level": "WORKSPACE", "id": "0192f3a0-…" },
  "version": 7,
  "etag": "W/\"sha256:3f1c…\"",
  "updated_at": "2026-10-28T22:58:12Z",
  "updated_by": { "user_id": "0192…", "display_name": "Marc D." },
  "data": {
    "connector_scheme": "jira",
    "base_url": "https://acme.atlassian.net",
    "project_keys": ["PAY", "RISK"],
    "sync": { "mode": "INCREMENTAL", "cron": "*/15 * * * *", "enabled": true }
  },
  "secrets": {
    "api_token": {
      "configured": true,
      "fingerprint": "sha256:9a41e0c2",
      "updated_at": "2026-10-20T08:00:00Z",
      "updated_by": "0192…"
    }
  },
  "status": { "health": "OK", "last_sync_at": "2026-10-28T22:45:00Z", "last_error_code": null }
}
```

- `data` contains **no** secret: secrets are isolated in `secrets`, which the backend serializes exclusively as `SecretStatus`.
- `fingerprint` = first 8 hex chars of the value's SHA-256, **salted with `resource_id`**, to prevent cross-resource correlation. The last 4 characters are not exposed (too revealing on short keys).

### 4.2 Mutation (Request): Write-Only Secret

```http
PATCH /api/v1/admin/datasources/0192f3a1-…
If-Match: W/"sha256:3f1c…"
Content-Type: application/json
```

```json
{
  "data": { "project_keys": ["PAY", "RISK", "OPS"] },
  "secrets": {
    "api_token": { "action": "keep" }
  }
}
```

`SecretInput` is a discriminated union, with no implicit default:

| `action` | Fields | Effect |
|---|---|---|
| `keep` | — | No change (default if key is omitted) |
| `set` | `value: SecretStr` | Encrypts, creates a new `secret_ref` version, logs rotation |
| `clear` | — | Deletes; rejected if the secret is required by an active resource |

Pydantic v2 sketch (in `apps/api/src/orcia_api/schemas/admin_common.py`, never in `orcia-core`):

```python
class SecretKeep(BaseModel):
    action: Literal["keep"] = "keep"


class SecretSet(BaseModel):
    action: Literal["set"]
    value: SecretStr = Field(min_length=1, max_length=8192)


class SecretClear(BaseModel):
    action: Literal["clear"]


SecretInput = Annotated[SecretKeep | SecretSet | SecretClear, Field(discriminator="action")]


class SecretStatus(BaseModel):  # response only
    configured: bool
    fingerprint: str | None
    updated_at: datetime | None
    updated_by: UUID | None
```

Errors (RFC 9457, invariant `error_code`):

| Status | `error_code` |
|---|---|
| `403` | `ERR_OBSERVER_MODE_READ_ONLY`, `ERR_SCOPE_ACCESS_DENIED` |
| `409` | `ERR_RESOURCE_PINNED_BY_ACTIVE_RUNS` |
| `412` | `ERR_SETTINGS_VERSION_CONFLICT` |
| `422` | `ERR_VALIDATION_FAILED`, `ERR_ADMIN_LOCKOUT_PREVENTED` |
| `428` | `ERR_PRECONDITION_REQUIRED` (missing `If-Match`) |

### 4.3 Masking: Covered Surfaces

| Surface | Rule |
|---|---|
| API responses | `SecretStatus` only; Schemathesis contract test: no `value` field in output |
| `structlog` logs / OTel attributes | `SecretStr` / `SecretRef` masking processor (`DEC-SEC-01`) |
| `domain_events_outbox`, `audit_ledger` | Field allowlist; key names + fingerprints only |
| `step_executions`, `dbos.*` | Step receives a `SecretRef`, resolved at the last moment and never returned as a step result |
| Frontend | `SecretField` never retains the value after submission; no `localStorage`, no TanStack Query cache for secret mutations |

### 4.4 Outbox Replay (8.7)

```json
POST /api/v1/admin/outbox/replays
{ "event_ids": ["0192…", "0192…"], "consumer": "audit_finops.settings_projection", "dry_run": true }
```

- Replay **by ID list or bounded filter** (max 500 events). `dry_run` defaults to `true`, matching the `--dry-run` convention of maintenance scripts.
- Replay targets a **specific consumer**, declared idempotent in its registry. Otherwise: `422`.
- The replay request itself is an audited event.

---

## 5. Prioritized Action Plan

> [!IMPORTANT]
> No week estimates here: sizing belongs to `bmad-sprint-planning` once `AD-21` is accepted.

| Phase | Stories | Objective | Prerequisites |
|---|---|---|---|
| **P0 — Decision** | 8.0 | Settle the 4 blocking decisions (§0); spine up to date | — |
| **MVP** | 8.1 → 8.2 (SP revocation, IdP edit) → 8.3 → 8.4 | Administer post-Day 0 without redeployment: access, integrations, models and budgets, guaranteed propagation at next step | `DEC-SEC-01`, `SEC-02` |
| **V2** | 8.5, 8.6, 8.7 | Per-scope pack activation, versioned execution policies, governance / outbox console | 6.1 for 8.7; 3.3 to use 8.6 in the editor |
| **V3 / outside Epic 8** | `SEC-03` (Vault/KMS) | DEK/KEK envelope; replaces 8.1's adapter without changing the API contract | 8.1 (stable contract) |

### Next Steps

1. Validate this audit (PO / Architect).
2. Draft `AD-21` via `bmad-architecture` (spine update mode).
3. Add Epic 8 and its stories in `epics.md` via `bmad-create-epics-and-stories`, then `development_status` in `sprint-status.yaml` via `bmad-sprint-planning`.
4. Close action item `EPIC-08-CONFIG-HUB` once these steps are complete.
