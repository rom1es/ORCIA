---
document_type: UX_SPECIFICATION_AND_ASCII_WIREFRAMES
epic_id: EPIC-09
version: "2.0.0"
target_app: "apps/web (React 19, TanStack Router, Tailwind CSS, Radix UI)"
---

# UX/UI Specification & ASCII Wireframes (v2) — Progressive Disclosure

To eliminate cognitive overload (Trade-off #3), the interface clearly separates **two usage levels**:
1. **Business Governance & Value Stream (`/processes` & `/processes/vsm/$vsmId`)**: End-to-end mapping, *Today vs With agents* comparison, return loops, and launching unit workflows.
2. **Bounded Workflow Engineering Workshop (`/processes/studio/$workflowId`)**: 5-block **BMC Control-M**-style layout + Copilot on the left + `Design | Test What-If | YAML` modes (without the redundant `LAYERS` popup from EXEMPLE).

---

## SCREEN 1: "My Processes" Hub — Value Streams (VSM) & Unit Workflows (`/processes`)

```text
+----------------------------------------------------------------------------------------------------------------------+
| [ORCIA]  Space : [ SDLC Pack · Portal Core v ]   Health : [● DBOS OK] [● S3 OK]       Role : [Archi / Write] [Romain]|
+----------------------------------------------------------------------------------------------------------------------+
| [≡] |  MY PROCESSES & VALUE STREAMS                                                      [+ New Express Workflow]    |
|     |  Explore the team's value stream or directly run a unit agentic workflow.                                      |
|  🏠 |                                                                                                                |
|  💬 |  +----------------------------------------------------------------------------------------------------------+  |
|  📁 |  | 🗺️ TEAM VALUE STREAM (MACRO-VSM MAP)                                                                     |  |
| >🔀 |  |----------------------------------------------------------------------------------------------------------|  |
|  🤖 |  | From idea to production · Portal Core agentic workflow (Pack : orcia-pack-sdlc)                          |  |
|  🛡️ |  | 4 Phases · 11 Steps (6 AI-augmented) · 5 Human passage points ◆ · 8 Return loops ↩                        |  |
|  ⚙️ |  |                                                                                                          |  |
|     |  |   [01 Funnel]──►[02 In review]──►◆──►[03 Archi]──►[04 Req]─────►◆──►[05 Prio]──►[06 US]──►◆──►[08 Dev]   |  |
|     |  |                       ▲          :         ▲                    :                   ▲     :             |  |
|     |  |                       +==========+         +====================+                   +=====+             |  |
|     |  |                                                                                                          |  |
|     |  | [ 🗺️ Open Interactive Map (Today / With Agents / Compare) ]                   [ 🎬 Launch Presentation ] |  |
|     |  +----------------------------------------------------------------------------------------------------------+  |
|     |                                                                                                                |
|     |  UNIT EXECUTABLE WORKFLOWS (DURABLE DBOS ENGINE)                                                               |
|     |  Filters : [● Published (3)]  ( Drafts (1) )  ( Active Runs (2 · 🔶 1 Anchor Card) )                           |
|     |                                                                                                                |
|     |  +--------------------------------------+ +--------------------------------------+ +-------------------------+ |
|     |  | ● WF-01 · Qualification & PRD  [v1.0]| | ● WF-03 · CRL Archi Study      [v1.2]| | ● WF-06 · US Breakdown  | |
|     |  | Attachment : VSM Steps 01 & 02       | | Attachment : VSM Step 03             | | Attachment : VSM Step 06| |
|     |  | Mode : [🤖 Native ORCIA + MCP Jira]  | | Mode : [🤖 Native ORCIA / 🔌 IDE Gate]| | Mode : [🤖 Native ORCIA]| |
|     |  |--------------------------------------| |--------------------------------------| |-------------------------| |
|     |  | 3 DBOS sub-steps · 2 Milestones ◆    | | 4 DBOS sub-steps · 3 Milestones ◆    | | 5 sub-steps · 4 Milest. | |
|     |  | Gates : 1 Determ. · 1 AI Challenger  | | Gates : 1 Determ. · 2 AI Hunters     | | Gates : 1 Det. · 1 AI   | |
|     |  |                                      | |                                      | |                         | |
|     |  | [▷ Run]      [✏️ Studio (Fork Draft)]| | [▷ Run]      [✏️ Studio (Fork Draft)]| | [▷ Run]     [✏️ Studio] | |
|     |  +--------------------------------------+ +--------------------------------------+ +-------------------------+ |
+----------------------------------------------------------------------------------------------------------------------+
```

---

## SCREEN 2: Value Stream Mapping View (`/processes/vsm/$vsmId`) — Governance & Comparison

This screen is dedicated to business reading, `Today / With agents / Compare` comparison, and inspecting the 6 tabs (no YAML code or low-level configuration buttons clutter this view).

```text
+----------------------------------------------------------------------------------------------------------------------+
| ← Back Hub | 🗺️ From idea to production | View : (Today) [● With agents] (Compare)                                 |
| Jump to : [01 Emergence] [02 Prioritization] [03 Realization] [04 Delivery] | Zoom: [-] [100%] [+] [Display▾] [?]    |
| * Principle : 6 of 11 steps change producer, none change decision-maker.                               [🎬 Present]  |
+----------------------------------------------------------------------------------------------------------------------+
|                                                                                                                      |
|  === 01 · EMERGENCE & FRAMING (From need to specifications) =======================================================  |
|                                                                                                                      |
|                  +==============================+                       +=================================+          |
|                  | 02               [POC][WF-01]|                       | 03                  [POC][WF-03]|          |
|                  | In review (PRD & Feature)    |    Human Intake       | Architecture framing            |          |
|  (An explored)   |------------------------------|     Committee         |---------------------------------|          |
|  (need       )──►| 🤖 WF-01 · Prod. & PRD       |         ◆             | 🤖 WF-03 · CRL Archi Study      |          |
|  (discovery  )   | Sub-step PRD Drafting then   |────────►/ \──────────►| Architect builds the Study      |──► ...   |
|                  | Feature Creation w/ preview  |         \ /  approved | Dossier w/ agent (opt, 6 blocks)|          |
|                  | [Open Sheet] [✏️ WF Studio]  |          v            | [Open Sheet]   [✏️ WF Studio]   |          |
|                  |------------------------------|          :            |---------------------------------|          |
|                  | 👤 Humans                    |          :            | 👤 Humans                       |          |
|                  | |PO/PM| validates PRD,       |          :            | |Architect| answers, arbitrates,|          |
|                  |         validates Feature    |          :            |             validates each block|          |
|                  |------------------------------|          :            |---------------------------------|          |
|                  | Output                       |          :            | Output                          |          |
|                  | Feature ticket from template |          :            | Study Dossier (DE) from template|          |
|                  |------------------------------|          :            |---------------------------------|          |
|                  | Controls (Gates)             |          :            | Controls (Gates)                |          |
|                  | [☑️ Script: chars/field]     |          :            | [☑️ DE Structure & Mermaid]     |          |
|                  | [✨ PRD Challenger Agent]    |          :            | [✨ Archi Contradictor Agent]   |          |
|                  +==============================+          :            +=================================+          |
|                                 ▲                          :                                                         |
|                                 +==========================+                                                         |
|                            ( ↩ Not approved : remarks sent back to step 02 in corrections mode )                     |
+----------------------------------------------------------------------------------------------------------------------+
```

---

## SCREEN 3: Executable Workflow Design Studio (`/processes/studio/$workflowId`) — 5-Block Control-M Architecture

When a designer (`workflows:write`) clicks `[✏️ WF Studio]` on workflow **WF-01 (Qualification & PRD)** or **WF-06 (US Breakdown)**, they enter the technical Studio adopting the clear **5-block BMC Control-M** layout paired with the **Copilot on the left** and **DBOS Deterministic Sub-Steps** ordering.

```text
+----------------------------------------------------------------------------------------------------------------------+
| ← Hub | WF-01 · Qualification, PRD & Feature Creation · [v1.1.0-draft]   | [● Design Mode] (▷ Test What-If) (YAML)   |
| Global contracts : [✨ System Pre-prompt] [📋 Input/Output Contract]     | [💾 Save Draft]        [🚀 Publish v1.1.0]|
+-----------------------------------+----------------------------------------------------------------------------------+
| 🤖 STUDIO COPILOT                 |                                                                                  |
| --------------------------------- |            +--------------------------------------------------------+            |
| I structured WF-01 into 3         |            | 1. TRIGGERS & INPUT CONTRACT                       [+] |            |
| deterministic DBOS sub-steps.     |            |--------------------------------------------------------|            |
| No transition is left to the      |            | • Manual / API : `discovery_notes` (Text / Document)   |            |
| chance of an LLM prompt.          |            | • Return loop resume : `committee_remarks`             |            |
|                                   |            | • Input mode : `generate` | `corrections`              |            |
| +-------------------------------+ |            +---------------------------o----------------------------+            |
| | 🧰 SUGGESTED TOOLBOXES (MCP)  | |                                        :                                         |
| | [+] SearchTool (Confluence)   | |                                        v                                         |
| | [+] ContentReadTool           | |   +------------------------------------o-------------------------------------+   |
| | [+] IssueSearchTool (JQL)     | |   | 2. DETERMINISTIC DBOS SUB-STEP SEQUENCE (PIPELINE)                   [+] |   |
| | [+] FieldSearchTool (Jira)    | |   | Execution mode : [● 🤖 Native ORCIA] (🔌 External Airlock IDE/Rovo)      |   |
| +-------------------------------+ |   | Model : [Claude 3.5 Sonnet v] · Effort : [Balanced v] · Quota : 16k tk   |   |
| | 🧩 SUGGESTED SKILLS (PACK)    | |   |--------------------------------------------------------------------------|   |
| | [+] WSJF Score Calculator     | |   |  +--------------------------------------------------------------------+  |   |
| | [+] Light PRD Template        | |   |  | [👁️] Sub-step 2.1 : Need Qualification                  [Agent Step]|  |   |
| +-------------------------------+ |   |  |      Defines Who, What, Why, Scope from sources.                   |  |   |
| | 🛡️ SUGGESTED GATES (3.5)      | |   |  +---------------------------------│----------------------------------+  |   |
| | [+] Script: Field lengths     | |   |                                    ▼                                     |   |
| | [+] PRD Challenger (Hunter)   | |   |         ◆ DBOS MILESTONE #1 : Pause `WAITING_HUMAN_CHECKPOINT`           |   |
| +-------------------------------+ |   |           Role : `product_owner` · Qualification Validation              |   |
|                                   |   |                                    │                                     |   |
| [👤 You]                          |   |                                    ▼                                     |   |
| Add the WSJF calculation Skill    |   |  +--------------------------------------------------------------------+  |   |
| to sub-step 2 (PRD Drafting)      |   |  | [👁️] Sub-step 2.2 : Light PRD Drafting                  [Agent Step]|  |   |
| and require a preview before      |   |  |      Drafts KPIs, acceptance criteria, WSJF, and effort.           |  |   |
| creating in Jira.                 |   |  +---------------------------------│----------------------------------+  |   |
|                                   |   |                                    ▼                                     |   |
| [🤖 Copilot]                      |   |         ◆ DBOS MILESTONE #2 : Pause `WAITING_HUMAN_CHECKPOINT`           |   |
| Done :                            |   |           Role : `product_owner` · Light PRD Validation                  |   |
| 1. `wsjf-calculator` Skill linked |   |                                    │                                     |   |
|    to the SKILLS block.           |   |                                    ▼                                     |   |
| 2. `write_preview_required: true` |   |  +--------------------------------------------------------------------+  |   |
|    enabled on sub-step 3.         |   |  | [👁️] Sub-step 2.3 : Duplicate detection & Creation      [Agent+Tool]|  |   |
|                                   |   |  | 🔒 WRITE-PREVIEW GATE : Mandatory preview before API call           |  |   |
| --------------------------------- |   |  +--------------------------------------------------------------------+  |   |
| [Describe a change...           ] |   +------------------------------------o-------------------------------------+   |
|                                   |                                        :                                         |
|                                   |         +------------------------------+------------------------------+          |
|                                   |         :                              :                              :          |
|                                   |         v                              v                              v          |
|                                   |  +------o------------------+  +--------o-----------------+  +---------o--------+ |
|                                   |  | 3. TOOLBOX MCP      [+] |  | 4. SKILLS & BASE     [+] |  | 5. GATES (3.5)[+]| |
|                                   |  |-------------------------|  |--------------------------|  |------------------| |
|                                   |  | • SearchTool     [Read] |  | • Skill: WSJF Calc       |  | 1. [☑️ Determ.]  | |
|                                   |  | • IssueSearchJQL [Read] |  | • Skill: PRD Template    |  |    Field lengths | |
|                                   |  | • CreateWorkItem        |  | • Base: Templates & KPIs |  |    (Auto-Heal 3x)| |
|                                   |  |   [🔒 Write + Preview]  |  | • Storage: Claim-Check   |  | 2. [✨ Probab.]  | |
|                                   |  |                         |  |   SeaweedFS S3 (SHA-256) |  |    PRD Challenger| |
|                                   |  +-------------------------+  +--------------------------+  +------------------+ |
+-----------------------------------+----------------------------------------------------------------------------------+
```

---

## SCREEN 4: "External Airlock (`EXTERNAL_DELEGATED_GATE`)" Mode Configuration (e.g., Step 08 Dev or External Rovo/Copilot)

To address **Trade-off #5**, when a team uses an external agent in their IDE (GitHub Copilot / Claude Code) or in Atlassian Rovo, ORCIA clearly displays its role as **MCP Context Provider + Control Airlock (Gatekeeper)** without pretending to execute the external LLM.

```text
+----------------------------------------------------------------------------------------------------------------------+
| Workflow execution mode : (🤖 Native ORCIA Execution)  [● 🔌 Delegated External Airlock (IDE Copilot / Rovo / Webhook)]|
+----------------------------------------------------------------------------------------------------------------------+
|                                                                                                                      |
|  +-----------------------------------+      +-----------------------------------+      +--------------------------+  |
|  | 1. ORCIA CONTEXT BUNDLE (MCP)     |      | 2. EXTERNAL WORK (OUTSIDE ORCIA)  |      | 3. ORCIA GATES AIRLOCK   |  |
|  | Served by ORCIA to external tool  | ===► | Executed by human and their tool  | ===► | Triggered on Webhook     |  |
|  |-----------------------------------|      |-----------------------------------|      |--------------------------|  |
|  | • DoR/INVEST template US          |      | • Tool : GitHub Copilot / IDE     |      | • Expected event :       |  |
|  | • Archi Study Dossier (`DE.md`)   |      | • Actor : Developer (drives,      |      |   `git:pr_opened` or     |  |
|  | • Team standards & Invariants     |      |   fixes, and owns the code)       |      |   S3/Git artifact drop   |  |
|  | • Exposed via ORCIA MCP server    |      | • Zero ORCIA token consumption    |      | • Runs Determ. Gates     |  |
|  |   (`orcia://context/run/{run_id}`)|      |   during the IDE editing phase    |      |   + Hunters + Dev Review◆|  |
|  +-----------------------------------+      +-----------------------------------+      +--------------------------+  |
+----------------------------------------------------------------------------------------------------------------------+
```
