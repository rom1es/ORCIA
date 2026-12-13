
Here is the consolidated and enriched prompt for the BMAD agent (Principal UX/UI Architect & Enterprise Design Lead profile with an adversarial Anti-Consensus Club stance), integrating all information architecture axes, authorization management, the configuration hub, and durable onboarding journeys:

Markdown
Role: Principal UX/UI Architect & Enterprise Design Lead (Anti-Consensus Club)
Task: Comprehensive UI/UX Redesign, Navigation Architecture & Onboarding Journeys for ORCIA

Context:
ORCIA is an enterprise agentic orchestration platform built around an agnostic Core (DBOS / PostgreSQL durable engine, outbox, federated multi-source catalog, OIDC/RBAC identity broker) and vertical modules (business packs, including the SDLC MVP and future HR/MCO packs)[cite: 1, 2].
The frontend technical foundation is a pure SPA based on Vite 6, TanStack Router, and Tailwind/Radix[cite: 1, 2].
We must redesign the user interface architecture to integrate access governance (strict read-only consultation vs modification mode), the new hybrid authentication screen, the pack context switcher, a complete administration hub (anticipating Epic 8), as well as onboarding wizards tailored to different profiles[cite: 1, 2].

Objective:
Conduct a critical and adversarial review of the current information architecture (`docs/planning-artifacts/ux-designs/`) and produce detailed ergonomic specifications for all user journeys, key screens, and conditional behaviors[cite: 1, 2].

---

Analysis and Design Instructions:

1. Login Screen & Hybrid Authentication (`/login`)
- Design the dual-mode entry journey (Story 1.2): primary OIDC SSO button (Keycloak / Entra ID) and a fallback local authentication accordion/tab for system administration[cite: 1, 2].
- Define loading, OIDC redirect, session expiration, and error handling states (disabled account, mTLS failure, token rejection)[cite: 1, 2].

1. Global Layout & Structural Zones
- **Top Bar (Header / App Bar):**
  * Context / Workspace Switcher dynamically filtering active and authorized packs for the signed-in user (e.g., SDLC Space vs HR Space)[cite: 1, 2].
  * Information bar & system health indicators (PostgreSQL/DBOS connectivity, Outbox table throughput and status, PROD/STAGING environment badge)[cite: 1, 2].
  * User profile with explicit display of active roles and theme toggle.
- **Side Navigation (Sidebar):**
  * Reorganize the tree between operational views of the active pack (Backlog, Ontological Graph, Workflows, Anchor Cards) and cross-cutting platform sections[cite: 1, 2].
  * Dedicated entry for the Configuration Hub (`/settings/*`) with thematic sub-menus (IAM, Connectors, AI Providers, Packs, Workflow Studio, Audit)[cite: 1, 2].
  * Collapsible behavior (*collapsed mode*) with contextual tooltips.

1. Main Panel & Authorization Model (Read vs Write)
- Establish the cross-cutting visual standard to differentiate `read` and `write` rights (RBAC/ABAC):
  * Materialization of a screen in strict read-only consultation (auditor/operator): static labels, badges, disabled inputs with tooltip explaining the missing permission, removal or disabling of submit buttons.
  * Placement and behavior of modification actions (global edit button in header, inline editing, floating action bar with confirm/cancel).
  * Security handling for secrets: systematic masking of tokens/keys (`••••••••`), temporary reveal button gated by an elevated permission, explicit overwrite field, and destructive confirmation dialog.

1. Cross-Cutting Configuration Hub (`/settings/*` - Epic 8 Preview)
- Break down the TanStack Router route tree for the 6 configuration domains:
  1. Security & IAM (`/settings/iam`): Tree of roles, groups, AI Service Principals, and execution scopes[cite: 1, 2].
  2. IS Integrations (`/settings/connectors`): Federated catalog for Git, Jira, Confluence, databases, crawl status, and differential indexing[cite: 1, 2].
  3. AI Policies (`/settings/ai-models`): LLM providers, sovereign gateways, token quotas/budgets, and guardrails[cite: 1, 2].
  4. Pack Registry (`/settings/packs`): Discovery, modular activation, dependencies, and configuration specific to active packs[cite: 1, 2].
  5. Orchestration Studio (`/settings/workflows`): YAML/JSON templates, executor taxonomy, DBOS retry/timeout rules, and ordered chaining of gates (deterministic vs probabilistic)[cite: 1, 2].
  6. Audit & Monitoring (`/settings/audit`): PostgreSQL append-only logging and replay of Outbox table events[cite: 1, 2].

1. Dedicated Onboarding Journeys (*Bootstrapping Wizards & Zero Empty-State*)
- Specify step-by-step guided journeys for 3 target profiles:
  * **Journey "Tech Lead / Software Team" (SDLC Pack):** Git repository + Jira project connection, detection/creation of the `specs/` folder, severity calibration of review agents (*Blind Hunter*, *Edge Case Hunter*), and first ontological validation dry-run[cite: 1, 2].
  * **Journey "Business Lead / Operations" (e.g., HR or Procurement Pack):** Selection of the business process template, connection of application accesses (HRIS/ERP), configuration of What-If impact thresholds, and assignment of arbitrator roles for Anchor Cards[cite: 1, 2].
  * **Journey "Platform Administrator / IS Security" (Cross-Cutting Foundation):** Enterprise OIDC SSO federation, declaration of encryption keys and LLM endpoints, DBOS audit retention policies[cite: 1, 2].
- **Cross-cutting technical requirements for journeys:**
  * *Empty-State Management:* Option to inject a pre-populated "Demo Workspace" (with a sample spec, What-If simulation, and dummy Anchor Card) to avoid any blank screen on first login[cite: 1, 2].
  * *Fail-Fast Validation:* Direct healthcheck button ("Test connection") at each wizard step triggering a deterministic step under DBOS before validation[cite: 1, 2].
  * *Durable Persistence:* Saving wizard progress state in PostgreSQL (DBOS) to allow later resumption without losing input[cite: 1, 2].

---

Expected Output Format:
1. **Information Architecture (Textual / ASCII Wireframe)** of the global shell (Header, Sidebar, Main Canvas), the login screen, and a sample wizard[cite: 1, 2].
2. **Formal TanStack Router Route Tree** with associated permission guards (`beforeLoad`) and pack context management[cite: 1, 2].
3. **Design System & Component Patterns:** Specification of the UI authorization pattern (e.g., `<PermissionGuard mode="read|write">` component), the secret management component, and the arbitration card (*Anchor Card*)[cite: 1, 2].
4. **Documentation Migration Plan:** Inventory of files to create or revise in `docs/planning-artifacts/ux-designs/` before starting Epic 8 development[cite: 1, 2].


screen briefs and a description of an opportunity to improve ORCIA following the sharing of screenshots from an example agentic platform


# Screen Brief 1: EXEMPLE Home & Dashboard

## 1. Screen Summary
* **Primary role:** Personalized landing hub (*Landing Page*) combining a conversational AI entry point and an operational tracking widget for the current iteration[cite: 5].
* **Target user:** Operator or project manager signed into a specific team space (`My Account Team`)[cite: 5].

---

## 2. Interface Breakdown

### Side Navigation (Left Sidebar)
* **Context switcher:** Active team (`My Account Team`) and signed-in user profile[cite: 5].
* **Primary action:** `New conversation` button to reset the prompt thread[cite: 5].
* **Navigation menu:**
  * **General space:** `Home`, `Conversations`[cite: 5].
  * **Administration:** Dedicated section `ADMINISTRATION` > `Administration`[cite: 5].
  * **Operational space (`MY SPACE`):** `My notes`, `Documents`, `Workflows`, `Products`, `Incidents`, `Help`[cite: 5].

### Main Zone (Main Canvas)
* **Conversational Prompt Bar (*Prompt Box*):**
  * Contextual greeting (*"Good afternoon, Romain — What are you working on?"*)[cite: 5].
  * RAG scope selector (*"All sources"*) and attachment trigger (`+`)[cite: 5].
* **Operational Widget (*Current Sprint*):**
  * SAFe / Agile iteration indicator (`IRCO - PI12_IT2 - 1 day remaining`)[cite: 5].
  * Tracking metrics: overall progress (circular gauge at 0%), ticket volume (`0/1 completed`, `1 remaining`), and velocity[cite: 5].
  * Proactive AI call to action: `Analyze this sprint with EXEMPLE ↗` button[cite: 5].
* **Quick Access (*Your Spaces*):**
  * Direct redirect cards to `Documents` (indexed document base) and `Workflows` (automations)[cite: 5].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Contextual Sprint Anchoring from the Header
* **Observation:** The assistant is immediately coupled to the team's active Jira/Agile sprint[cite: 5].
* **ORCIA Opportunity:** Within the federated catalog (Epic 1 / 1.3), automatically link the *Workspace Switcher* to the active initiative, PI, or sprint in order to directly feed the ontological graph without manual configuration per prompt[cite: 1, 5].

