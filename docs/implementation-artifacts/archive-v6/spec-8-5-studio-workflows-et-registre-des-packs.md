# Implementation Specification — Story 8.5: Visual Workflow Studio (`Contract`, `Pre-prompt`, `COUCHES · N`) & Business Packs Registry (`AD-21`, `UX-DR18`)

- **Story Key**: `8-5-studio-workflows-et-registre-des-packs`
- **Epic**: `Epic 8` (`AD-20`, `AD-21`, `UX-DR18`)

## 1. Acceptance Criteria & Invariants
1. **5 Lifecycle Tabs & SemVer Immutable Fork**:
   - `PUBLISHED`, `DRAFT`, `TRASH`, `ACTIVE_RUNS`, `PAUSED_ARBITRATION` tabs with real-time counters.
   - Any `PUBLISHED` revision (`v1.0.0`) is immutable; clicking `Edit` (`Modifier`) creates a `v1.1.0-draft` fork in `DRAFT`.
2. **Top Governance Bar (`<WorkflowTopGovernanceBar />`)**:
   - `AI Pre-prompt` (`Pré-prompt IA`) pinned by `sha256` fingerprint.
   - `Workflow Contract` (`Contrat du workflow`): typed parameters `p_1..p_n` bound to the Ontology and mandatory Markdown sections verified by deterministic structure Gate.
   - `▷ Test` (`▷ Tester`): isolated *What-If* execution (`external_writes_count == 0`).
3. **Per-Step Least Privilege & `<LayersInspectorPopover />` Inspector (`COUCHES · N`)**:
   - Per-step connector binding in `READ_ONLY` vs `READ_WRITE_STAGED` mode.
   - Composite `SUB_WORKFLOW` nodes expose their sub-layers in 3 zones (`Inputs`, `Capabilities`, `Deliverables`) with `enabled: false -> SKIPPED` toggle without breaking the parent DAG.
4. **Business Packs Registry (`/settings/packs`)**:
   - `ACTIVE`, `DISABLED`, `DRAINING`, `ORPHANED` statuses and `HTTP 409 ERR_RESOURCE_PINNED_BY_ACTIVE_RUNS` guard.
