# Scoping Study — Epic 8: Settings Hub, Enterprise Governance & Cognitive Routing

- **Status**: `in-design` — **Date**: 2026-10-30 — **Author**: Lead Architect (BMAD)
- **References**: AD-19 (modular boundaries), AD-20 (Core / packs), Story 3.2f (step taxonomy), Story 3.5 (Gates), Epic 7 (Service Principals)

## 0. Context and Objectives

ORCIA (DBOS / PostgreSQL 18, Outbox, agnostic Core + domain packs, Vite 6 / TanStack Router / Tailwind / Radix SPA) must centralize:
1. enterprise administration (`/settings/*`);
2. fine-grained permission governance (verbs × hierarchy);
3. cognitive LLM abstraction (tiers + autonomous routing);
4. durable initialization wizards (Zero Empty-State).

Principles: `AD-19` boundaries respected (`orcia_core.permissions`, `orcia_core.catalog`, new inference domain in `orcia_core`), HTTP schemas exclusively in `apps/api/.../schemas/`, regenerated OpenAPI SDK (0-diff), UI in `@orcia/ui`, French labels via typed i18n.

---

## 1. Granular & Hierarchical Permission Model (RBAC / ABAC)

### 1.1 Standardized Verbs

| Verb | Semantics |
|---|---|
| `create` | Create a resource within the scope |
| `read` | Read existence and configuration |
| `update` | Modify configuration |
| `delete` | Delete / archive |
| `execute` | Execute / use **without** reading configuration (e.g., launch a workflow, use a connector without seeing its secrets) |
| `grant` | Locally delegate permissions (controlled delegation) |

### 1.2 Hierarchy and Scoping

```
Organization -> Workspace / Domain -> Pack -> Resource -> Action
```

A permission = `(subject, scope_path, resource_type, verb, effect=ALLOW)` where `scope_path` is a materialized path (or PostgreSQL `ltree`) enabling ancestor resolution in **one query** (bounded recursive CTE, no N+1).

Subjects: user, group, role, AI Service Principal (Epic 7).

### 1.3 MVP Rules

- **Purely additive inheritance**: effective set = union of ALLOWs from ancestors and the node.
- **Confinement of `grant`**: `grant(S, P, v)` is allowed iff the issuer holds `v` on `P` (or an ancestor) **and** `grant` on `P`; `P` ⊆ issuer's perimeter. No escalation: delegated rights ≤ own rights. Every delegation is written to `audit_ledger` (append-only).
- Mutations remain subject to `RunAccessGuard` / `ScopeAccessGuard`; `READ_ONLY_OBSERVER` ⇒ `403 ERR_OBSERVER_MODE_READ_ONLY`.
- Domain errors in `orcia_core/permissions/errors.py` (inherits `OrciaDomainError`), RFC 9457 response with `trace_id`.

### 1.4 UX for Unauthorized Entities

Nominal: **passive discovery** — grayed-out visible entity, padlock + "`Non habilité`" badge, "`Demander l'accès`" action (`AccessRequested` Outbox event).

### 1.5 Evolution Trajectory (Action Items)

| ID | Extension | Model Impact |
|---|---|---|
| `ACTION_ITEM-8.1` | Priority `DENY` + `INHERITANCE_BLOCK` on sensitive sub-entities | column `effect ∈ {ALLOW, DENY}`, `inheritance_block` flag on the node; algorithm: DENY > ALLOW, inheritance cut-off at the blocked node |
| `ACTION_ITEM-8.2` | Contextual `execute` (`env == 'staging'`, token/run cap) | `conditions_jsonb` column evaluated by the broker (bounded mini-DSL, no `eval`) |
| `ACTION_ITEM-8.3` | `hidden_when_unauthorized: true` per object type | attribute on the resource type; API returns an indistinguishable `404`, never a padlock |

The MVP schema **reserves** these columns (nullable / neutral default) to avoid a breaking migration (Expand → Contract).

### 1.6 Data & Migrations

Incremental Alembic migration (raw SQL, tested `upgrade`/`downgrade`), UUIDv7 PKs: `permission_grants`, `resource_scopes` (tree), GIN/ltree index on `scope_path`. Default role seeding via `bootstrap/seeder.py` (idempotent upserts).

---

## 2. Cognitive Abstraction & Intelligent Model Routing

### 2.1 Logical Tiers

| Tier | Usage | Cost |
|---|---|---|
| `simple` | JSON extraction, classification, low latency | € |
| `medium` | Synthesis, spec drafting | €€ |
| `complex` | Heavy reasoning, architecture, adversarial agents (Blind Hunter, Edge Case Hunter) | €€€ |

Workflows reference **a tier**, never a physical model. The `tier → (provider, model, params)` mapping is configurable per workspace (`/settings/ai-models`), with a fallback chain per tier.

### 2.2 `auto` Option (Semantic Router)

