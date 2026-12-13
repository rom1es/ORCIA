---
status: final
stepsCompleted: ['step-01-validate-prerequisites', 'step-02-design-epics', 'step-03-create-stories', 'step-04-final-validation']
inputDocuments:
  - 'docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md'
  - 'docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md'
  - 'docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/architecture.md'
  - 'docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md'
  - 'docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md'
  - 'docs/planning-artifacts/research/stack-review-2026-10-27.md'
  - 'docs/planning-artifacts/research/modularity-analysis-2026-10-27.md'
  - 'docs/planning-artifacts/research/technical-frontend-spa-nextjs-vs-vite-tanstack-rou-2026-10-27/report.md'
  - 'docs/planning-artifacts/sprint-change-proposal-2026-10-27.md'
  - 'docs/planning-artifacts/research/architecture-decoupling-audit-2026-10-28.md'
  - 'docs/planning-artifacts/sprint-change-proposal-2026-10-30-epic8-and-ux-rework.md'
  - 'docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/draft-ux-principes-et-architecture-2026-10-30.md'
---

# ORCIA - Epic Breakdown

## Overview

This document provides the complete epic and story breakdown for ORCIA, decomposing the requirements from the PRD, UX Design if it exists, and Architecture requirements into implementable stories.

## Requirements Inventory

Full `FR-1..FR-36`, `NFR-*`, `AR-*`, `UX-DR*` definitions & coverage map live in [`epics/00-requirements-inventory.md`](epics/00-requirements-inventory.md).

## Epic Index

Individual epics and stories live in `docs/planning-artifacts/epics/epic-NN.md`.