### B. 1-Click Contextual Analysis Button
* **Observation:** Presence of a dedicated CTA inviting the agent to audit the sprint[cite: 5].
* **ORCIA Opportunity:** Add a quick trigger to launch adversarial review agents (*Blind Hunter*, *Edge Case Hunter*) or a What-If simulation (Story 3.5) on the sprint or release scope (e.g., *"Audit batch risks"*)[cite: 1, 2, 5].

### C. Explicit Scoping of Sources & Permissions
* **Observation:** Dropdown selector embedded in the prompt to restrict the queried corpus[cite: 5].
* **ORCIA Opportunity:** Enable dynamic filtering of sources of truth (Spec-Kit Markdown, Jira tickets, Git tree, business documents) while enforcing strict access controls from the *Permission Broker*[cite: 1, 5].

### D. Hybrid Anti-"Blank Screen" Dashboard
* **Observation:** The home screen directs the user toward concrete actions and metrics even without a prompt[cite: 5].
* **ORCIA Opportunity:** Upon initialization, display below the prompt box the durable workflows running under DBOS, connector status, and any arbitration cards awaiting human action (*Anchor Cards*, Story 3.4)[cite: 2, 5].
same request in markdown format with the following image

Markdown
# Screen Brief 2: EXEMPLE Collapsed Sidebar & Compact Mode

## 1. Screen Summary
* **Primary role:** Interface variant in retracted mode (*Collapsed Sidebar / Focus Mode*) aimed at maximizing the usable area of the main panel while maintaining access to key features via iconographic landmarks[cite: 6].
* **Highlighted component:** Tooltip and side expansion control (*"Expand"*) on hover over the collapsed navigation bar[cite: 6].

---

## 2. Interface Breakdown

### Collapsed Sidebar (Left Icon Rail)
* **Logo / Identity:** Compact EXEMPLE brand icon in the header[cite: 6].
* **Expansion control:** Interactive chevron button with explicit `Expand` tooltip allowing restoration of the full sidebar[cite: 6].
* **Avatar & Account:** Compact badge of the active team (`MC`)[cite: 6].
* **Icon-based actions and sections:**
  * `New conversation` icon (pencil/notepad)[cite: 6].
  * `Home` icon highlighted with an active yellow border (selected state)[cite: 6].
  * Module icons: `Conversations` (speech bubble), `Administration` (shield/security), `Notes`, `Documents`, `Workflows` (branch/flow), `Products` (package/pack), `Incidents` (alert), `Help` (question mark)[cite: 6].

### Main Zone (Main Canvas)
* Preserves the home view (prompt box, source selector, sprint progress widget) while gaining significant horizontal space for data readability[cite: 6].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Implementing a "Rail Mode" in TanStack Router & Tailwind
* **Observation:** The sidebar gracefully tucks away to give priority to the working content without losing global orientation[cite: 6].
* **ORCIA Opportunity:** Natively integrate a persistent `isCollapsed` state (stored in `localStorage` or user session state) in the global SPA layout[cite: 1, 2]. For ORCIA, this mode is essential when manipulating the tripartite ontological graph (Epic 2) or the complex workflow editor to avoid visual clutter[cite: 1, 2].

### B. Contextual Display of Roles and Pack Badges
* **Observation:** The `MC` badge minimally indicates the current team[cite: 6].
* **ORCIA Opportunity:** In ORCIA's compact rail, display the icon of the **active Pack** (e.g., *SDLC*, *HR*, *MCO* badge logo) with a tooltip (Radix Tooltip) showing the current pack, the user's effective permissions (`read` or `write`), and a quick workspace switch shortcut[cite: 1, 2].

### C. Visual Indicators for Pending Events (*Anchor Cards*)
* **Observation:** Icons remain static aside from the active tab indicator[cite: 6].
* **ORCIA Opportunity:** Leverage the collapsed sidebar to display **dynamic notification badges (Alert Badges)**:
  * A badge on the Workflows/Arbitration icon signaling the number of *Anchor Cards* awaiting human decision (Story 3.4)[cite: 2].
  * A status dot on the system icon reflecting the health of the Outbox table and DBOS persistence[cite: 1, 2].
next image

Markdown
# Screen Brief 3: Document Management & Personal Data Processing (PDF Page 4)

## 1. Screen Summary
* **Primary role:** Upload and governance space for shared team documents (`My Account Documents`), integrating a methodological assistant in a side panel (*"Upload a document, decide on its personal data, and verify that it answers"*)[cite: 7].
* **Highlighted key feature:** GDPR/confidentiality compliance processing at ingestion (C0-C2 vs C3 classification, automatic personal data detection, and pseudonymization choice prior to indexing)[cite: 7].

---

## 2. Interface Breakdown

### Side Navigation (Left Sidebar)
* Remains expanded with the `Documents` item active under the `MY SPACE` section[cite: 7].

### Main Zone (Document Management)
* **Contextual header:** Title `My Account Documents` with explicit subtitle (*"Everything that powers EXEMPLE's answers for this team"*)[cite: 7].
* **Dropzone:** Button/area to upload various formats (PDF, Word, PowerPoint, Excel, text, image, max 50 MB)[cite: 7].
* **Status counters:**
  * `INDEXED FILES: 0`[cite: 7]
  * `IN PROGRESS: 0`[cite: 7]
* **Explanatory empty state:** Reassuring message (*"No files yet — neither uploaded by you nor shared with you..."*)[cite: 7].

### Right Side Assistance Panel (5-Step Methodological Guide)
* Estimated reading/task time (*"About 8 min"*)[cite: 7, 8].
* **Step 1 — Upload by choosing classification and scope:** Enforced security levels (C0 to C2 accepted, C3 rejected), private scope (*My files*) vs shared (*Team*)[cite: 7].
* **Step 2 — Decide on detected personal data:** Automatic PII detection pipeline (names, emails, phone numbers, social security numbers, secrets)[cite: 7]. Explicit arbitration options: *Pseudonymize* (token replacement), *Index as is*, or *Cancel*[cite: 7].
* **Step 3 — Track status until "Indexed"**[cite: 7].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Native Integration of a Privacy / GDPR Gate (Story 3.5 & Core)
* **Observation:** EXEMPLE pauses ingestion pending a human decision if sensitive data or secrets are detected[cite: 7].
* **ORCIA Opportunity:** Make this mechanism completely agnostic within ORCIA Core via the **deterministic Gates** pipeline (Story 3.5)[cite: 2]. When ingesting a source (Confluence, documents, or spec artifacts), a PII/Secrets compliance rule suspends indexing and generates an arbitration **Anchor Card** (Story 3.4) to validate pseudonymization or rejection prior to persistence in PostgreSQL/DBOS[cite: 1, 2, 7].

### B. Governance by Scope and Classification Level (C0 to C3)
* **Observation:** C3+ files are rejected and scope strictly distinguishes private from team[cite: 7].
* **ORCIA Opportunity:** Align the **Permission Broker** (Story 1.4) and multi-source catalog (Story 1.3) to associate formal classification labels with ontology nodes (Epic 2)[cite: 1, 2]. A probabilistic agent executed by a Service Principal must only be able to query entities whose classification level matches its explicit scope[cite: 1, 2].

### C. Embedded Didactic Help Panels (*Drawer / Sheet*)
* **Observation:** The presence of a side panel detailing the step-by-step method demystifies security constraints for the user[cite: 7].
* **ORCIA Opportunity:** Integrate into the SPA's Radix/Tailwind components a contextual side panel component (`<GuidanceDrawer />`)[cite: 1, 2] to guide users when configuring What-If rules, authoring Spec-Kit templates, or connecting new third-party connectors[cite: 1, 2].
next image

Markdown
# Screen Brief 4: Help Panel Continuation & Proof-Based Verification (PDF Page 5)

## 1. Screen Summary
* **Primary role:** Continuation of the methodological assistance panel for document management, focused on functional validation of an upload (*"Verify that it answers"*), complemented by a concrete case study (*"A real example"*) and a warning on common pitfalls (*"What often gets stuck"*)[cite: 8].
* **Highlighted key principle:** Acceptance of a document is not declared based on a mere technical status: it is proven by a control question in the chat (mandatory explicit source citation)[cite: 8].

---

## 2. Interface Breakdown

### Side Panel (Focus on Practical Help)
* **Step 5 — Verify that it answers:**
  * Methodological instruction: ask a question in the chat whose answer can only come from the uploaded document[cite: 8].
  * Success criterion: the document must be formally cited in the AI's response to consider ingestion operational[cite: 8].
  * Multimodal extension: mention of describing and indexing Confluence page screenshots when the team's budget permits[cite: 8].