- **Runtime** resolution from the step taxonomy (Story 3.2f) and Gate nature (Story 3.5).
- **Cascading Fallback**: execution on `simple`; if a **deterministic** gate fails ⇒ escalate to `medium` then `complex` (configurable cap, bounded escalation count).
- DBOS idempotence: the routing decision is a recorded DBOS `step` (replay without re-deciding); each attempt is audited (tier, model, cost, escalation reason) and feeds FinOps.
- Calls routed via LiteLLM behind an `InferenceRouterPort` port (outside `orcia_kernel`); in CI `DeterministicCassetteLLM` ($0).

### 2.3 Schema & Contract

```python
class InferenceTier(StrEnum):
    SIMPLE = "simple"
    MEDIUM = "medium"
    COMPLEX = "complex"
    AUTO = "auto"
```

Workflow-as-Code:
```yaml
steps:
  - id: summarize_spec
    inference_tier: medium      # simple | medium | complex | auto
```

Tables: `ai_providers`, `ai_tier_mappings(workspace_id, tier, provider_id, model, fallback_order, token_budget)`, `inference_attempts` (logical append-only). Field default: `auto` or `medium` (to be decided, cf. §6). Token budgets enforced per run and per period.

---

## 3. Frontend Architecture (TanStack Router)

Root layout `/settings`; `beforeLoad` checks `read` (view) vs `update`/`write` (edit) via the permission context loaded once (`/api/v1/shell`). Denial ⇒ redirect to "`Non habilité`" info view (no blank screen).

| Route | Content |
|---|---|
| `/settings/iam` | Users, groups, roles, AI Service Principals, delegation matrix |
| `/settings/connectors` | Federated catalog (Git, Jira, Confluence, DBs), `••••••••` secrets, healthchecks |
| `/settings/ai-models` | Providers, tier mapping, auto-routing, budgets |
| `/settings/packs` | Registry, discovery, dynamic activation (cf. ARCH-M10) |
| `/settings/workflows` | YAML templates, step taxonomy, Gate chaining |
| `/settings/audit` | Append-only audit trail, Outbox replay |

Generic components (`@orcia/ui`, no router / api-client imports):
- `<PermissionGuard mode="read|write|execute|grant">`: receives a resolved boolean/state via props; `fallback` = padlock + "`Non habilité`".
- `<SecretField>`: systematic masking, value never returned by the API (only `has_value` + fingerprint), explicit overwrite ("`Remplacer`"), never logged.

UX/UI rules: Direction C, tokens only, 2 typefaces max, WCAG AA, Mobile-First, `Escape` to close drawers, immediate feedback, FR i18n labels.

---

## 4. Initialization Journeys (Durable Wizards, Zero Empty-State)

| Wizard | Key Steps |
|---|---|
| Tech Lead / SDLC | Git + Jira, `specs/` detection, severity calibration of review agents |
| Business Owner (HR / Procurement) | Template, IS connectors, What-If thresholds, Anchor Card arbiters |
| Platform / Security Admin | Dual-mode OIDC SSO, encryption keys, DBOS retention |

Requirements:
- **Demo project** injected (idempotent seed) so no screen is empty.
- **Fail-fast connectivity tests**: deterministic DBOS workflows, short timeout, localized RFC 9457 error.
- **Progress persistence**: `wizard_sessions(state_jsonb, step, version)` table driven by a DBOS workflow; lossless resume, idempotent writes; entered secrets stored encrypted (vault), never in `state_jsonb`.

---

## 5. Story Breakdown

| Story | Scope | Dependencies |
|---|---|---|
| 8.1 | 6-verb engine + hierarchical scoping, migration, API, `grant` confinement tests | Epic 7.1 |
| 8.2 | Tiers + `auto` router + cascading fallback + budgets | 3.2f, 3.5 |
| 8.3 | `/settings/*` shell, `PermissionGuard`, i18n | 8.1 |
| 8.4 | Connectors hub + `SecretField` + healthchecks | 8.3, `ConnectorPort` (3.2e) |
| 8.5 | Workflows studio + packs registry | 8.2, 8.3 |
| 8.6 | Durable wizards + demo project | 8.1, 8.4 |

Recommended order: 8.1 → (8.2 ∥ 8.3) → 8.4 → 8.5 → 8.6. Tech Lead reports (`tech-lead-reports/{story-key}-tech-lead-report.md`) are produced story by story, with prior GitNexus analysis (`repo: "ORCIA"`).

## 6. Risks & Open Questions

1. Permission resolution performance on deep trees ⇒ `ltree` + Outbox-invalidated session cache.
2. Escalation risk via `grant` delegation ⇒ property-based tests (hypothesis) on the "delegated ≤ held" invariant.
3. Cost of `auto` cascades ⇒ escalation cap and FinOps alert.
4. Default workflow tier: `auto` vs `medium` — product decision required.
5. Secret leaks via wizard / audit ⇒ centralized redaction in `orcia_kernel`.
6. Potential dependency addition (native PostgreSQL `ltree`: no new dependency) — update ARCHITECTURE-SPINE + `lint_spine.py` if one is added.