| Epic | Title | File |
| :--- | :--- | :--- |
| Epic 1 | Governed Organization Bootstrapping, Autonomous Team Onboarding (`TEAM_LEAD`), Federated Catalog & Jira-Connected Permission Broker | [`epics/epic-01.md`](epics/epic-01.md) |
| Epic 2 | 4-Level Dynamic Ontology, Impact Simulation (*What-If*) & Hybrid RAG over Tripartite Graph (`Confluence ↔ Jira ↔ Git`) | [`epics/epic-02.md`](epics/epic-02.md) |
| Epic 3 | "Human-Led" Cockpit, Adaptive Assistant Agent, Durable Orchestration Engine & Fractal Sub-Workflows (`SUB_WORKFLOW <= 3`) | [`epics/epic-03.md`](epics/epic-03.md) |
| Epic 4 | Tri-Modal Gate Pipeline, Chunked Cognitive Validation & Execution Ecosystem (Jira Actions, Sandbox & IDE MCP) | [`epics/epic-04.md`](epics/epic-04.md) |
| Epic 5 | Real-Time Notification Center (`< 500ms`), Multi-Run Supervision, Multi-Level Workspace Control Center (`/workspaces`) & Mobile Companion Experience | [`epics/epic-05.md`](epics/epic-05.md) |
| Epic 6 | Executive Governance, Immutable Auditable Provenance, Consolidated FinOps (Internal LLMs + Remote MCP/Agent Telemetry) & Human Reversibility | [`epics/epic-06.md`](epics/epic-06.md) |
| Epic 7 | Contracted Autonomous Agents & Workflows, 12-Factor & OpenShift Observability Foundation, Idempotent Event Triggers & Post-Hoc Governance | [`epics/epic-07.md`](epics/epic-07.md) |
| Epic 8 | Post-Day-0 Settings Hub (`/settings/*`), 6-Verb Enterprise Governance (`RBAC/ABAC`), Abstract Cognitive Routing (`simple/medium/complex/auto` & Effort), Advanced Visual Studio (`Layers`, `Contract`, `Pre-prompt`) & Durable Initialization Wizards | [`epics/epic-08.md`](epics/epic-08.md) |
| Epic 9 | 4-Zone Ergonomic Shell (Portals / EXEMPLE Style), 2-Speed Federated Search `⌘K` (*Zero Layout Shift*), User Account (`UserSettingsModal`), Day-0 Onboarding (`Onboarding 1/6`) & Hybrid Contextual Help (`❓`) | [`epics/epic-09.md`](epics/epic-09.md) |
| Epic 10 | All-in-One `Mon Assistant` (EXEMPLE Style) — 4-Level Personalization (Mode A & Mode B), 3-Speed Routing (`TTFT < 1.2 s`), Deterministic Citations (`[S1]/[G1]/[O1]`) & Collaborative Thematic Folders (`📁 Folders`) | [`epics/epic-10.md`](epics/epic-10.md) |
| Epic 11 | Workspace Business Governance (5-Tab `Mes Espaces`, Causal Chain `DIRECTIVE ➔ NORM ➔ MECHANISM`, Tier 1b `Text-to-Starlark` Compiler `< 2 ms`, Glossary Lifecycle `✨ Pending validation`, 4-Level Artifact Routing), MCP/A2A Exposure & Test Bench `🔌` & `orcia-pack-builder` Studio | [`epics/epic-11.md`](epics/epic-11.md) |
| Epic 12 | End-to-End SPA Portal Integration (`apps/web`) — Cutover to 4-Zone Direction C Shell (8 Fixed Entries), Streamlined Cockpit, `Mon Assistant` (Epic 10), 5-Tab `Mes Espaces` & `orcia-pack-builder` Studio (Epic 11) | [`epics/epic-12.md`](epics/epic-12.md) |
| Epic 13 | Continuous Enhancements & Capability Traceability (Out-of-Epic Work Linked to the PRD) | [`epics/epic-13.md`](epics/epic-13.md) |
| Epic 14 | ORCIA Process Studio v2 — VSM Mapping (`ValueStreamMapSpec`), 5-Block Deterministic Agentic Studio (`Control-M`), Auto-Heal Multi-Level Gates (3x) & 4-Action HITL Portal (`specs/epic-09-process-studio/`) | [`epics/epic-14.md`](epics/epic-14.md) |
| Epic 15 | Architectural Simplification of Packs & Connectors (`packages/orcia-connectors`, Merging `orcia-kernel` into `orcia-core` & 100% Declarative Packs `packs/<domain>/`) (`specs/epic-10-packs-simplification/`) | [`epics/epic-15.md`](epics/epic-15.md) |
| Epic 16 | Reflexive Orchestration (`Mon Assistant`, `Mes Agents` & Goal-Driven Processes) and Articulation with Milestone-Driven Processes (`specs/epic-16-reflexive-agent-harness/`, `CAP-160`) | [`epics/epic-16.md`](epics/epic-16.md) |
| Epic 17 | IAM Governance Overhaul by Hierarchical Delegation, Modal Org Chart, Account Directory & `Mon Compte`, Core Connectors vs `Passthrough` Sources and `@orcia/ui` Shell | [`epics/epic-17.md`](epics/epic-17.md) |
| Epic 18 | Multi-Nature Workspace Sources Overhaul (`/workspaces/$wsId/sources`), Differential Freshness Engine (`SHA-256` & `24h` Probe), Standardized `codegraph-mcp` Tool Contract & Sovereign `GitNexus` Service | [`epics/epic-18.md`](epics/epic-18.md) |
| Epic 19 | Reliable AI Models Hub, 0-Token Discovery, Real Connectivity Testing & Semantic Embeddings (AD-24) | [`epics/epic-19.md`](epics/epic-19.md) |
| Epic 20 | Delegated Governance (`"Mon Organisation"` & Scoped Audit), PG18 Glossary & `ONTOLOGY_LEAD` Role, `"Mon Compte"` Consolidation (ChatGPT Style) and `"Profil"` Page | [`epics/epic-20.md`](epics/epic-20.md) |
| Epic 21 | Full User Journey Coverage (UJ-1..UJ-20), End-to-End Campaign with PostgreSQL 18 Truth, Final-State Captures, Cross UX/Architecture Audit & Epic 22 Preparation | [`epics/epic-21.md`](epics/epic-21.md) |
| Epic 22 | PostgreSQL 18 Truth E2E Remediation, Direction C Portals & Shell, Jargon Purge, CI Guards, Fail-Closed Hardening, Full Campaign & Epic 23 Initialization (`Stories 22.1`..`22.10` + `22.8a`) | [`epics/epic-22.md`](epics/epic-22.md) |
| Epic 23 | PG18/Redis Reset Unblocking, Authenticated SSE Transport, Zone 4 & `X/6` Onboarding, Direction C Sobriety, Anti-Goodhart Hardening, `52/52` Desktop Campaign & Conditional Closure | [`epics/epic-23.md`](epics/epic-23.md) |
| Epic 24 | Final `Case B` Post-`23.7` Remediation — PG18 Persistence (Staged Jira, MCP, VSM v2), UUIDv7 Triggers, Tailwind v4 CSS Overhaul, Zone 4 Navigation, Zero Jargon, User Fixes (`USER24-BUG-1..6`) & `52/52` Desktop Proof | [`epics/epic-24.md`](epics/epic-24.md) |
| Epic 25 | Day-0 Cockpit Sobriety, 9-Entry Shell (`Mon Organisation` & `Administration`), Automatic PG18 Personal Space, Reliable AI Models Hub & `Mon Assistant` / RAG Decoupling (AD-24) | [`epics/epic-25.md`](epics/epic-25.md) |
| Epic 26 | Unified, Governed & Persistent "Mon Assistant" Harness — Single Turn Engine, Governed Tool Loop, Real Context, Scope Security & Zero RAM State (AD-3, AD-15, AD-19, AD-24, proposed AD-25) | [`epics/epic-26.md`](epics/epic-26.md) |
| Epic 27 | English-Only Development & Documentation Governance, 100% Bilingual FR/EN Web Application & Deterministic i18n Controls (`AD-17`, `AD-19`, RFC 9457) | [`epics/epic-27.md`](epics/epic-27.md) |
| Epic 28 | Unified "Mes Espaces" (`/workspaces`) 5-Tab Screen, Component De-Duplication & Direction C Sobriety (`Stories 28.1`..`28.4`) | [`epics/epic-28.md`](epics/epic-28.md) |
| Epic 29 | Canonical Page Headers (`<OrciaPageHeader />`), Multi-Workspace Scope & `CONFIDENTIAL_RESTRICTED` Hardening, Visual Grammar & Cross-Screen Consistency (`Stories 29.1`..`29.7`) | [`epics/epic-29.md`](epics/epic-29.md) |
| Epic 30 | Honest Save Semantics, Clean Conversational Prompts, Real PG18 Process Runs & Focus Review, and Agent Lifecycle Hardening (`Stories 30.1`..`30.6`) | [`epics/epic-30.md`](epics/epic-30.md) |
| Epic 31 | Declarative APM-Compatible Business Packs, Unified Workspace Activation, Qualified Namespacing & Pack Composer (`Stories 31.1`..`31.7`) | [`epics/epic-31.md`](epics/epic-31.md) |
| Epic 32 | Test Pyramid Pruning, Token Economy & Anti-Bloat Tech Debt (`Stories 32.1`..`32.5`) | [`epics/epic-32.md`](epics/epic-32.md) |
| Epic 33 | Space-Centric UX Redesign — Alternative A (`Stories 33.1`, `33.2a`, `33.2b`, `33.3`..`33.5`, `AD-14` A3) | [`epics/epic-33.md`](epics/epic-33.md) |
| Epic 34 | Test Estate Rationalization, Speed, True Coverage & Anti-Padding Governance (Wave 1 `34.1`–`34.4i`, `34.6a1`–`34.6b`; Wave 2 `34.6c`, `34.7`, `34.5a`–`34.5b`) | [`epics/epic-34.md`](epics/epic-34.md) |
