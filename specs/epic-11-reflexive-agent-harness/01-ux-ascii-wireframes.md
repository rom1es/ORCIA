---
document_type: UX_SPECIFICATION_AND_ASCII_WIREFRAMES
epic_id: EPIC-11
version: "2.0.0"
target_app: "apps/web (React 19, Tailwind CSS, Radix UI) & packages/ui"
---

# UX/UI Specifications & ASCII Mockups (v2) — Non-Deterministic vs Deterministic (DBOS) Orchestration

This document presents the **4 key screens** illustrating how non-deterministic orchestration (Antigravity style) natively powers **My Assistant**, **My Agents**, and **Non-Deterministic Processes**, while **DBOS** remains selectable for **Deterministic Processes**.

---

## SCREEN 1: "My Assistant" & "My Agents" — Live 100% Non-Deterministic Orchestration (`/assistant`)

Here, no DBOS workflow is involved. `ReflexiveAsyncRuntime` dynamically breaks the question down into introspection micro-steps (`Thought`, `Check`, `Analyzed #L1-200`) streamed live over SSE.

```text
+----------------------------------------------------------------------------------------------------------------------+
| [ORCIA]  Space : [ SDLC Pack · Portal Core v ]   Interlocutor : [ 🤖 Assistant / @CRL-Archi ]   Effort : [Deep]      |
| Engine : [⚡ Reflexive Non-Deterministic Orchestration (Without DBOS)]                                                |
+----------------------------------------------------------------------------------------------------------------------+
| [≡] |  ACTIVE CONVERSATION                                                        | 📄 SOURCE INSPECTOR              |
|     |-----------------------------------------------------------------------------|----------------------------------|
|  🏠 |                                                                             | File   : capabilities.yaml       |
| >💬 |  +-----------------------------------------------------------------------+  | Source : catalog://git/crl-back  |
|  📁 |  | 👤 go for both items in a dedicated git branch                        |  | Range  : Lines #L200-561    [✕]  |
|  🔀 |  +-----------------------------------------------------------------------+  |----------------------------------|
|  🤖 |                                                                             |  199 |     max_attempts: 3       |
|  🛡️ |  Checking git worktrees and running dev servers ⌄                           | >200 | capabilities:             |
|  ⚙️ |                                                                             | >201 |   revocation_check:       |
|     |    Thought for 13s ›                                                        | >202 |     mode: strict_crl      |
|     |                                                                             | >203 |     timeout_ms: 1500      |
|     |    Check git status and current branch ›                                    | >204 |     fallback: deny        |
|     |                                                                             | >205 |   certificate_parse:      |
|     |    Analyzed  M↓ TECH-LEAD-REPORT-TEMPLATE.md #L1-101                        | >206 |     x509_version: 3       |
|     |                                                                             |  ... | ...                       |
|     |    Analyzed  Y  capabilities.yaml #L1-200                                   | >559 |   audit_trail:            |
|     |                                                                             | >560 |     append_only: true     |
|     |    Analyzed  Y  capabilities.yaml #L200-561  ◄── [Clicked : open on right]  | >561 |     hash_algo: sha256     |
|     |                                                                             |----------------------------------|
|     |    Thought for 9s ›                                                         | [📋 Copy range #L200-561]        |
|     |                                                                             | [🔗 Open in Git]                 |
|     |    Check git branches and recent commits ›                                  |                                  |
|     |                                                                             |                                  |
|     |    Thought for 9s ›                                                         |                                  |
|     |                                                                             |                                  |
|     |    Check modification timestamps of working tree files ›                    |                                  |
|     |                                                                             |                                  |
|     |    Thought for 7s ›                                                         |                                  |
|     |                                                                             |                                  |
|     |    Check git worktrees and running dev servers ›                            |                                  |
|     |                                                                             |                                  |
|     |    ◌ Working... (Dynamic planning · 3,120 tokens)           [⏹️ Stop]      |                                  |
|     |-----------------------------------------------------------------------------|                                  |
|     | [ Sources : All sources v ] [ @Call an Agent ] [ /Skill ]                   |                                  |
|     | [ Ask a question or request an action...                              ] [↑] |                                  |
+----------------------------------------------------------------------------------------------------------------------+
```

---

## SCREEN 2: Orchestration Mode Selection in "My Processes" (Non-Deterministic vs Deterministic DBOS)

In the **My Processes** screen (`/processes` and `/processes/studio/$workflowId`), the author explicitly chooses whether their process is **Non-Deterministic (Agentic)** or **Deterministic (DBOS)**:

```text
+----------------------------------------------------------------------------------------------------------------------+
| [ORCIA]  Create / Configure a Business Process                                           Status : [Draft v1.0-draft] |
+----------------------------------------------------------------------------------------------------------------------+
|                                                                                                                      |
|  CHOOSE THE ORCHESTRATION MODE FOR THIS PROCESS :                                                                    |
|                                                                                                                      |
|  +========================================================+ +------------------------------------------------------+ |
|  | [●] ⚡ NON-DETERMINISTIC PROCESS (DYNAMIC / AGENTIC)   | | ( ) 🛡️ DETERMINISTIC PROCESS (DURABLE / DBOS)        | |
|  |--------------------------------------------------------| |------------------------------------------------------| |
|  | • Engine : `ReflexiveProcessPlanner` (Without DBOS).   | | • Engine : `DBOS Transact` (SQL State Machine).      | |
|  | • Behavior : You define the goal, the output contract, | | • Behavior : You fix the exact order of steps,       | |
|  |   and the available agents/tools. The orchestrator     | |   committee milestones, and return loops. DBOS       | |
|  |   dynamically breaks down and adapts steps on the fly  | |   guarantees resumption over several weeks           | |
|  |   (just like Antigravity).                             | |   (Time-travel & PostgreSQL checkpoints).            | |
|  | • Best for : Exploration, ad-hoc audits, documentation | | • Best for : Regulated processes, SAFe lifecycle,    | |
|  |   generation, fast cross-cutting analysis.             | |   architecture committees, multi-week HR onboarding. | |
|  +========================================================+ +------------------------------------------------------+ |
|                                                                                                                      |
|  NON-DETERMINISTIC PROCESS CONFIGURATION (SELECTED MODE) :                                                           |
|  +----------------------------------------------------------------------------------------------------------------+  |
|  | 1. Process name * : [ Audit and update of architecture documentation                                         ] |  |
|  | 2. Goal & Intent entrusted to the Non-Deterministic Planner * :                                                |  |
|  |    [ Inspect recent Git commits and sprint Jira tickets, detect gaps against current Confluence              ] |  |
|  |    [ documentation, verify API contracts, and prepare the sourced update draft.                              ] |  |
|  |                                                                                                                |  |
|  | 3. Agents & Skills dynamically mobilizable by the process :                                                    |  |
|  |    [🤖 @CRL-Architecture-Study ×] [🤖 @Orcia-Documentation-Writer ×] [🧩 diagrammes-mermaid ×] [+ Add]         |  |
|  |                                                                                                                |  |
|  | 4. Output Guardrails (Executed at the end of the dynamic plan before human handoff) :                          |  |
|  |    • Deterministic Gates : [☑️ Verify Contract sections]  [☑️ Mermaid syntax]                                  |  |
|  |    • Probabilistic Gates : [☑️ @Blind-Hunter (Risk threshold : 0.70)]                                          |  |
|  |    • External Write      : [🔒 Mandatory Write-Preview Gate on Confluence & Jira]                              |  |
|  +----------------------------------------------------------------------------------------------------------------+  |
|                                                                                     [▷ Test]        [💾 Save Process]|
+----------------------------------------------------------------------------------------------------------------------+
```

---

## SCREEN 3: Execution of a Non-Deterministic Process vs Deterministic DBOS Process

When a **Non-Deterministic** process runs, it builds its tree of steps and agent delegations on the fly before the user's eyes:

```text
+----------------------------------------------------------------------------------------------------------------------+
| PROCESS EXECUTION : Audit and update archi docs                  Mode : [⚡ Non-Deterministic Process (Without DBOS)] |
+----------------------------------------------------------------------------------------------------------------------+
|  Dynamic Process Planning & Execution ⌄                                                                              |
|                                                                                                                      |
|    Thought for 8s ›  "First I will inspect recent commits on crl-back, then read the Confluence page..."             |
|                                                                                                                      |
|    Check recent commits on repository crl-back (branch main) ›                                                       |
|                                                                                                                      |
|    Analyzed  TS crl-back/src/controllers/cert.controller.ts #L1-145                                                  |
|                                                                                                                      |
|    Delegated to @CRL-Architecture-Study : Impact analysis of new /v2/revoke endpoint ⌄                               |
|      ├── Thought for 6s ›                                                                                            |
|      ├── Analyzed  Y  openapi-crl.yaml #L80-210                                                                      |
|      └── ✓ Impact summary produced (2 schema changes detected)                                                       |
|                                                                                                                      |
|    Delegated to @Orcia-Documentation-Writer : Update section 4 of the architecture dossier ⌄                         |
|      ├── Analyzed  M↓ doc-architecture-crl.md #L120-260                                                              |
|      └── ✓ Markdown draft generated with updated Mermaid diagram                                                     |
|                                                                                                                      |
|  ───► Automatic pass through the Output Gates Pipeline :                                                             |
|       [🟢 Deterministic Gate : Markdown Contract & Mermaid OK (18ms)]                                                |
|       [🟢 Adversarial Gate : @Blind-Hunter Score 0.15 < 0.70 OK]                                                     |
|                                                                                                                      |
|  +----------------------------------------------------------------------------------------------------------------+  |
|  | 👤 FINAL HUMAN VALIDATION OF DELIVERABLE (Side-by-Side Diff)                                                   |  |
|  | [👁️ Inspect Diff (#L120-260)]      [✅ Accept & Publish to Confluence]      [✏️ Amend]      [↩ Re-run]         |  |
|  +----------------------------------------------------------------------------------------------------------------+  |
+----------------------------------------------------------------------------------------------------------------------+
```