* **"A real example" Box (*The missing scoping note*):**
  * Concrete case: upload of `cadrage-adresse-v3.2.pdf` (C2 classification, Team scope)[cite: 8].
  * Personal data detection: detection of two email addresses, choice of the `Pseudonymize` action[cite: 8].
  * Usage validation: question asked in the chat two minutes later, confirmed answer with source citation[cite: 8].
* **"What often gets stuck" Section:**
  * Pragmatic warning on scanned PDFs lacking a text layer (recurring RAG / OCR ingestion issue)[cite: 8].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Integrating the Reciprocity Test into Onboarding Journeys (Story 1.5)
* **Observation:** The interface encourages the user to immediately verify that the source is usable via a targeted question[cite: 8].
* **ORCIA Opportunity:** Within the onboarding assistants (*bootstrapping wizards*), integrate an **automatic dry-run step (*RAG Healthcheck*)**[cite: 2]. As soon as a source (Confluence, Spec-Kit Markdown, Jira tickets) is indexed, the engine executes a deterministic validation micro-query under DBOS confirming that the L1-L4 ontological graph returns the expected nodes with their citations[cite: 1, 2].

### B. Strict Traceability & Non-Repudiation of Citations
* **Observation:** An answer is only considered valid if the source is formally referenced[cite: 8].
* **ORCIA Opportunity:** Align this requirement with **Anchor Cards** (Story 3.4) and the append-only audit trail[cite: 1, 2]: when a review agent (*Blind Hunter* or *Edge Case Hunter*) raises a critical alert, it must anchor its justification on a specific spec ID, code line, or Jira ticket, eliminating any speculative comment without a source[cite: 1, 2].

### C. Proactive Management of Ingestion Failures (OCR & Parsing)
* **Observation:** Scanned files without text cause frequent blockages[cite: 8].
* **ORCIA Opportunity:** Integrate an immediate ingestion linter on the backend. If an uploaded artifact contains zero usable metadata or suffers from a corrupted format, the platform surfaces an explicit blocking error (*Fail-Fast*) with a corrective recommendation, without clogging the differential indexing queue[cite: 1, 2].
next image

Markdown
# Screen Brief 5: Workflow Management Hub - Draft State (PDF Page 6)

## 1. Screen Summary
* **Primary role:** Central console for managing, publishing, and monitoring the team's automation chains (`My Account Workflows`)[cite: 9].
* **Context & Displayed state:** Presentation of a catalog containing 1 workflow under design (draft state) with no workflow yet published or executed in production[cite: 9].

---

## 2. Interface Breakdown

### Section Header & Metric Counters
* **Title & Role:** `My Account Workflows` — *"Manage, publish, and track the team's workflows"*[cite: 9].
* **Global header actions:** `Executions` button (run history) and primary `+ New workflow` button[cite: 9].
* **Volume indicator badges:**
  * `WORKFLOWS: 1` (total registered)[cite: 9].
  * `PUBLISHED: 0`[cite: 9].
  * `DRAFTS: 1`[cite: 9].
  * `ACTIVE EXECUTIONS: 0` (live runs)[cite: 9].

### Tab Filters & Search Engine
* **Status segmentation:** Tabs `Published (0)`, `Drafts (1)` (selected by default), `Trash (0)`[cite: 9].
* **Text filter field:** Quick search bar *"Search for a workflow..."*[cite: 9].

### Main Zone (Content & Didactic Message)
* **Empty-state didactic banner (*Guidance Banner*):**
  * Explanation of the business rule: *"No published workflow. A workflow chains what you repeat every week; it stays in draft until published, and publishing is what makes it invocable from chat."*[cite: 9]
* **Top OCR alert banner (carryover from previous page):**
  * Validation reminder: rejection of blank pages or images without text (`0 characters extracted`)[cite: 9].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Formal Lifecycle of Workflows-as-Code (Story 3.1 & Core)
* **Observation:** EXEMPLE formalizes a clear boundary between design (editable draft) and availability (published / invocable)[cite: 9].
* **ORCIA Opportunity:** In ORCIA's workflow registry, materialize this lifecycle with immutable semantic versioning (`Draft` $\rightarrow$ `Validated (What-If)` $\rightarrow$ `Published vX.Y.Z`)[cite: 1, 2]. A workflow becomes executable by the DBOS engine in a nominal environment only if it has successfully passed full syntactic and ontological validation (Story 3.5)[cite: 1, 2].

### B. Operational Metrics & Live DBOS Monitoring
* **Observation:** The counters immediately highlight active executions (`0`)[cite: 9].
* **ORCIA Opportunity:** Transpose these indicators to the DBOS durable engine:
  * `Registered workflows` (active YAML definitions)[cite: 1, 2].
  * `Running workflows` (unfinished DBOS instances)[cite: 1, 2].
  * `Suspended workflows awaiting arbitration` (active *Anchor Cards*, Story 3.4)[cite: 2].
  * This human-suspension counter provides direct access to bottlenecks for managers and tech leads[cite: 1, 2].

### C. Contextual Guidance on Publication Rules
* **Observation:** The text under the tabs clarifies the concrete consequence of publishing (making the workflow invocable in chat)[cite: 9].
* **ORCIA Opportunity:** Insert similar educational banners in the TanStack Router SPA to explain how workflows are exposed: either via interactive triggering (via the prompt command or command palette), via webhooks/Service Principals (Story 1.4), or via Outbox events (Story 3.2c)[cite: 1, 2].
next image

Markdown
# Screen Brief 6: Card View of a Draft Workflow (PDF Page 7)

## 1. Screen Summary
* **Primary role:** Card-based presentation (*Workflow Card*) of a workflow currently under development within the `Drafts (1)` tab[cite: 10].
* **Highlighted component:** Compact visual summary of the processing chain (date, version, step composition, mini-graph) and direct lifecycle actions (`Publish`, `Edit`)[cite: 10].

---

## 2. Interface Breakdown

### Draft Workflow Card
* **Identity & Versioning:**
  * Visual status indicator: green dot followed by the label `Draft of 15/10/2026 12:19` and version tag `v1`[cite: 10].
  * Status badge on the right: `Draft`[cite: 10].
* **Visual Graph Preview (*Mini-Map / Graph Preview*):**
  * Stylized central thumbnail depicting the workflow's nodes and connections (icons of the different interconnected step types)[cite: 10].
* **Execution Metadata:**
  * Step counter: `7 steps` with branch/flow icon[cite: 10].
  * Usage history: explicit label `Never executed`[cite: 10].
* **Operational Actions:**
  * Primary action button: `Publish` (to promote the draft into an invocable production workflow)[cite: 10].
  * Edit button: `Edit` (direct access to the graph editing canvas)[cite: 10].
  * Context menu: secondary options button `...` (duplicate, export, move to trash)[cite: 10].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Visual Rendering of Pipeline Gates on the Workflow Card
* **Observation:** EXEMPLE displays the step count (`7 steps`) and a graph thumbnail[cite: 10].
* **ORCIA Opportunity:** Enrich this card with the breakdown of step types specific to ORCIA (Story 3.2f):
  * Explicit count: *X deterministic steps*, *Y LLM agent steps*, *Z validation gates* (Story 3.5)[cite: 2].
  * Display of a badge indicating the control posture: for example `Gates: Strict Mode (Blind Hunter active)` or `Permissive Mode`[cite: 1, 2].

### B. "Dry-Run What-If Simulation" Action Prior to Publication
* **Observation:** The interface directly offers `Publish` without a formal prior validation step[cite: 10].
* **ORCIA Opportunity:** Introduce an intermediate **"Test Impact (What-If)"** button (Story 3.5)[cite: 2]. Before allowing a workflow to be published under DBOS, the user can trigger a simulation in the ephemeral sandbox to verify that no API dependencies are broken, I/O schemas are valid, and no token quota overrun is foreseeable[cite: 1, 2].

### C. Rights Separation on the Card (Read vs Write)
* **Observation:** The `Publish` and `Edit` buttons are visible by default[cite: 10].
* **ORCIA Opportunity:** Condition display via the Epic 8 security pattern:
  * A user with the `workflows:read` role (auditor/observer) views the card, mini-graph, and metadata, but the `Publish` and `Edit` buttons are hidden or replaced by a `View graph (Read-only)` button[cite: 1, 2].
  * Only the `workflows:write` or `workflows:admin` role accesses editing and publishing actions[cite: 1, 2].
next image

Markdown
# Screen Brief 7: Visual Workflow Editor Studio (PDF Page 8)

## 1. Screen Summary
* **Primary role:** Graphical workflow graph editor (*Workflow Canvas / Studio*), allowing visual composition of a sequence of software engineering and governance steps[cite: 11].
* **Key components:** Tool and step library panel on the left, central modeling area with configurable nodes, and top governance action bar (`Library`, `Pre-prompt`, `Contract`, `Triggers`, `Test`, `Publish`)[cite: 11].

---

## 2. Interface Breakdown

