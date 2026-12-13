## Epic 13: Continuous Evolutions & Capability Traceability (Out-of-Epic Work Linked to the PRD)

Ensure that no functional evolution delivered outside a Story remains orphaned: every ad-hoc functional request is linked to a PRD FR, a `CAP-xxx` capability in `docs/product/capabilities.yaml`, and a retroactive `13.x` Story. Hygiene tasks (cleanup, accessibility, wiring, refactoring) are not features: they are handled as NFRs / guardrails.
**FRs covered:** `FR-31`, `FR-32`, `FR-33`, `FR-34`, `FR-35`, `FR-36` (retroactive linking of out-of-epic work).

### Story 13.1: Capabilities Registry, CI Coverage Check & PRD v2 Regularization

As a Product Owner / Tech Lead,
I want a single registry of delivered capabilities linked to the PRD, epics, and real surfaces, checked in CI,
So that I know at any moment what is in place, its origin (epic or ad-hoc), and that every new route or router is linked to a capability.

**Acceptance Criteria:**

**Given** `docs/product/capabilities.yaml`
**When** `pnpm site:check` runs
**Then** it fails if an `id` is duplicated, a mandatory field is missing, an `FR-n` does not exist in the PRD, or an SPA route or FastAPI router is neither referenced by a capability nor listed in `coverage_exemptions` with a reason
**And** PRD v2.0 defines `FR-31` through `FR-36` (§4.10) and the FR Coverage Map references them.

### Story 13.2 (Template): Retroactive Functional Evolution `13.x`

Every ad-hoc functional request creates a Story `13.x` (linked to the relevant `FR-3x`) along with a `CAP-xxx` entry or update; the Tech Lead report includes the `Capabilities` field.
