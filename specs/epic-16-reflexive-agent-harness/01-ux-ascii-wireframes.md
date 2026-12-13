---
document_type: UX_SPECIFICATION_AND_ASCII_WIREFRAMES
epic_id: EPIC-16
version: "2.1.0"
target_app: "packages/ui (@orcia/ui — Radix UI, OrciaIcon, tokens.css) & apps/web (React 19, TanStack Router)"
---

# UX/UI Specifications & ASCII Mockups (v2.1) — Unified Reflexive Trace & Business Choice "Goal vs Milestones"

In accordance with the decisions locked with **Sally (`🎨`)** and **Winston (`🏗️`)**:
1. **Zero technical terms** in the UI, badges, and contextual help (`0` mentions of `DBOS`, `asyncio`, `SQL`, `Redis`, `SSE`, `Claim-Check`, `deterministic`, `non-deterministic`).
2. **No distracting engine banner** in `My Assistant`; strict retention of the **2 modes** `Standard` and `Deep`.
3. **Pure visual components in `packages/ui`** (`<AgentExecutionTrace />` and `<SourceLineInspectorDrawer />`), centralized `<OrciaIcon />` icons, RGAA `Escape` closing, and clean substitution inside the 4-Zone Shell without crushing the center column.
4. **Explicit separation** between **`■`** (*Stop immediately*) in the input bar and **`[Synthesize now]`** in the footer of the active trace.

---

## SCREEN 1: "My Assistant" (`/assistant`) — Unified Collapsible Trace & Line Inspector Drawer

```text
+----------------------------------------------------------------------------------------------------------------------+
| [ORCIA]  Space : [ 📦 Space · Portal Core v ]                                                       [🔎 ⌘K] [❓] [👤] |
+----------------------------------------------------------------------------------------------------------------------+
| [≡] |  ACTIVE CONVERSATION                                                        | 📄 SOURCE EXCERPT                |
|     |-----------------------------------------------------------------------------|----------------------------------|
|  🏠 |  +-----------------------------------------------------------------------+  | capabilities.yaml          [✕]   |
| >💬 |  | Prepare the impact analysis and verify the capabilities registry      |  | Repository : crl-back            |
|  📦 |  +-----------------------------------------------------------------------+  | Inspected lines : #L200-561      |
|  🤖 |                                                                             |----------------------------------|
|  ☍  |  Checking sources and capabilities registry ⌄                               |  199 |     max_attempts: 3       |
|  🛡️ |    Thinking for 13s ›                                                       | >200 | capabilities:             |
|  ⚙️ |    Checking : repository status and active branch ›                         | >201 |   revocation_check:       |
|  ❓ |    Analyzed · [M↓] TECH-LEAD-REPORT-TEMPLATE.md #L1-101                     | >202 |     mode: strict_crl      |
|     |    Analyzed · [Y]  capabilities.yaml #L1-200                                | >203 |     timeout_ms: 1500      |
|     |    Analyzed · [Y]  capabilities.yaml #L200-561  ◄── [Clicked : open]        |  ... | ...                       |
|     |    Thinking for 7s ›                                                        | >560 |     append_only: true     |
|     |    ◌ Analysis in progress…                         [Synthesize now]         | >561 |     hash_algo: sha256     |
|     |-----------------------------------------------------------------------------|----------------------------------|
|     | [Deep ▾] [ @Agent ] [ /Skill ]                                              | [Copy excerpt #L200-561]         |
|     | [ Ask a question or request an action…                                ] [■] | [Open original source]           |
+----------------------------------------------------------------------------------------------------------------------+
```

---

## SCREEN 2: `My Processes` Workshop (`/processes/studio/$workflowId`) — 5-Block Architecture Preserved

Blocks 1, 3, 4, and 5 remain invariant; the steering selector adapts **Block 2** without losing draft input:

```text
+----------------------------------------------------------------------------------------------------------------------+
| [ORCIA]  Process Workshop · Documentation audit and update                                    Status : [In draft]    |
+----------------------------------------------------------------------------------------------------------------------+
|  HOW WOULD YOU LIKE TO STEER THIS PROCESS ?                                                                          |
|  +========================================================+ +------------------------------------------------------+ |
|  | (●) Goal-driven process (adaptive)                     | | ( ) Milestone-driven process (guaranteed steps)      | |
|  | You define the expected outcome and the mobilizable    | | You define the exact order of steps, expected human  | |
|  | agents; search chaining adapts to discovered           | | validations, and rework loops across the entire    | |
|  | elements.                                                | | case lifecycle.                                      | |
|  +========================================================+ +------------------------------------------------------+ |
|                                                                                                                      |
|  BLOCK 1 · INPUTS & OUTPUT CONTRACT (Expected sections)                                                              |
|  BLOCK 2 · ASSIGNED GOAL & MOBILIZABLE AGENT TEAM :                                                                  |
|    • Business goal * : [ Inspect recent changes, detect gaps against documentation, and...                       ]   |
|    • Mobilizable agents : [@CRL-Architecture-Study ×] [@Orcia-Documentation-Writer ×] [+ Add an agent]               |
|  BLOCK 3 · AUTHORIZED TOOLS & SKILLS                                                                                 |
|  BLOCK 4 · AUTOMATED & ADVERSARIAL QUALITY CHECKS                                                                    |
|  BLOCK 5 · HUMAN VALIDATION & CONFIRMATION BEFORE EXTERNAL WRITE                                                     |
+----------------------------------------------------------------------------------------------------------------------+
```