### Top Editing & Governance Bar
* **Breadcrumb & Title:** Back to `← Workflows` with editable draft label (`Draft of 15/10/2026 12:19`)[cite: 11].
* **Cross-cutting workflow tools:**
  * `Library (1)`: access to reusable templates and sub-graphs[cite: 11].
  * `Pre-prompt`: injection of a global system prompt applied to all AI steps in the workflow[cite: 11, 18].
  * `Contract`: formal definition of input/output schemas and expected deliverable[cite: 11, 19].
  * `Triggers`: configuration of schedules and startup webhooks[cite: 11, 21].
  * Execution actions: secondary `▷ Test` button and primary `Publish` button[cite: 11].

### Left Side Palette (Tools & Building Blocks)
* **Search bar:** `Search for a tool...`[cite: 11].
* **"STEPS" Category (Business Objects / SDLC Artifacts):**
  * Draggable artifact badges: `EPIC`, `Feature`, `User story`, `Tech story`, `Analysis`, `Summary`, `Decision`[cite: 11].
* **"OPERATIONS" Category (Connectors & Deterministic Actions):**
  * Jira actions: `Jira - search`, `Jira - hierarchy`[cite: 11].
  * Confluence actions: `Confluence - read a page`[cite: 11].
  * GitLab actions: `GitLab - tree`, `GitLab - read a file`[cite: 11].
  * Data utilities: `Filter`, `Sort`[cite: 11].

### Central Canvas (Graph Nodes)
* **"FEATURE / Feature" Node:**
  * Header: `FEATURE` type badge, `Feature` title field, trash icon (delete)[cite: 11].
  * LLM model selector: `Default (team)`[cite: 11].
  * Cognitive effort selector: `Default effort`[cite: 11, 13].
  * Advanced settings button: `Settings`[cite: 11].
* **"EPIC / EPIC" Node:**
  * Identical structure with dedicated configuration for generating or analyzing an Epic[cite: 11].
* **Canvas Controls (bottom right):** Zoom (`100%`), `+ / -` buttons, center view, and fullscreen display[cite: 11].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Bimodal Graphical Representation: Deterministic vs Probabilistic (Story 3.2f)
* **Observation:** EXEMPLE visually mixes conceptual artifacts (`EPIC`, `User story`) and concrete connector operations (`GitLab`, `Jira`) in very similar node styles[cite: 11].
* **ORCIA Opportunity:** In ORCIA's TanStack Router / React Flow canvas, formalize a strict visual distinction between:
  * **Deterministic Steps** (`Program Executor`: tool icon, solid color, zero token cost)[cite: 2].
  * **Probabilistic Steps** (`Agent Executor`: LLM model badge, effort/token budget gauge)[cite: 2].
  * This separation immediately clarifies the cost and determinism of the execution chain[cite: 2].

### B. Visual Integration of Inter-Step Gates (Story 3.5)
* **Observation:** Links between nodes are simple sequential flows without a visible explicit checkpoint[cite: 11].
* **ORCIA Opportunity:** Insert on every connector between two nodes a clickable **Gate icon (checkpoint gate)**[cite: 2]:
  * Allows adding one or more impact evaluation rules (OpenAPI schema validation, ontological invariants, or adversarial agent such as *Blind Hunter*)[cite: 1, 2].
  * Materializes conditional branching to the human **Anchor Card** (Story 3.4) directly on the canvas if risk exceeds the defined threshold[cite: 2].

### C. Bidirectional Synchronization "Canvas Graph ↔ YAML Spec-Kit" (Story 3.1)
* **Observation:** The editor operates solely in visual black-box mode[cite: 11].
* **ORCIA Opportunity:** Implement a bidirectional *"Split View (Graph / YAML Code)"* mode faithful to the *Documentation as Code* philosophy:
  * Every manipulation on the canvas updates the `Workflow-as-Code` YAML file compliant with ORCIA's Pydantic schema[cite: 1, 2].
  * Conversely, any YAML edit in the text editor dynamically reloads the visual graph[cite: 2].

### D. Editing Access Control on the Studio (Epic 8)
* **Observation:** The screen defaults to write/edit mode[cite: 11].
* **ORCIA Opportunity:** For an auditor or observer profile (`workflows:read`), lock the canvas in navigation/inspection mode (non-movable nodes, disabled fields, `Settings` buttons opening read-only info sheets, hiding `Publish` and `Test`)[cite: 1, 2].
next image

Markdown
# Screen Brief 8: LLM Model Selection for a Step (PDF Page 9)

## 1. Screen Summary
* **Primary role:** Fine-grained configuration of the inference engine (LLM) assigned to a specific workflow node (`FEATURE Feature`)[cite: 10].
* **Highlighted component:** Contextual dropdown menu offering a selection of foundation models calibrated to the expected usage (speed vs analysis depth vs business specialization)[cite: 10].

---

## 2. Interface Breakdown

### Step Node ("FEATURE Feature")
* **Top contextual toolbar:** View toggle icons (form view vs layers view)[cite: 10].
* **Node header:** `FEATURE` artifact type badge, editable `Feature` title field, and trash icon (delete)[cite: 10].
* **Anchor points (Connection ports):** Input connector on the left (gray) and output connector on the right (blue) representing the graph's input/output flows[cite: 10].

### Model Dropdown Selector ("Model")
* **Inheritance option:**
  * `Default (team)`: inherits the model configured at the project or workspace level[cite: 10].
* **Specialized model options with usage qualifiers:**
  * `Claude Haiku 5.5 (fast)`: optimized for simple, fast tasks at low latency/cost[cite: 10].
  * `Claude Opus 5.5 (deep)`: reserved for complex reasoning, architecture analysis, or critical decisions[cite: 10].
  * `GPT 6.1 Sol (discovery, market)`: tagged for exploration, competitive analysis, and product discovery[cite: 10].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Model Qualification by "Intent" and Quota Management (Story 3.2f & Epic 8)
* **Observation:** Models are qualified by explicit, pragmatic labels (`fast`, `deep`, `discovery, market`) rather than raw version names[cite: 10].
* **ORCIA Opportunity:** In the configuration panel for probabilistic steps (`Agent Executor`)[cite: 2], provide a model selection based on **enterprise execution profiles**:
  * Clear profiles: *Economical / Linter* (compact models), *Standard / Authoring* (mid-tier models), *Deep Reasoning / Audit* (advanced models), or *Sovereign On-Premise* (internally hosted models).
  * Dynamically display the **estimated cost in tokens/credits** and the team's remaining quota to foster accountability for the workflow designer[cite: 1].

### B. Model Governance via Authorizations (RBAC / Permission Broker)
* **Observation:** Every model in the dropdown appears freely selectable[cite: 10].
* **ORCIA Opportunity:** Enforce Epic 8 policies (`/settings/ai-models`):
  * If the team or role is not permitted to use very expensive models (e.g., heavy models without an authorized quota), those options appear grayed out with an explanatory tooltip (*"Requires the ai:tier3 role or an unlocked budget"*).
  * In strict read-only consultation mode (`workflows:read`), the selector is a non-editable static badge[cite: 1, 2].

### C. Coupling the Model with Adversarial Gates (Story 3.5)
* **Observation:** Model selection applies only to generating the step's content[cite: 10].
* **ORCIA Opportunity:** Allow decoupling the **generation** model (nominal step) from the **control** model (probabilistic gate / adversarial agent)[cite: 2]:
  * To prevent self-confirmation bias, enforce or recommend that a challenge agent (*Blind Hunter*) runs on a different model family from the one that produced the artifact (e.g., generation with a synthesis model, adversarial audit with a strict reasoning model)[cite: 1, 2].
next image

Markdown
# Screen Brief 9: Cognitive Effort Level Adjustment (PDF Page 10)

## 1. Screen Summary
* **Primary role:** Configuration of computation depth and reasoning budget (*Reasoning / Effort Level*) for the `FEATURE Feature` step node[cite: 11].
* **Highlighted component:** Contextual dropdown menu offering a clear graduation of the analysis intensity assigned to the AI agent[cite: 11].

---

## 2. Interface Breakdown

### Step Node ("FEATURE Feature")
* **Form state:**
  * `Feature` field populated[cite: 11].
  * Model selector set to `Default (team)`[cite: 11].
* **"Effort" Dropdown Selector:**
  * `Default effort`: applies the global policy inherited from the project or workflow[cite: 11].
  * `Fast`: direct low-cost execution, prioritizing responsiveness without extended chains of thought[cite: 11].
  * `Balanced`: standard trade-off between analysis depth and execution time[cite: 11].
  * `Deep`: maximum allocation of reasoning tokens (*CoT / Extended Thinking*) to explore dependencies, constraints, and edge cases[cite: 11].
* **Journey cue:** Bottom text hint *"Click on Settings:"* guiding to the next configuration step[cite: 11].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Formalizing Effort Tiers in the Workflow-as-Code Schema (Story 3.1 & 3.2f)
* **Observation:** EXEMPLE provides an intuitive abstraction (`Fast`, `Balanced`, `Deep`) rather than exposing raw technical parameters (such as `temperature` or `max_thinking_tokens`)[cite: 11].
* **ORCIA Opportunity:** Standardize these levels in a workflow's YAML descriptor (`effort: low | medium | high | reasoning_max`)[cite: 1, 2, 11]. In ORCIA, these profiles automatically translate directives for DBOS and the agent executor (`Agent Executor`):
  * `Fast`: low temperature, no heavy chain of thought, short DBOS timeout[cite: 1, 2, 11].
  * `Deep`: multi-pass reasoning mode enabled, extended execution time with intermediate checkpoints under DBOS[cite: 1, 2, 11].

### B. Correlation with Probabilistic Gates & What-If Simulation (Story 3.5)
* **Observation:** Effort is defined in isolation without linkage to step risks[cite: 11].
* **ORCIA Opportunity:** Dynamically link the recommended effort level to the **Impact Gate** rules[cite: 2]:
  * If a step handles sensitive data or critical L1-L4 architecture changes, the ORCIA UI can enforce or suggest `Deep` mode[cite: 1, 2, 11].
  * Conversely, the *What-If* simulation can alert the user if a critical step is configured in `Fast` mode, flagging an increased risk of hallucination or omission[cite: 2, 11].

### C. Team Budget Management and Authorizations (Epic 8)
* **Observation:** Choosing high effort directly impacts inference latency and costs[cite: 11].
* **ORCIA Opportunity:** In the `/settings/ai-models` module (Epic 8), allow administrators to define effort caps per role (e.g., restricting `Deep` mode to Architect and Tech Lead roles) or block intensive mode when the team's monthly token budget is exceeded[cite: 1, 11].
next image

Markdown
# Screen Brief 10: Step Instructions Configuration Modal (PDF Page 11)

## 1. Screen Summary
* **Primary role:** Fine-grained step settings modal (`FEATURE Feature`), opened after clicking the `Settings` action[cite: 11, 12].
* **Highlighted component:** Modal dialog allowing assignment of a dedicated model and entry of specific text instructions to steer the agent on that particular step[cite: 12].

---

## 2. Interface Breakdown

### "FEATURE Feature" Modal
* **Header:** `FEATURE` type badge, `Feature` step title, and close cross `✕`[cite: 12].
* **Step model:** Dropdown menu displaying `Default (team)`[cite: 12].
* **Secondary / complementary models:** Dropdown menu with placeholder `Choose a model...`[cite: 12].
* **Instructions input area ("Instruction"):**
  * Multiline text box with placeholder `Instruction (optional)...`[cite: 12].
  * Explanatory usage note: *"Added to the step to guide the agent."*[cite: 12]
* **Modal footer:** Primary action button `Save`[cite: 12].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Declarative Instruction Injection in Workflow-as-Code (Story 3.1 & 3.2f)
* **Observation:** EXEMPLE offers a free-text field to record ad-hoc instructions at the node level[cite: 12].
* **ORCIA Opportunity:** In ORCIA, standardize this configuration as declarative directives:
  * Support entering either an inline text prompt or a reference to a versioned Markdown file (e.g., `prompt_ref: "prompts/features/spec_generator.md"`).
  * This approach adheres to the *Documentation-as-Code* principle while keeping the modal accessible for quick edits.

### B. Access Control and Rights-Based Masking (Epic 8)
* **Observation:** The modal opens by default in edit mode with the `Save` button active[cite: 12].
* **ORCIA Opportunity:** Apply the Epic 8 `<PermissionGuard />` pattern:
  * In read mode (`workflows:read`), the instruction area is displayed as a read-only rendered Markdown block, model selectors are disabled, and the `Save` button is hidden.
  * Only a user with the `workflows:write` role can edit the prompt and commit changes.

### C. Syntax Validation and Variable Detection in Instructions
* **Observation:** The field is a plain text area with no input assistance[cite: 12].
* **ORCIA Opportunity:** Integrate an interactive linter with autocomplete for ORCIA contextual variables (e.g., `{feature_id}`, `{actor}`, `{ontology_scope}`) to prevent templating errors prior to durable execution under DBOS.
next image

Markdown
# Screen Brief 11: Step Layers View (PDF Page 12)

## 1. Screen Summary
* **Primary role:** Contextual menu and layers inspector (*Layers Inspector / Layers*), opened from the overlay icon in the toolbar of the `FEATURE Feature` node[cite: 13].
* **Highlighted component:** Compact panel listing the 7 sub-elements, artifacts, or operations making up the internal processing stack of this step[cite: 13].

---

## 2. Interface Breakdown

### Step Node ("FEATURE Feature")
* **Contextual toolbar:** Toggle button to layers view enabled (highlighted black outline)[cite: 13].
* **Background components:** Configuration node with title, dropdown selectors, and blue output connector[cite: 13].

### Floating Menu ("LAYERS · 7")
* **Header:** Label `LAYERS · 7` with close cross `✕`[cite: 13].
* **Ordered vertical stack of layers:**
  1. `EPIC` (purple flag)[cite: 13].
  2. `Jira — search` (operational connector / tool)[cite: 13].
  3. `EPIC` (purple flag)[cite: 13].
  4. `User story` (green target)[cite: 13].
  5. `Analysis` (yellow magnifying glass)[cite: 13].
  6. `Summary` (black text document)[cite: 13].
  7. `Feature` (blue star/badge)[cite: 13].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Representing Hierarchy and Sub-Step Composition (Story 3.2f)
* **Observation:** EXEMPLE allows stacking multiple operations and artifacts inside a single visual container to avoid overloading the main graph[cite: 13].
* **ORCIA Opportunity:** Adopt this concept to model **Macro-Steps (Sub-Workflows)** in the DBOS engine[cite: 1, 2]:
  * A single step container in the visual canvas can encapsulate a full pipeline (e.g., *Jira Retrieval $\rightarrow$ Impact Analysis $\rightarrow$ Markdown Spec Authoring*).
  * The layers inspector lets users view and reorder internal micro-tasks without exploding the parent graph into dozens of complex nodes.

### B. Visual Distinction of Inputs, Tools, and Outputs in the Stack
* **Observation:** The list indiscriminately stacks sources (`EPIC`), deterministic tools (`Jira — search`), and final deliverables (`Summary`, `Feature`) under a uniform format[cite: 13].
* **ORCIA Opportunity:** In ORCIA's inspector, explicitly structure layers into three sections:
  * **Input Context (Ontology / Sources):** Graph objects (e.g., parent Epics, interface contracts).
  * **Execution Tools (Capabilities):** Deterministic connectors (Git CLI, Jira queries, linters).
  * **Produced Artifacts (Deliverables):** Markdown specifications, generated tickets, or evaluation reports.

### C. Status Indicators and Layer-Internal Gates (Story 3.5)
* **Observation:** Layers are static and provide no validation indicator or breakpoint[cite: 13].
* **ORCIA Opportunity:** Allow placing a **control Gate** directly between two layers of the same node:
  * For example, insert an ontological integrity check immediately after the `Jira — search` step before triggering the LLM analysis layer, guaranteeing *Fail-Fast* failure as close as possible to the failing operation[cite: 2].
next image

Markdown
# Screen Brief 12: Hide and Delete Actions on a Layer (PDF Page 13)

## 1. Screen Summary
* **Primary role:** Fine-grained management and contextual manipulation of layers inside the `LAYERS · 7` floating menu of the `FEATURE Feature` node[cite: 14].
* **Highlighted component:** Interactive hover on the `Jira — search` row revealing two per-item control actions: the temporary hide/disable icon (crossed-out eye) and the permanent delete icon (trash)[cite: 14].

---

## 2. Interface Breakdown

### Floating Context Menu ("LAYERS · 7")
* **Selection state:** The second layer (`Jira — search`) is actively hovered and highlighted with a contrasted background[cite: 14].
* **Contextual actions revealed on hover:**
  * **Crossed-out eye icon (*Toggle Visibility / Disable*):** Allows temporarily disabling or hiding this operation from the execution flow without deleting it from the definition[cite: 14].
  * **Trash icon (*Delete*):** Allows permanently removing the layer from the processing stack[cite: 14].
* **Other visible items in the stack:** Remaining layers (`EPIC`, `User story`, `Analysis`, `Summary`, `Feature`) remain queued in the ordered list[cite: 14].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Conditional Disabling and Step "Bypass" in DBOS (Story 3.2f)
* **Observation:** EXEMPLE offers a direct toggle (crossed-out eye) to neutralize an operation without having to destroy and recreate it[cite: 14].
* **ORCIA Opportunity:** Transpose this behavior into declarative workflow modeling (`enabled: false` or `condition: when_needed`):
  * Allows temporarily skipping a deterministic connector (for example a Jira search or external crawl) during prototyping or local testing, avoiding unnecessary network calls.
  * In the DBOS scheduler, the disabled step is logged as `SKIPPED` in execution history while preserving sequence integrity.

### B. Governance and Granular Modification Rights (Epic 8)
* **Observation:** Delete and disable actions are immediately accessible on hover[cite: 14].
* **ORCIA Opportunity:** Apply Epic 8 RBAC/ABAC controls:
  * For a user with read-only authorization (`workflows:read`), the trash and crossed-out eye icons are absent or locked (tooltip: *"workflows:write permission required to modify layer composition"*).
  * In write mode, deleting a step that impacts other dependent nodes must be preceded by a warning or an impact validation from the *What-If* sandbox (Story 3.5).

### C. Interactive Drag-and-Drop Reordering
* **Observation:** The layer stack implies a strict vertical sequential order[cite: 14].
* **ORCIA Opportunity:** Integrate a *drag handle* on each layer in the SPA (TanStack Router + Radix) to visually reorder step priority (for instance running the Jira search before injecting the analysis or vice versa), with immediate update to the underlying YAML schema.
next image

Markdown
# Screen Brief 13: Permissions, Resources, and Actions Side Panel (PDF Page 14)

## 1. Screen Summary
* **Primary role:** Input/output and tool authorization configuration panel attached to the step (`FEATURE Feature`) or the overall workflow[cite: 15].
* **Highlighted components:** Definition of allowed output documents, targeting of internal document resources, and granular assignment of read/write rights on enterprise connectors (Confluence, Jira)[cite: 15].

---

## 2. Interface Breakdown

### Left Settings Side Panel
* **"Output document" Section:**
  * Format/destination selector with `Limit` button[cite: 15].
  * Example options: `Jira — ticket draft`, `Confluence — page draft`[cite: 15].
* **"INTERNAL RESOURCES" Section:**
  * Document context inputs: `Knowledge base`, `Project`[cite: 15].
* **"ACTIONS" Section (Granular connector permissions):**
  * **Confluence:** separate checkboxes for `Read` and `Write`[cite: 15].
  * **Jira:** checkbox for `Read` (and underlying write option)[cite: 15].

### Background (Context Reminder)
* Overlaid presence of the layers menu (`LAYERS · 7`) on the `FEATURE Feature` node within the workflow canvas[cite: 15].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Principle of Least Privilege per Step (Story 1.4 & Permission Broker)
* **Observation:** EXEMPLE provides an explicit separation between read rights (`Read`) and modification rights (`Write`) on each third-party connector to limit the agent's scope of action[cite: 15].
* **ORCIA Opportunity:** Align this configuration with ORCIA's **Permission Broker**[cite: 2]:
  * Define for each `Agent Executor` (probabilistic step) an ephemeral *scoped execution token*[cite: 2].
  * If the step is configured as read-only on Jira/GitLab, any attempt to issue a mutation or destructive API call is intercepted and blocked by the engine before reaching the network[cite: 1, 2].

### B. Declarative Framing of Output Artifacts
* **Observation:** The *Output document* section constrains the final destination to a supervised draft (`Jira — ticket draft`)[cite: 15].
* **ORCIA Opportunity:** Formalize in the `Workflow-as-Code` schema the type of artifact emitted by the step (e.g., *Markdown Spec-Kit L4*, *PR/MR Draft*, *Jira Issue in Draft status*)[cite: 1, 2]. Coupled with the *What-If* sandbox (Story 3.5), this ensures that no deliverable is published directly to production without validation or passing a Gate[cite: 2].

### C. UI Rights Management on the Panel (Epic 8)
* **Observation:** The `Read` / `Write` checkboxes allow expanding agent permissions on the fly[cite: 15].
* **ORCIA Opportunity:** In Epic 8, restrict granting `Write` rights exclusively to users who themselves hold connector administration permission (`connectors:manage`)[cite: 1, 2]. A user with execution-only rights cannot grant a workflow higher privileges than their own authorizations.
next image

Markdown
# Screen Brief 14: AI Pre-prompt Configuration Modal (PDF Page 15)

## 1. Screen Summary
* **Primary role:** Entry modal for the global **AI Pre-prompt** attached to the entire workflow[cite: 18].
* **Highlighted component:** Contextual dialog allowing injection of a prior cross-cutting system instruction, systematically applied before every execution step of the graph[cite: 18].

---

## 2. Interface Breakdown

### "AI Pre-prompt" Modal
* **Header:** Sparkle/AI icon, `AI Pre-prompt` title, and close cross `✕`[cite: 18].
* **Functional description:** Explanatory note *"Context added before each workflow execution."*[cite: 18]
* **Text input area:**
  * Multiline text box with didactic placeholder: *"E.g., Reply in French and cite sources..."*[cite: 18]
  * Resize handle at the bottom right of the text container[cite: 18].
* **Modal footer:** Primary action button `Save`[cite: 18].
* **Background:** Graph node (`EPIC`) and global `Publish` action button grayed out/blurred in the background[cite: 18].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Modularity and "System Prompt as Code" (Story 3.1 & 3.2f)
* **Observation:** EXEMPLE offers global free-text entry inside a simple modal box[cite: 18].
* **ORCIA Opportunity:** In ORCIA, decouple and structure this system injection within the declarative manifest (`Workflow-as-Code`):
  * Allow instruction injection by composition: cross-cutting enterprise directives (e.g., GDPR rules, neutral tone, internal security policy) combined with workflow-specific directives (e.g., technical spec or arbitration template)[cite: 7].
  * Support direct referencing of a versioned Markdown file in the repository (e.g., `system_prompt_ref: "prompts/system/enterprise_guidelines.md"`) to follow the *Documentation as Code* approach.

### B. Prompt Traceability and Auditability in DBOS (Stories 3.2b & 3.2c)
* **Observation:** The global instruction applies without visible versioning or immediate impact trace[cite: 18].
* **ORCIA Opportunity:** Any modification to this pre-prompt must be versioned and recorded in the immutable state checkpoint under PostgreSQL/DBOS:
  * Guarantee strict reproducibility: two executions of the same workflow must retain in history the exact cryptographic fingerprint (SHA-256) of the system pre-prompt used when triggered.
  * In the Epic 8 Outbox and audit trail, log the author's identity for each pre-prompt update.

### C. Authorization Control (RBAC / Permission Broker - Epic 8)
* **Observation:** The field is directly editable by anyone opening the window[cite: 18].
* **ORCIA Opportunity:** Restrict pre-prompt editing via the `<PermissionGuard />` component:
  * For a read-only profile (`workflows:read`), display the instruction as a static read-only Markdown block, with the `Save` button hidden.
  * Modification (`workflows:write`) must be subject to a prior validation Gate (checking for absence of contradictory directives or *prompt injection* security flaws) before final publication.
next image

Markdown
# Screen Brief 15: Workflow Contract Modal - Parameters and Output Template (PDF Page 16)

## 1. Screen Summary
* **Primary role:** Modal for formal definition of the **Workflow Contract**, accessible from the `Contract` action in the studio's top bar[cite: 11, 19].
* **Highlighted key principle:** Strict framing of expected inputs and deliverable structure to guarantee reproducibility and comparability across different executions (*"What makes two executions comparable"*)[cite: 19].

---

## 2. Interface Breakdown

### "Workflow contract" Modal
* **Header & Description:**
  * Connectors / sliders icon, `Workflow contract` title, and close cross `✕`[cite: 19].
  * Explanatory definition: *"What it expects as input, and the enforced shape of its deliverable. This is what makes two executions comparable."*[cite: 19]

### "Parameters" Section (Input Variables)
* **Action button:** `+ Add` to declare a new variable[cite: 19].
* **Templating instruction:** *"Write {name} in an instruction or node configuration: the value will be substituted at launch. Without a default value, the parameter is required and the workflow refuses to start without it."*[cite: 19]
* **Displayed empty state:** Explicit message *"No parameters: the workflow runs as is."*[cite: 19]

### "Output template" Section (Deliverable Structure)
* **Rendering rule:** *"The sections enforced on the deliverable. The final summary reproduces them as is; a section without substance is flagged, never deleted."*[cite: 19]
* **Markdown sections enforced on the deliverable:**
  * `## Summary`[cite: 19]
  * `## Progress by EPIC`[cite: 19]
  * `## Risks`[cite: 19]
  * `## Expected decisions`[cite: 19]

### Modal Footer
* Primary action button `Save`[cite: 19].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Formalizing Strict I/O Schemas (Pydantic / JSON Schema) (Story 3.1)
* **Observation:** EXEMPLE structures input parameters and enforces output deliverable sections as Markdown headings[cite: 19].
* **ORCIA Opportunity:** In ORCIA, back this contract with strict Pydantic / JSON Schema definitions in `Workflow-as-Code`[cite: 1, 2]:
  * Declare inputs with types, validation constraints, and descriptions (e.g., `feature_id: str`, `target_version: SemVer`).
  * Define the output template as an ontological artifact or a versioned Spec-Kit (OpenSpec) template in the repository, ensuring data integrity prior to injection into PostgreSQL[cite: 1, 2].

### B. Integrity Check via Deterministic Gate at Runtime (Story 3.5)
* **Observation:** EXEMPLE flags if a mandatory section lacks substance without deleting it[cite: 19].
* **ORCIA Opportunity:** Turn this check into a **Deterministic Template Compliance Gate**[cite: 2]:
  * If the LLM agent omits a mandatory section (e.g., `## Risks` or `## Expected decisions`)[cite: 19], the Gate intercepts it immediately.
  * Depending on configured severity, the engine triggers either an automatic retry with a correction prompt, or a suspension in DBOS via an **Anchor Card** for human arbitration (Story 3.4)[cite: 1, 2].

### C. Rights Management on the Contract (Epic 8)
* **Observation:** The modal allows redefining the workflow's parameters and output template[cite: 19].
* **ORCIA Opportunity:** Enforce RBAC access control:
  * For a read-only profile (`workflows:read`), display parameters and template in read-only mode without the `+ Add` button or the `Save` button[cite: 1, 2, 19].
  * Because modifying the contract alters the workflow's public signature, require the `workflows:write` or `workflows:admin` role and log the operation in the Outbox table to notify external consumers[cite: 1, 2].
next image

Markdown
# Screen Brief 16: Adding and Typing a Contract Parameter (PDF Page 17)

## 1. Screen Summary
* **Primary role:** Declaration and unit configuration of an input parameter inside the `Workflow contract` modal after clicking the `+ Add` action[cite: 20].
* **Highlighted component:** Compact form row allowing definition of the variable's technical name, description/placeholder, optional default value, data type, as well as a direct delete action[cite: 20].

---

## 2. Interface Breakdown

### "Workflow contract" Modal
* **Header & Description:**
  * Reminder of the standardization role: *"What it expects as input, and the enforced shape of its deliverable. This is what makes two executions comparable."*[cite: 20]
* **"Parameters" Section (Created attribute row):**
  * Contextual substitution instruction: *"Write {name} in an instruction or node configuration: the value will be substituted at launch. Without a default value, the parameter is required and the workflow refuses to start without it."*[cite: 20]
  * **Technical Name field:** `pi` (variable identifier injected inside curly braces)[cite: 20].
  * **Label / Description field:** `Targeted Program Increment` (input aid for the operator)[cite: 20].
  * **Default Value field:** `default (optional)` (placeholder)[cite: 20].
  * **Type selector:** Dropdown menu set to `Text`[cite: 20].
  * **Remove action:** Trash icon to delete the declared variable[cite: 20].
* **Add button:** Active `+ Add` button to insert additional parameters[cite: 20].
* **Lower section:** Reminder of the `Output template` area[cite: 20].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Enriched Typing & Strict Ontology Validation (Story 3.1 & Core)
* **Observation:** EXEMPLE offers generic text typing (`Text`)[cite: 20].
* **ORCIA Opportunity:** In ORCIA, expand the type selector to Core and Enterprise IS Ontology primitives[cite: 1, 2]:
  * Standard scalar types: `String`, `Integer`, `Boolean`, `Enum`[cite: 20].
  * **Native ontological types:** `FeatureId`, `EpicKey`, `GitBranch`, `RepoRef`, `ServicePrincipal`[cite: 1, 2].
  * Associating an ontological type enables the Pydantic parser to instantly verify in PostgreSQL whether the referenced entity actually exists before committing execution engine resources[cite: 1, 2].

### B. Automatic Variable Inference via Static Analysis
* **Observation:** The variable must be added manually after being typed as `{name}` in the nodes[cite: 20].
* **ORCIA Opportunity:** Integrate proactive detection: if the user types `{epic_key}` or `{sprint}` in a step's instructions or prompt[cite: 12, 20], the ORCIA editor automatically offers to add the corresponding variable to the input contract via a non-blocking notification.

### C. RBAC Control on Contract Declaration (Epic 8)
* **Observation:** Input fields and the trash icon are directly editable[cite: 20].
* **ORCIA Opportunity:** Apply the `<PermissionGuard />` component:
  * For the `workflows:read` role, render the row as a static table (`pi` badge, label, type, and default value in plain text with no trash icon or add button)[cite: 1, 2, 20].
  * Reserve editing for holders of `workflows:write`[cite: 1, 2].
next image

Markdown
# Screen Brief 17: Workflow Triggers Configuration (PDF Page 18)

## 1. Screen Summary
* **Primary role:** **Triggers** configuration modal, accessible from the workflow studio's top toolbar[cite: 11, 21].
* **Highlighted key principle:** Definition of autonomous workflow startup conditions[cite: 21]. The modal combines recurring time-based scheduling and reactive event-driven triggers[cite: 21].

---

## 2. Interface Breakdown

### "Triggers" Modal
* **Header & Description:**
  * Lightning icon, `Triggers` title, and close button `✕`[cite: 21].
  * Functional subtitle: *"Choose when this workflow can start automatically."*[cite: 21]

### "Schedule" Section (Time-Based)
* **Periodicity buttons:** `None`, `Once`, `Weekly`, `Interval` (active / selected in dark blue)[cite: 21].
* **Frequency steps (for "Interval"):** `15 min`, `1 h`, `6 h` (selected), `24 h`[cite: 21].
* **Dynamic explanatory text:** *"Every 6 h, counting from the last run."*[cite: 21]
* **Displayed security rule:** *"Only a published workflow starts on its own. An expected PowerPoint must have its reference deck (Contract)."*[cite: 21]

### "Events" Section (Reaction to Changes)
* **Event checkboxes:**
  * ☐ `New document indexed`[cite: 21]
  * ☐ `Source synchronized`[cite: 21]

### Modal Footer
* Primary action button `Save`[cite: 21].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Event-Driven Triggers Driven by the Outbox Table (Story 3.2c)
* **Observation:** EXEMPLE offers two generic triggers tied to the document base (`New document indexed`, `Source synchronized`)[cite: 21].
* **ORCIA Opportunity:** In ORCIA, couple these triggers directly to the **transactional Outbox** and domain events:
  * Triggers tied to the federated catalog: `spec:created`, `spec:updated`, `jira:sprint_started`, `git:pr_opened`[cite: 1, 2].
  * As soon as a business event is committed in PostgreSQL, the DBOS scheduler durably instantiates the associated workflow without requiring resource-consuming recurring polling[cite: 1, 2].

### B. Durable Scheduling Natively Managed by DBOS
* **Observation:** Interval scheduling (`15 min`, `1 h`, `6 h`, `24 h`) runs like a classic cron[cite: 21].
* **ORCIA Opportunity:** Leverage **DBOS** timer and scheduling capabilities:
  * Each scheduled trigger benefits from native fault tolerance: on instance restart or node failover, the timer state is preserved in the database[cite: 1, 2].
  * Integrate a fine-grained alignment mode (e.g., standardized Cron syntax or synchronization with the SAFe / PI iteration calendar) to automatically trigger end-of-sprint audits[cite: 5, 21].

### C. RBAC Control on Automation (Epic 8)
* **Observation:** Enabling automation every 6 hours can generate significant LLM inference costs in production[cite: 21].
* **ORCIA Opportunity:** Restrict activation of automatic triggers via the Epic 8 authorization model:
  * Modifying recurring triggers must require the `workflows:triggers:manage` or `workflows:write` permission[cite: 1, 2].
  * For a read-only profile (`workflows:read`), the modal displays in read-only mode (static indicators without the ability to toggle buttons or check events)[cite: 1, 2, 21].
next image

Markdown
# Screen Brief 18: Workflow Unit Test Modal (PDF Page 19)

## 1. Screen Summary
* **Primary role:** Modal for triggering a direct functional test (*Dry-Run / Test Runner*), opened via the `▷ Test` button in the workflow studio's top toolbar[cite: 11, 22].
* **Highlighted component:** Simplified modal dialog allowing submission of a prompt or test payload to execute the draft workflow without impacting production state[cite: 22].

---

## 2. Interface Breakdown

### "Test the workflow" Modal
* **Header & Save Notification:**
  * Explicit title `Test the workflow` and close button `✕`[cite: 22].
  * Contextual auto-save warning: *"The draft will be saved and then executed with this request."*[cite: 22]
* **Request input field ("Request"):**
  * Multiline text box with active cursor[cite: 22].
  * Prompting placeholder: *"Describe the request to be processed by the workflow..."*[cite: 22]
* **Launch action:**
  * Primary action button at dialog footer: `▷ Run test`[cite: 22].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Ephemeral Execution in the "What-If" Sandbox (Story 3.5 & DBOS)
* **Observation:** EXEMPLE directly saves the current draft and launches a test without making the isolation environment explicit[cite: 22].
* **ORCIA Opportunity:** Couple this test button to ORCIA's **What-If simulation engine**[cite: 2]:
  * Execution runs inside an ephemeral transactional sandbox (*What-If Sandbox*) under DBOS[cite: 2].
  * All calls to third-party connectors (Jira, Git, Confluence) are intercepted or simulated in strict read-only mode[cite: 1, 2, 15].
  * No artifact is persisted to production until the test has been formally validated by the Gates[cite: 2].

### B. Injecting Structured Contract Parameters
* **Observation:** The screen provides a single generic free-text field (*"Request"*), in relative contradiction with the previous contract modal that formalized named variables (e.g., `{pi}`)[cite: 20, 22].
* **ORCIA Opportunity:** Replace or supplement the text field with a **dynamic form generated from the workflow contract** (Story 3.1)[cite: 20]:
  * If the contract requires `feature_id` or `sprint_target`, display dedicated typed inputs with Pydantic schema validation before submission[cite: 1, 2, 20].
  * Provide a test sample selector (*Presets / Fixtures*) sourced from the existing ontology to avoid repetitive manual entry[cite: 1, 2].

### C. Step-by-Step Execution and Gate Visualization
* **Observation:** The dialog focuses solely on launching without showing the expected execution feedback[cite: 22].
* **ORCIA Opportunity:** As soon as `Run test` is clicked, transform the studio canvas or open a side drawer displaying:
  * Step-by-step progress as DBOS telemetry (status of deterministic and probabilistic steps)[cite: 2].
  * Evaluation status of intermediate **Gates** (green / red)[cite: 2].
  * Simulated generation of an **Anchor Card** if a mock human arbitration point is encountered in the test flow[cite: 2].

### D. Test Access Control (Epic 8)
* **Observation:** The test launch button consumes compute resources and inference models[cite: 10, 22].
* **ORCIA Opportunity:** Gate the `Run test` action on the `workflows:test` or `workflows:write` permission[cite: 1, 2]. For a read-only profile (`workflows:read`), the button is disabled with a note indicating remaining quota or required permission[cite: 1, 2].
next image

Markdown
# Screen Brief 19: Published Workflow Card (PDF Page 20)

## 1. Screen Summary
* **Primary role:** Card-based presentation of a workflow that has successfully transitioned to the `Published` state within the team catalog (`My Account Workflows`)[cite: 23].
* **Highlighted component:** Card status transition: counters update to `PUBLISHED: 1`, the workflow is filed under the `Published 1` tab, and the primary action button becomes `▷ Execute` (instead of `Publish`)[cite: 23].

---

## 2. Interface Breakdown

### Header & Volume Indicators
* **Title:** `My Account Workflows` — *"Manage, publish, and track the team's workflows"*[cite: 23].
* **Global counters:**
  * `WORKFLOWS: 1`[cite: 23]
  * `PUBLISHED: 1` (highlighted with confirmation badge)[cite: 23]

### Filter Tabs
* **Active tab:** `Published 1` selected (versus `Drafts 0`, `Trash 0`)[cite: 23].

### Published Workflow Card
* **Identity & Version:**
  * Green status dot with label `Draft of 15/10/2026 12:19` and version `v1`[cite: 23].
  * Green status badge at top right: `Published`[cite: 23].
* **Graph Thumbnail (*Mini-Map Preview*):**
  * Thumbnail rendering showing the 8 interconnected steps with their functional icons[cite: 23].
* **Composition Metadata:**
  * `8 steps` (updated from the 7 steps of the initial draft)[cite: 10, 23].
  * `Never executed`[cite: 23].
* **Operational Actions:**
  * Primary action button: `▷ Execute` (launching the chain in nominal production)[cite: 23].
  * Secondary button: `Edit` (opening the design studio)[cite: 23].
  * Context menu `...` for management actions (duplicate, archive, revoke)[cite: 23].

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Lifecycle and Nominal Triggering under DBOS (Story 3.2b & Core)
* **Observation:** Transitioning to `Published` enables the direct `Execute` action[cite: 23].
* **ORCIA Opportunity:** Bind the `Execute` action to the **DBOS** durable orchestration engine:
  * Clicking instantiates an execution workflow with a unique, persistent `workflow_id` in PostgreSQL.
  * Immediately open a drawer or execution page displaying live telemetry tracking (progress of deterministic steps, LLM calls, and Gate evaluations)[cite: 2].

### B. Version Management and Immutability of Published Workflows (Story 3.1)
* **Observation:** The `Edit` button remains present directly on the published version (`v1`)[cite: 23].
* **ORCIA Opportunity:** Enforce a strict policy of **immutability for production versions**:
  * A published workflow must not be altered in place: clicking `Edit` automatically spawns a new incremental draft (`v1.1.0-draft` or `v2.0.0-draft`), leaving version `v1.0.0` active and available to consumers (API, Chat, Outbox)[cite: 1, 2].
  * This mechanism guarantees that no in-flight execution is corrupted by a hot definition change under DBOS.

### C. Granular Authorizations for Execution vs Modification (Epic 8)
* **Observation:** The `Execute` and `Edit` buttons sit side by side without role distinction[cite: 23].
* **ORCIA Opportunity:** Separate permissions with `<PermissionGuard />`:
  * A user with the `workflows:trigger` role or business operator sees only the `Execute` button.
  * Only a holder of `workflows:write` or `workflows:admin` sees the `Edit` button and the `...` management menu[cite: 1, 2].
  * For an auditor profile (`workflows:read`), the primary button becomes `View run history`.
next image

Markdown
# Screen Brief 20: Team Products Catalog View (PDF Page 21)

## 1. Screen Summary
* **Primary role:** Consultation hub for engineering products and applications under the team's responsibility (`My Account Products`)[cite: 24].
* **Context & Displayed business rule:** Read-only presentation of products, their attached sources, their docking status (technical *onboarding*), their developer kit audit, and migration trajectory tracking[cite: 24].

---

## 2. Interface Breakdown

### Section Header
* **Title & Role:** `My Account Products`[cite: 24].
* **Functional description:** *"The team's products, read-only: their sources, their docking, their kit audit, and, for a migration, its tracking."*[cite: 24]

### Product Sheet / Card ("My account")
* **Identifier & Operating Statuses:**
  * Product name: `My account`[cite: 24].
  * Status badges:
    * `RUN` (light green): product in nominal production operation[cite: 24].
    * `DEFAULT` (gray): primary product assigned to the team's workspace[cite: 24].
* **Functional description:**
  * *"Existing in production: enhancements and fixes."*[cite: 24]

---

## 3. Improvement Opportunities & Transposition for ORCIA

### A. Multi-Pack & Business Space Decoupling (Story 1.3 & Core)
* **Observation:** EXEMPLE associates software "Products" with the team using lifecycle typing (`RUN`, `BUILD`, `MIGRATION`)[cite: 24, 26].
* **ORCIA Opportunity:** In ORCIA, converge this view with the **Pack & Business Context Registry** (Epic 8, `/settings/packs`)[cite: 1, 2]:
  * A product can be attached to the **SDLC Pack** (Git repositories, Jira backlog, Spec-Kit specifications)[cite: 1, 2], while the same catalog must host alternative vertical contexts (e.g., HR Pack initiatives or MCO Pack applications)[cite: 1, 2].
  * The status (`RUN`, `BUILD`, `MIGRATION`)[cite: 24, 26] must dynamically condition the agents enabled in the graph (e.g., refactoring and parity-test agents in *Migration* mode, US review and linting agents in *Run/Build* mode)[cite: 26, 27].

### B. Visual Access Control & Declared Consultation Mode (Epic 8)
* **Observation:** The header explicitly states that the list is presented *"read-only"*[cite: 24].
* **ORCIA Opportunity:** Formalize this governance status via the `<PermissionGuard />` component:
  * Display a subtle authorization badge in the header (`Authorization: Read-only` vs `Product Manager`)[cite: 1, 2].
  * If the user holds the `products:manage` permission, display a primary action button `+ New Product` or `Start a migration` to declare a new asset in the federated catalog (Story 1.3)[cite: 1, 30].

### C. System Health Indicators and Ontological Coupling (Epic 2)
* **Observation:** The current card is very text-heavy and does not yet indicate the volume of connected sources on this top-level view[cite: 24].
* **ORCIA Opportunity:** Enrich ORCIA's overview card with:
  * The number of ontological entities indexed in PostgreSQL (L1 Domains, L2 Features, L3 Scenarios, L4 Specs)[cite: 1, 2].
  * A synchronization health badge (GitLab/Jira connectivity)[cite: 31, 32].
  * A counter of durable DBOS workflows currently attached to this product[cite: 1, 2].
