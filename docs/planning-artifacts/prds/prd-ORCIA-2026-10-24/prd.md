---
title: ORCIA (Orchestration of Processes, Context, and Intelligent Agents)
status: final
created: 2026-10-24
updated: 2026-11-08
version: 2.0
changelog:
  - "2026-11-08 (v2.0): added §4.10 FR-31..FR-36 (Epics 8-12 and out-of-epic work, retroactive regularization) — traceability via docs/product/capabilities.yaml"
---

# PRD: ORCIA (Orchestration of Processes, Context, and Intelligent Agents)

## 0. Document Purpose

This Product Requirements Document (PRD) defines the functional and non-functional requirements of **ORCIA** for its enterprise pilot deployment (using an end-to-end Software Engineering / IT lifecycle as the first validation use case). It is intended for the Product Manager (John), System Architect (Winston), UX Designer (Sally), Dev Engineer (Amelia), and IT and Business governance stakeholders. This PRD builds on the [Product Brief](file:///home/romain/Documents/Projects/ORCIA/docs/planning-artifacts/product-brief.md) and enforces strict terminological discipline: each domain concept is defined once in the **Glossary (§3)** and used without synonyms throughout the document.

---

## 1. Vision

**ORCIA** is an enterprise and personal process execution platform that reconciles the rigor of governed workflow engines with the adaptive intelligence of AI agents, while guaranteeing that **humans retain intellectual mastery, decision accountability, and lasting comprehension of their systems ("Human-Led, Agent-Accelerated — Governed by Human Intent, Executed in Co-Piloting or Autonomy under Contract")**.

Default access to ORCIA happens through a **Chat-First + Canvas** interface animated by an **Assistant Agent** that automatically adapts to its interlocutor's **Human Profile** (Role, Business Unit, Permissions, and vocabulary sourced from the **Ontology**). To avoid the cognitive trap of the "passive reviewer" (anchoring bias), ORCIA enforces **Mandatory Human Anchors** on tactical and strategic choices ahead of AI generation (as well as a prior **Autonomy Contract** for delegated processes), forbids any silent arbitrary choice among equivalent options (**Human Arbitration** or governed ontological tie-breaking), and equips the review of large **Artifacts** with a **Review Briefing** and **Chunked Validation**.

Built for complex organizations, ORCIA federates enterprise resources on the fly (composable **Workflows** with **Sub-Workflows** up to 3 nesting levels deep, **Executor Agents**, **Evaluator Agents**, **Skills**, **Artifact Templates**, **Knowledge Bases**, **Ontologies**, and **Event Triggers**) from the internal database (`db://`), code repositories (`git://`), or artifact registries (`nexus://`) with an immutable local cache guaranteeing **Auditable Provenance**. Chain reliability is ensured by multi-level **Gates** (Deterministic, Cross-Model Agentic, and Human with adaptive policy), **Cross-Step Invariant Checks** against intent drift, **Pattern Drift** detection, closed-loop post-action verification with **Auto-Rollback**, and a **Permission Broker** that proactively guides users in obtaining their access rights.

---

## 2. Target User

### 2.1 Jobs To Be Done (JTBD)

- **Functional (End-to-End Execution & Governance)**: Enable business and IT stakeholders (PMs, Architects, Tech Leads, Developers, Auditors, Managers) to execute collaborative or contract-governed autonomous **Workflows** combining **Executor Agents**, **Sub-Workflows**, **Knowledge Bases**, **Skills**, and human interventions, while guaranteeing compliance with enterprise standards via **Gates** and a shared **Ontology**.
- **Cognitive ("Human-Led, Agent-Accelerated")**: Keep human thinking (*Think*) at the right altitude through **Mandatory Human Anchors**, **Human Arbitration** on equivalent options, **Review Briefings**, and **Chunked Validation**, eliminating anchoring bias and review fatigue.
- **Operational (Multi-Workflows, Event Triggers & Permissions)**: Enable every contributor or team to steer multiple dynamic **Workflow Runs** concurrently (in *Observer*, *Contributor*, or *Autonomous under Contract* mode triggered by Webhook, Log Sink, or Cron) via an intelligent notification center, and immediately resolve any access block through the **Permission Broker**.
- **Strategic & FinOps**: Provide executive leadership with full visibility into budget ROI (Setup Cost + Run Cost vs TTM) and guarantee **Human Reversibility** (absence of **Pattern Drift** and sustained human intellectual mastery of the system).

### 2.2 Non-Users (v1)

- Ultra-low-latency real-time systems (microsecond / high-frequency trading / embedded industrial automation) where an agentic and human loop makes no sense.
- Users looking for a simple ungoverned general-purpose chatbot without processes, **Ontology**, or **Gates**.

### 2.3 Key User Journeys (UJ-1 to UJ-21)

*Complete stories with named protagonists illustrating ORCIA's capabilities. Functional requirements (§4) directly reference these journeys (`Implements UJ-X`).*

#### UJ-1. Helene (Product Manager) analyzes a new product need and co-authors its evolution PRD with her AI Agent
- **Persona + context**: Helene, Product Manager for the *Payment* product, must analyze a business request to add instant multi-currency refunds with a 48h rate-lock guarantee, and write the PRD for this evolution.
- **Entry state**: Signed in to ORCIA's **Chat-First + Canvas** interface; the **Assistant Agent** recognizes her **Human Profile** (`Role: Product Manager`) and adapts its vocabulary (focused on business value, customer journeys, and business rules via the **Ontology**).
- **Path**:
  1. Helene starts a new product-evolution **Workflow Run** and states the initial need in chat.
  2. **Step** 1 loads the `PRD-Evolution` **Artifact Template** and presents Helene in the **Canvas** with **Mandatory Human Anchors** (`human_authored_required: true`): *User problem*, *Expected business value / KPI*, and *Risk of inaction*. Helene writes them herself to establish her vision free of anchoring bias.
  3. The **Executor Agent** (PM Agent) queries the product **Knowledge Base** and **Ontology**, identifies impacted existing business rules, collaborates with Helene to clarify edge cases, and submits a **Human Arbitration** on two equivalent business-rule options.
  4. The `PRD` **Artifact** is generated in the **Blackboard**, validated section-by-section by Helene at the **Step** 1 **Human Gate**, and passed to **Step** 2 (SI Architecture).
- **Climax**: Helene has transformed a raw need into a structured `PRD` compliant with the enterprise **Ontology**, while remaining the author of all strategic decisions.
- **Resolution**: The **Workflow Run** notifies the SI Architect (Antoine) for impact analysis.
- **Edge case**: If Helene tries to skip a **Mandatory Human Anchor**, the agent refuses to write the business justification on her behalf and guides her with Socratic questions.

#### UJ-2. Antoine (SI Architect) performs the SI impact analysis, challenges the PM on complex business rules, and authors the Architecture Document for the Tech Lead
- **Persona + context**: Antoine, SI Architect, enters **Step** 2 of the **Workflow Run** to analyze the impact of Helene's `PRD` on the Information System and produce the Architecture Document (`DAT`) for the Tech Lead.
- **Entry state**: Antoine opens the **Workflow Run** from his notifications; the **Assistant Agent** adapts the presentation to his **Human Profile** (`Role: SI Architect`) and displays the `PRD` **Review Briefing** (*Summary*, *Key elements*, *Decisions made*, *Retained assumptions*).
- **Path**:
  1. Antoine invokes his **Executor Agent** (Architect Agent) connected to the SI mapping **Knowledge Bases** and **Ontology** to evaluate application impacts and dependencies.
  2. The analysis proves that the business rule *"Fixed exchange-rate guarantee for 48h without treasury hedging"* requested in the `PRD` would require heavy modifications across 3 core systems.
  3. Antoine triggers an **Upstream Challenge / Feedback Loop** in ORCIA toward Helene (PM): the agent translates the technical and budget impact into business language via the **Ontology** and proposes a viable alternative to Helene (*Rate guarantee capped at 15 minutes or capped at €500*).
  4. Helene accepts and updates the rule in the `PRD` (`v1.1` in the **Blackboard**). Antoine then fills in his architecture **Mandatory Human Anchors**, co-authors the **Architecture Document** per its **Artifact Template**, clears the **Agentic Gate** (with **Cross-Step Invariant Check** against `PRD v1.1`), and forwards the document to the Tech Lead.
- **Climax**: The Architect successfully challenged the upstream business need with factual SI evidence, avoiding weeks of costly development before writing a realistic **Architecture Document**.
- **Resolution**: `PRD v1.1` and `Architecture Document v1.0` are locked in the **Blackboard** and advance to **Step** 3 (Tech Lead).

#### UJ-3. Yanis (Tech Lead / Senior Dev) detects a partner API incompatibility caused by stale documentation and triggers a requirement revision or partner request
- **Persona + context**: Yanis, Tech Lead / Senior Dev, picks up **Step** 3 to review the `PRD` and Antoine's `Architecture Document` before starting implementation.
- **Entry state**: Yanis opens the **Workflow Run** in **Chat-First + Canvas** with his **Executor Agent** equipped with technical inspection **Skills** (OpenAPI **MCP** / **Sandbox**).
- **Path**:
  1. Comparing the `Architecture Document` and `PRD` against the live OpenAPI contract of the external banking partner, Yanis and his agent discover that a business rule requires a partner API change: the documentation stored in the **Knowledge Base** (used in **Steps** 1 and 2) was outdated or had evolved since (`v3`), making the call incompatible.
  2. The system raises a *Knowledge Staleness Alert* and blocks progression.
  3. From the conversation, Yanis triggers an **Incompatibility Escalation & Rewind** toward Antoine (Architect) and Helene (PM), presenting the **Human Arbitration**:
     - *Option A*: Revise the business requirement in the `PRD` to match the current partner API.
     - *Option B*: Request an API evolution from the external partner (generating the partner specification brief and placing the **Workflow Run** into a versioned pause).
  4. The team arbitrates on Option A for the immediate release (and schedules Option B for the next release). Yanis immediately updates the partner API documentation in the **Knowledge Base** and **Ontology**.
- **Climax**: An external API documentation failure is caught before coding begins, propagates cleanly back up the chain (Tech Lead $\rightarrow$ Architect $\rightarrow$ PM), and updates the **Knowledge Base** so the mistake cannot recur.
- **Resolution**: The **Workflow Run** performs a targeted *Replay* of the `PRD` and `Architecture Document` adjustments, then proceeds to implementation.

#### UJ-4. Nadia (Business Lead & Compliance Champion) handles personal and team notifications, tracks multiple concurrent Workflows (Observer vs Contributor), and unblocks 3 runs
- **Persona + context**: Nadia oversees business compliance across a dozen dynamic **Workflow Runs** executing simultaneously. On some she is a **Read-Only Observer**; on others she or her team is a **Contributor** and must intervene to unblock the flow.
- **Entry state**: Nadia signs in to ORCIA; the **Chat-First + Canvas** interface displays her incoming notifications (personal and addressed to her *Compliance* team).
- **Path**:
  1. The **Assistant Agent** summarizes her priorities and renders the multi-workflow view in the **Canvas**, split between **"Actions Required (Contributor)"** and **"Followed Workflows (Read-Only)"**.
  2. Nadia first checks the real-time progress of 2 **Workflow Runs** in *Read-Only* mode (inspecting **Step** progression and **Review Briefings** without edit rights).
  3. She then switches to the 3 **Workflow Runs** requiring her intervention (by claiming a notification addressed to her team):
     - *Run #1 (AI Agent Question)*: she replies directly in chat to a **Human Arbitration** request from an **Executor Agent** regarding a regulatory threshold.
     - *Run #2 (Human Question)*: she answers a question from Antoine (Architect) and Yanis (Tech Lead) about the T&C impact of a business-rule change.
     - *Run #3 (Artifact to Validate)*: she opens an audit's **Human Gate**, inspects the **Review Briefing**, and validates the **Artifact** via **Chunked Validation** in the **Canvas**.
- **Climax**: In a single fluid session, Nadia monitored her observed processes and unblocked 3 parallel **Workflow Runs** (AI question, human question, **Artifact** validation) for herself and her team.
- **Resolution**: All 3 **Workflow Runs** resume dynamic execution immediately and Nadia's teammates see that the notifications have been handled.
- **Edge case**: If a colleague on her team opens the same team notification simultaneously, a real-time presence lock prevents conflicting double entry.

#### UJ-5. Marc (Tech Lead) launches an engineering Workflow in "Human-Led" posture, resolves an equivalent implementation option, and enriches the Ontology
- **Persona + context**: Marc, Tech Lead of a product team, drives a technical microservice design and implementation **Workflow** while ensuring the team retains mastery of the codebase.
- **Entry state**: Signed in to **Chat-First + Canvas** with the `Tech Lead` **Human Profile**.
- **Path**:
  1. Marc launches the **Workflow** resolved from `git://...` and writes the **Mandatory Human Anchors** of the technical **Artifact Template** (*Decomposition principles* and *Resilience strategy*).
  2. When the **Executor Agent** encounters two equivalent implementations (Redis Lock vs PostgreSQL Advisory Lock), it pauses the **Step** and requests Marc's **Human Arbitration** in chat.
  3. During the conversation, the agent extracts a new business/technical concept, records it in the *Run-level (Level 4)* **Ontology**, and presents Marc with a governed promotion card toward the *Team-level (Level 3)* **Ontology**.
- **Climax**: The technical **Artifact** and code are produced without silent arbitrary AI decisions, and the team's semantic capital (**Ontology**) grows continuously.
- **Resolution**: The **Step** advances to the verification **Gates**.

#### UJ-6. Sophie (SecOps Auditor) performs a chunked review after a Cross-Model Agentic Gate and Deterministic Gate
- **Persona + context**: Sophie, cross-cutting SecOps engineer, intervenes on security **Gates** across multiple projects without being able to manually read every line of every 50-page deliverable.
- **Entry state**: Signed in with the `SecOps` **Human Profile**; her **Human Gates** are configured with an **Adaptive Gate Policy**.
- **Path**:
  1. Upstream, the **Deterministic Gate** executed tests and linters in the **Sandbox**, validated the **Artifact Template**, checked the **Ontology**, and verified zero **Pattern Drift**.
  2. The **Agentic Gate** had the **Artifact** audited by an **Evaluator Agent** using a distinct model from the **Executor Agent** (**Model Orthogonality**), ran the **Cross-Step Invariant Check** against the initial `PRD`, and generated the **Review Briefing**.
  3. Sophie opens the **Human Gate** in the **Canvas**: she inspects the **Review Briefing** (*Summary*, *Key elements*, *Decisions made*, *Retained assumptions*), reviews the **Artifact** via **Chunked Validation**, corrects one assumption via co-editing, and grants approval.
- **Climax**: A high-assurance security review focused on critical decisions and protected against *Rubber-Stamping*.
- **Resolution**: The **Workflow Run** is authorized to proceed to deployment.

#### UJ-7. Lucas (Developer) resolves a permission block via the Permission Broker and replays only the failed step (Replay)
- **Persona + context**: Lucas, backend developer, executes a pre-deployment **Step** invoking a **Skill** in `nexus://` and an infrastructure **MCP** server.
- **Entry state**: The **Workflow Run** executes in *Passthrough* mode with Lucas's permissions.
- **Path**:
  1. The **MCP** call fails because Lucas lacks permission on the target environment.
  2. The **Permission Broker** intercepts the denial, queries the enterprise access-procedure **Knowledge Base**, and tells Lucas in chat exactly which request to submit, in which application, and to which approver.
  3. Once permission is granted, Lucas triggers a **Replay** starting from **Step** 3 only (**Steps** 1 and 2 remain preserved via the **Blackboard** and `SHA-256` *Version Pinning*).
- **Climax**: Zero time wasted figuring out how to request an access right in the organization, and zero FinOps waste thanks to targeted **Replay**.
- **Resolution**: The **Workflow Run** completes with full **Auditable Provenance**.

#### UJ-8. Claire (BU Director) steers budget optimization (FinOps Setup + Run vs TTM) and Human Reversibility
- **Persona + context**: Claire leads a Business Unit and must balance AI automation budgets while ensuring her teams maintain intellectual mastery of their software estate.
- **Entry state**: Signed in to ORCIA; the **Assistant Agent** automatically translates indicators into the executive vocabulary of the *Enterprise/BU* **Ontology**.
- **Path**:
  1. Claire asks the **Assistant Agent** for her BU's monthly report.
  2. The **Canvas** displays the comparison between **Workflow** setup cost, FinOps Run token cost, overall budget savings, TTM gain, and cognitive metrics: *Human-Led Framing vs Review* ratio, *Rubber-Stamping* alerts (human approvals in under 10 seconds), and **Pattern Drift** / **Human Reversibility** index.
- **Climax**: Claire has concrete proof of budget optimization to justify sustaining the initiative while proactively catching any drift toward human disengagement.
- **Resolution**: Claire adjusts FinOps budgets and requests an architecture review on a **Workflow** showing early **Pattern Drift**.

#### UJ-9. Karim (Platform Engineer) publishes and governs Agents, Skills, and Templates in the Federated Catalog (DB / Git / Nexus)
- **Persona + context**: Karim builds shared **Executor Agents**, **Skills**, and **Artifact Templates** for the entire enterprise or specific departments.
- **Entry state**: Karim has published a versioned **Skill** bundle in Nexus (`nexus://...`) and a **Workflow** in Git (`git://...`).
- **Path**:
  1. Karim registers the URIs in ORCIA's **Federated Catalog** without duplicating source files.
  2. He configures granular RBAC/ABAC rights: *Discover & Execute* for the entire enterprise, *Read code/prompt* restricted to `SecOps`, and *Edit* restricted to his team.
  3. He promotes the resource through the governed publication lifecycle (`Draft` $\rightarrow$ `Team Shared` $\rightarrow$ `Enterprise Published`).
- **Climax**: Immediate enterprise-wide reuse with intellectual property protection and guarantees that in-flight **Workflow Runs** remain pinned to their original version via the `SHA-256` cache.
- **Resolution**: New runs automatically resolve the newly approved version.

#### UJ-10. Arthur (Business Lead / Tech Lead) co-designs with the Assistant Agent and runs a background compliance audit Workflow comparing Documentation vs Existing Codebase
- **Persona + context**: Arthur (Business Lead / Tech Lead) suspects that certain critical business rules are misimplemented in an existing codebase (`git://...`) or that reference documentation (**Knowledge Base**) is out of date. He wants an exhaustive cross-audit without blocking his workday.
- **Entry state**: Signed in to **Chat-First + Canvas**; business documentation is indexed in the **Knowledge Base** and the Git repository is accessible via the **Federated Catalog** (in *Passthrough* mode).
- **Path**:
  1. Arthur asks the **Assistant Agent** to propose a **Workflow** comparing business documentation against the existing codebase.
  2. The **Assistant Agent**'s node workflow queries the **Federated Catalog** and **Ontology**, then renders a 4-**Step** **Workflow-as-Code** proposal in the **Canvas** (*1. Extract documented business rules $\rightarrow$ 2. AST/Code scan in Sandbox $\rightarrow$ 3. Cross-check & Orthogonal Agentic Gate $\rightarrow$ 4. Divergence & arbitration report*).
  3. Arthur requests a modification in natural language (e.g., target the `billing/` module, verify existing unit tests, and require explicit classification between *Suspected code defect* and *Suspected stale doc*). The **Assistant Agent** updates the YAML manifest and validates schema compliance via the **Deterministic Gate** (`FR-11`).
  4. Arthur asks the **Assistant Agent** to save this **Workflow** in his **Workspace** and launch it immediately in the background (*Fast-Path / Background Audit mode*). He fills in the initial **Mandatory Human Anchor** (audit scope and intent) and continues his other work while workers execute the **Workflow Run** asynchronously, accumulating discrepancies and hypotheses (`[ASSUMPTION]`, `[BUG_CODE_SUSPECTED]`, `[DOC_OBSOLETE_SUSPECTED]`) without halting intermediate steps.
- **Climax**: As soon as background execution finishes, Arthur receives a real-time notification (`< 500 ms`) in his **Notification Center** (`FR-2`). In one click, he opens the comparison report in the **Canvas**, structured by a 4-block **Review Briefing** (`FR-6`) and accompanied by **Chunked Validation** where each detected discrepancy calls for his **Human Arbitration** (`Intention -> Code`: create a code fix or mark the doc `STALE_WARNING` `FR-23`).
- **Resolution**: No buggy business rule is silently turned into documentation, and Arthur arbitrates the corrective actions to launch in minutes.

#### UJ-11. Claire (BU Director) & Marc (Tech Lead) configure a scheduled Autonomous Workflow generating a high-semantic-complexity multi-source executive synthesis report
- **Persona + context**: Every Monday at 07:00, Claire (BU Director) and Marc (Tech Lead) need a **Consolidated Product Health, Debt & Delivery Risk Report** for the *Payment* solution. A SQL query or classic BI dashboard cannot produce it because truth is scattered and unstructured across 3 **Jira** projects (`jira:product`, `jira:secops`, `jira:infra`), 4 **Git** repositories (`git://...`), 2 **Confluence** spaces (`confluence://...`), and **DB** schemas (`db://...`), and must be reconciled through the **4-level Ontology** (engineering teams talk about *"service-auth circuit-breaker timeout"* while the BU speaks of *"checkout abandonment risk"*).
- **Entry state**: Marc assembled the `weekly-multisource-intelligence-report` workflow (`criticality: LOW_NON_CRITICAL`, `execution_regime: AUTONOMOUS_CONTRACT`) with a **Cron (`0 7 * * 1`)** trigger and signed the **Autonomy Contract Human Anchor** (`max_cost_per_run_usd: $2.50`, `tie_break_policy: ONTOLOGY_AXIOM_FIRST`, Read-Only `service_principal` identity).
- **Path**:
  1. On Monday at 07:00, the scheduler idempotently triggers the **Workflow Run** (`trigger_idempotency_key`) and pins all sources in `run-lock.json`.
  2. **Step 1 (Collection & Correlation via Sub-Workflows)**: The workflow launches 3 isolated **Sub-Workflows (`SUB_WORKFLOW`)** in parallel analyzing ASTs and commits across the 4 `git://` repos, cross-referencing tickets from the 3 `jira://` projects and `confluence://` pages via the **Tripartite Graph**, and aggregating FinOps/SLA telemetry (`FR-30`).
  3. **Step 2 (Cross-Domain Reasoning & Autonomous Ontological Tie-Breaking)**: Faced with two equivalent interpretations of a latency drift, the agent applies `tie_break_policy: ONTOLOGY_AXIOM_FIRST` via an **Ontology N2 (BU)** axiom prioritizing customer-journey impact, and logs `[AUTONOMOUS_TIE_BREAK: ONTOLOGY_RULE]` in `step_memlog_jsonb` (`FR-5`, `FR-29`).
  4. **Step 3 (Deterministic Gate & `fact_verification` Agentic Gate)**: The **Deterministic Gate** validates the dual-audience **Artifact Template** schema, and the **Agentic Gate** (orthogonal model) verifies via the `fact_verification` lens that 100% of cited facts and numbers point to a real URI in `run-lock.json` (`agentic_score = 0.94 >= 0.90`).
  5. **Step 4 (Governed Publication)**: The validated report is published in the **Blackboard** and appears in the collapsed `🤖 Autonomous Runs` compartment with the badge `🤖 EXECUTED WITHOUT HUMAN — Contract #a8f3c2`.
- **Climax**: At 08:00, Claire and Marc have an expert-grade cross-analyzed synthesis with zero manual intervention and zero hallucinations.
- **Resolution**: The run feeds metrics `SM-A1..A3` and 10% of runs are audited *post-hoc*.
- **Edge case**: If `agentic_score < 0.90` or a critical source is unavailable, the Gate blocks automatic publication and escalates the run to `⚡ Actions Required`.

#### UJ-12. Yanis (Tech Lead) & Karim (Platform / SRE Engineer) supervise an autonomous incident-qualification loop from log sink to post-resolution verification (`AIOPS-INCIDENT-LOOP-01`)
- **Persona + context**: A recurring error line appears in production in the **centralized log sink** (`LogSinkQueryPort`: Elasticsearch / OpenSearch / Loki). Under the **`AIOPS-INCIDENT-LOOP-01`** reframing, the team wants ORCIA to automatically launch an incident-qualification workflow to perform read-only contextual diagnosis, prepare the remediation intent package, create or qualify the Jira incident ticket, and provide an MCP context bundle usable inside the developer's IDE, then verify in the log sink after external resolution that the error has disappeared — **with zero source-code modification on the Space's application, zero Git writes (branch/PR/MR/Revert), and zero application TDD Sandbox execution by ORCIA**.
- **Entry state**: An observability trigger (`trigger_type: LOG_SINK_ALERT`, `criticality: STANDARD`) is active on the *Payment* Workspace, covered by an **Autonomy Contract** signed by Yanis (`TEAM_LEAD`) and Karim (`SRE`), with `AtlassianJiraConnector` configured.
- **Path**:
  1. **Idempotent Triggering from the Log Sink (`LogSinkQueryPort`)**: The log sink emits an alert to ORCIA with the stacktrace and `trace_id`. ORCIA computes `error_fingerprint_sha256` (`service + exception + top_frame`) and applies the dual lock (Redis cooldown + `UNIQUE (trigger_id, trigger_idempotency_key)`) so that only **one autonomous `WorkflowRun`** is created despite hundreds of log occurrences (`FR-29`).
  2. **Step 1 — Read-Only Multi-Source Qualification & Diagnosis (`root_cause_confidence >= 0.90`)**: The agent correlates the trace via `LogSinkQueryPort`, the **Ontology**, and the read-only **Tripartite Graph** (`confluence://` runbooks, `jira://` past incidents, `ARCHITECTURE-SPINE.md`, and strictly optional read-only `codegraph-mcp`). The **Orthogonal Agentic Gate** evaluates diagnostic certainty: if `< 0.90`, the run halts in `PAUSED_AUTONOMOUS_ESCALATION` and pages on-call; if `>= 0.90`, it continues automatically.
  3. **Step 2 — Remediation Intent Package, Qualified Jira Ticket & MCP Context Bundle (Zero Git Writes)**: The agent formalizes the **Remediation Intent Artifact** and creates/qualifies the **Jira** incident ticket (`AtlassianJiraConnector` on `enterprise_connectors`, `SPECIFIES/FIXES` link), while exposing the **MCP Context Bundle** (`/api/v1/mcp`) ready to be consumed by the developer in their IDE (VS Code, Cursor, Claude Code, Antigravity) to implement and ship the fix themselves outside ORCIA.
  4. **Step 3 — Closed-Loop Post-Resolution Verification (`POST_ACTION_VERIFICATION`)**: Once the Jira ticket or alert is marked resolved (or at the end of the configured observation window), the final step queries `LogSinkQueryPort` and OpenTelemetry probes to confirm `error_fingerprint_sha256` has vanished (`0 occurrences`) and close the **Auditable Provenance** record.
- **Climax**: From detecting an error line in the log sink to closed-loop post-resolution confirmation, the incident is deduplicated, diagnosed on cross-checked evidence, tracked in Jira, and delivered to the IDE via MCP with zero code edits or Git writes by ORCIA.
- **Resolution**: MTTR drops thanks to instant IDE-ready qualification, while source code and Git repository sovereignty remains `100%` in the hands of developers.
- **Edge case (`CIRCUIT_OPEN` Circuit Breaker & Kill-Switch)**: If the error line reappears in the log sink during `POST_ACTION_VERIFICATION` or cost exceeds the contract cap, ORCIA marks the run as verification-failed, reopens/comments on the Jira ticket, opens the Trigger circuit breaker (`CIRCUIT_OPEN`), and alerts Yanis and Karim in `< 500 ms` via SSE.
- **Expected PostgreSQL 18 persistence**: Tables `autonomy_contracts`, `workflow_triggers`, `trigger_webhook_deliveries`, `workflow_runs`, `autonomous_post_hoc_audits`, and `audit_ledger` (`CAP-201`, `AIOPS-INCIDENT-LOOP-01`).

#### UJ-13. Thomas (Platform Administrator) bootstraps the Day-0 instance, configures the exclusive authentication policy, and secures temporary password rotation
- **Persona + context**: Thomas deploys a fresh Day-0 ORCIA instance (`0` users in database) or resets one (`pnpm db:reset`). He must create the first `PLATFORM_ADMIN` account, pick the organization's exclusive authentication policy (`LOCAL` or `OIDC`), enable two-factor authentication (`EMAIL_OTP` or `TOTP`), and ensure every invited account with a temporary password rotates it on first login.
- **Entry state**: Instance booted on `/login` or `/bootstrap` in Day-0 state (`0` accounts in database), protected by `ORCIA_BOOTSTRAP_TOKEN` for non-local access.
- **Path**:
  1. **1st Administrator Creation (`CAP-005`, `CAP-004`)**: The Day-0 bootstrap modal prompts Thomas to create his administrator account (validating the bootstrap token if applicable) and immediately persists his identity in PostgreSQL 18.
  2. **Progressive Onboarding `1/6` (`CAP-061`)**: On the empty Cockpit, the onboarding banner guides Thomas step by step (Organization, AI Models, Space, Sources, Agents) with zero pre-filled mock data.
  3. **Exclusive Auth Policy & 2FA (`CAP-001`, `CAP-058`)**: In **⚙️ Configuration › Authentication** (accessible exclusively to `PLATFORM_ADMIN` and `SECOPS`), Thomas switches the policy to exclusive `LOCAL` (or exclusive `OIDC`) and enables 2FA (`TOTP RFC 6238` or `EMAIL_OTP` via `SMTP_MAIL`).
  4. **Sign-in & temporary password rotation (`CAP-001`)**: An invited teammate signs in on `/login` with their temporary password, passes the 2FA challenge (`auth_login_challenges`), and is prompted via the dedicated banner to set their permanent password (verifying current password and keeping the session active across `F5` reload).
  5. **Bilingual FR/EN Day-0 & Localized RFC 9457 Errors (`CAP-230`)**: Day-0 bootstrap, `/login`, and authentication error flows render cleanly in both French and English, emitting localized RFC 9457 problem envelopes (`title`/`detail`) with zero hardcoded fallback strings.
- **Climax**: The instance transitions from a blank Day-0 state to a governed, exclusively authenticated, 2FA-protected platform without relying on ephemeral in-memory state.
- **Resolution**: The `HttpOnly` session rehydrates from PostgreSQL 18 on every restart or `F5` refresh, and `pnpm db:reset` cleanly restores Day-0 state at any time.
- **Edge case**: A bootstrap attempt without a valid `ORCIA_BOOTSTRAP_TOKEN` from a non-local address returns `HTTP 403`, entering a wrong current password during rotation returns an explicit error without logging the user out, and a non-`PLATFORM_ADMIN` user can neither view nor modify the authentication policy.
- **Expected PostgreSQL 18 persistence**: Tables `users`, `iam_accounts`, `platform_auth_settings`, `auth_login_challenges`, `system_bootstrap_runs`, `user_onboarding_states`, `org_units`, `workspaces`, `platform_settings`, and `catalog_items` (`CAP-001`, `CAP-004`, `CAP-005`, `CAP-058`, `CAP-061`, `CAP-230`).

#### UJ-14. Claire (BU Lead) & Marc (Team Lead) govern their subtree in My Organization, invite members via scoped delegation, and audit `/activity`
- **Persona + context**: Claire (`BU_LEAD` for the *Payment* BU) and Marc (`TEAM_LEAD` for the *Core Ledger* team) must structure their multi-level org chart, invite teammates with temporary passwords, appoint a Glossary Lead (`ONTOLOGY_LEAD`), handle team notifications, and inspect provenance in `/activity` without accessing other BUs or global settings reserved for `PLATFORM_ADMIN`.
- **Entry state**: Claire and Marc are authenticated with their respective roles in an organization containing multiple BUs and teams; **⚙️ Configuration** (5-tab `/settings`) is hidden from them, whereas **🏢 My Organization** (`/organization`) is accessible.
- **Path**:
  1. **Delegated Org Chart in `/organization` (`CAP-067`, `CAP-203`)**: Claire views and administers only her subtree (*Payment › Sub-BUs / Teams*), appoints co-leads, creates a sub-team, and inspects the `7`-role native matrix (including `ONTOLOGY_LEAD`) in a modal.
  2. **Scoped Invitation & Temporary Password (`CAP-051`, `CAP-203`)**: Marc invites a new developer to his team via the scoped invitation modal (anti-escalation guard preventing granting a role above one's own scope). ORCIA generates a random `12`-character temporary password displayed in the copy-paste modal.
  3. **IAM Directory, SecOps Exceptions & Anti-Lockout (`CAP-050`, `CAP-051`, `CAP-058`)**: On the Administration side (`/settings?tab=iam`), Thomas (`PLATFORM_ADMIN`) or Sophie (`SECOPS`) manages the IAM directory (protected against locking out the last admin) and grants or revokes SecOps exceptions in the dedicated drawer.
  4. **Team Notifications & Scoped `/activity` (`CAP-043`, `CAP-065`, `CAP-203`)**: Marc processes notifications addressed to his team in `/inbox` (with explicitly disabled buttons when an action is unavailable), then opens `/activity` strictly filtered to events (`org_unit_id`, `workspace_id`) in his subtree with sealed JSON/Markdown export.
- **Climax**: Each lead manages their teams and audits activity autonomously within their exact scope, while cross-BU isolation remains airtight.
- **Resolution**: Hierarchy, invitations, `ONTOLOGY_LEAD` assignments, and append-only `audit_ledger` entries survive `F5` reload.
- **Edge case**: Any attempt by a `TEAM_LEAD` or `BU_LEAD` to invite a user outside their subtree, grant themselves `PLATFORM_ADMIN`, read `/activity` of another BU, or mutate an `audit_ledger` entry is blocked (`HTTP 403` / immutable SQL trigger).
- **Expected PostgreSQL 18 persistence**: Tables `org_units`, `iam_accounts`, `users`, `role_permission_grants`, `workspaces`, `workspace_memberships`, `workspace_invitations`, `task_notifications`, `audit_ledger`, `run_lock_manifests`, `platform_settings`, and `platform_auth_settings` (`CAP-043`, `CAP-050`, `CAP-051`, `CAP-058`, `CAP-065`, `CAP-067`, `CAP-203`).

#### UJ-15. Thomas (Platform Administrator) configures the AI Models Hub (0-token discovery, live test, global 1024 embedding, blocking reindexing) and core Connectors
- **Persona + context**: Before teams can use **My Assistant** or semantic RAG, Thomas must register at least one Chat/Reasoning model and **the single `GLOBAL` Embedding model (`dim 1024`)** in `/settings/ai-models`, test their live connectivity, handle blocking reindexing on embedding model changes, and configure core connectors (`Git`, `Jira`, `Confluence`, `SMTP_MAIL`).
- **Entry state**: Freshly started instance (`0` hard-coded default models); missing an embedding model blocks **My Assistant**, semantic search, and document ingestion with a dedicated banner.
- **Path**:
  1. **`0`-Token Dynamic Discovery & Assisted Input (`CAP-052`, `CAP-190`)**: In **⚙️ Configuration › AI Models** (`/settings/ai-models`), Thomas enters the provider URL and clicks *Discover models*: ORCIA queries the standard endpoint without consuming tokens (`$0`) and populates the combobox (or accepts free-form input).
  2. **Live Chat (`max_tokens=1`) & Embedding (`dim 1024`) Test with SSRF Guard (`CAP-053`, `CAP-190`)**: Thomas runs a live test on the Chat model (`max_tokens=1`, real measured latency) then on the single `GLOBAL` Embedding model (strict `1024`-dimension check; explicit rejection of URLs targeting `169.254.0.0/16` / Cloud metadata). Every test is logged in `audit_ledger` (`ADMIN_CONNECTION_TEST`).
  3. **Unblocking My Assistant & Blocking Reindexing (`CAP-190`)**: Once the `GLOBAL` embedding model is active, **My Assistant** and RAG ingestion unlock. If Thomas later swaps that embedding model for another, ORCIA launches an idempotent reindexing job (`rag_reindexing_jobs`), displays the active reindexing banner in `/settings/ai-models` and `/assistant`, and restores access once `halfvec(1024)` vectors are recomputed.
  4. **Core Connectors Hub & Write-Only Secrets (`CAP-054`, `CAP-320`)**: In **⚙️ Configuration › Connectors**, Thomas configures `Git` (including the native `GITHUB` connector with Ed25519 SSH deploy key generation, public-key-only display, write-only private key, and SSRF/probe guard), `Jira`, `Confluence`, and `SMTP_MAIL` using the write-only secret field (`SecretField`) that shows only the fingerprint and never re-exposes the secret after saving.
- **Climax**: No fake models or degraded hashing are ever used: the platform verifies true vector dimensionality (`1024`), shields endpoints from SSRF, and orchestrates embedding model swaps without data loss.
- **Resolution**: LLM tiers and core connectors are persisted, auditable, and immediately operational after `F5`.
- **Edge case**: While no valid `GLOBAL` embedding model is configured (or during blocking reindexing), any RAG message or ingestion returns an explicit refusal with a banner guiding to `/settings/ai-models`; an SSRF URL or vector dimension $\neq 1024$ is rejected with a clear RFC 9457 error message.
- **Expected PostgreSQL 18 persistence**: Tables `llm_model_endpoints`, `workspace_llm_tier_mappings`, `inference_attempts`, `rag_reindexing_jobs`, `rag_reindexing_pending_ingestions`, `kb_chunks`, `enterprise_connectors`, `connector_schemes`, and `audit_ledger` (`CAP-052`, `CAP-053`, `CAP-054`, `CAP-190`, `CAP-320`).

#### UJ-16. Lucas (Developer) manages preferences in the My Account popover, configures Passthrough tokens / IDE MCP keys, and inspects `/profile`
- **Persona + context**: Lucas wants to customize appearance (light/dark theme, language), manage personal credentials for enterprise tools (*Passthrough* Git/Jira/Confluence), generate an IDE/MCP access key for VS Code / Cursor, and review personal activity (tokens consumed, activity streaks, top resources).
- **Entry state**: Lucas is signed in to the Direction C 4-zone shell; the legacy top-right login menu has been removed in favor of the **My Account** control anchored at bottom-left of the sidebar.
- **Path**:
  1. **Bottom-Left My Account Popover & 5-Tab Settings Modal (`CAP-063`, `CAP-230`)**: Lucas clicks his avatar at bottom-left of the sidebar, opens the 5-tab **Settings** modal, switches theme and `FR`/`EN` UI language (persisted in `user_preferences`, reapplied with zero flash across cold `F5` reload, and governing localized RFC 9457 API error envelopes), and updates his password if the temporary password banner is active.
  2. **Passthrough Tokens & Permission Broker (`CAP-003`, `CAP-063`)**: In the *Tool Access (Passthrough)* tab, Lucas stores his encrypted personal tokens for Git/Jira/Confluence to prevent execution blocks or unblock a Permission Broker request.
  3. **`SHA-256`-Hashed IDE & MCP Keys (`CAP-063`)**: In the *IDE & MCP Keys* tab, Lucas generates a scoped `pat_mcp_*` token with expiration (`30d`/`90d`), copies the one-time displayed token (only its `SHA-256` digest is stored in DB), and can revoke it at any time.
  4. **Dedicated `/profile` Page (`CAP-069`)**: Lucas opens **My Profile** (`/profile`) from the bottom-left popover: he checks his role/BU/team badges, `4` KPIs (tokens consumed, activity streaks, My Assistant turns, runs), `Top 5` popular items, and a direct *Edit* link to the Security tab of his settings.
- **Climax**: All personal preferences, IDE/MCP keys, and individual metrics are centralized in a familiar flow and durably persisted in DB.
- **Resolution**: After `F5` reload, theme, language, active MCP keys, and `/profile` KPIs remain strictly identical and isolated from other users.
- **Edge case**: A user can never read or revoke another account's MCP key or `/profile` stats (`HTTP 403` / `404` anti-IDOR), and an expired or revoked MCP token is immediately rejected on `/api/v1/mcp`.
- **Expected PostgreSQL 18 persistence**: Tables `user_preferences`, `user_mcp_tokens`, `users`, `permission_broker_policies`, `permission_broker_tickets`, `user_passthrough_credentials`, `user_connector_passthrough_tokens`, `audit_ledger`, `step_executions`, `workflow_runs`, `iam_accounts`, and `org_units` (`CAP-003`, `CAP-063`, `CAP-069`, `CAP-230`).

#### UJ-17. Helene (PM) & Lucas (Developer) work daily in My Assistant (4-level governance, 3 speeds, streaming/thinking, `[S1]/[G1]/[O1]` citations, Lock V5, collaborative folders & reflexive trace)
- **Persona + context**: Helene and Lucas use **My Assistant** (`/assistant`) to explore their Space's documentary sources and codebase, ask quick or deep questions, invoke an `@Agent` equipped with surgical line-by-line inspection (`#Lstart-end`), organize threads into shareable folders, and turn drafts into governed deliverables.
- **Entry state**: Lucas selected his `(Team, Space)` pair; the `GLOBAL` embedding model is active (`CAP-190`) and the Space holds indexed sources.
- **Path**:
  1. **4-Level Governed Customization (`CAP-022`, `CAP-070`)**: In *⚙ Assistant settings*, Lucas adjusts his personal instructions (`Mode A`) or inspects Space customization (`Mode B` studio between the non-bypassable 5-layer `AssistantHarness` bounds).
  2. **3-Speed SSE Conversation, Stop, Thinking & Attachments (`CAP-071`, `CAP-074`, `CAP-075`, `CAP-076`)**: Lucas attaches a document, picks **Standard** (`TTFT < 1.2 s` via assembled prompt cache) or **Deep** speed (with collapsible progressive thinking panel strictly separated from final Markdown content), and can abort generation mid-stream via **Stop** (or let the turn finish in the background).
  3. **Deterministic Citations `[S1]/[G1]/[O1]` & Lock V5 (`CAP-072`)**: The response renders clickable pills pointing to source `[S1]`, glossary `[G1]`, or tool `[O1]`. When Lucas tries to publish an assistant-generated draft directly to Git/Jira/Confluence, **Lock V5** enforces going through a governed Process Gate.
  4. **Thematic Folders & Collaborative Threads (`CAP-073`, `CAP-075`)**: Lucas files the thread in a thematic folder with pinned notes, shares it with Helene (turn lock preventing simultaneous sends while preserving individual identity), and can launch a process directly from the folder.
  5. **`@agent` Reflexive Trace, Source Code RAG / CodeGraph Tools & `#Lstart-end` Inspector (`CAP-160`, `CAP-330`)**: Mentioning `@space-architect`, Lucas follows the step-by-step reflexive execution trace, invokes governed Source Code RAG and CodeGraph Assistant tools enforcing workspace URI authorization, and opens the surgical source inspector on verified `[S1]`/`[G1]` citations and `#Lstart-end` ranges.
- **Climax**: **My Assistant** combines instant responsiveness, verifiable evidence filtered by reader permissions, folder collaboration, and code exploration without ever bypassing Process governance.
- **Resolution**: History, folders, notes, assistant settings, and reflexive traces persist across `F5`.
- **Edge case**: If a cited source is restricted for a shared-folder reader, the pill displays `[S1 · 🔒 Restricted source — Request access]` with zero snippet leakage; any attempt to edit locked `AssistantHarness` layers or bypass Lock V5 is rejected (`HTTP 422`).
- **Expected PostgreSQL 18 persistence**: Tables `assistant_threads`, `assistant_folders`, `assistant_folder_shares`, `workspace_customization_overrides`, `user_preferences`, `kb_chunks`, `code_graph_edges`, `ontology_concepts`, `llm_model_endpoints`, `workspace_llm_tier_mappings`, `inference_attempts`, `reflexive_execution_sessions`, `workflow_definitions_v2`, `workflow_runs`, `step_executions`, and `blackboard_snapshots` (`CAP-022`, `CAP-070`..`CAP-076`, `CAP-160`, `CAP-330`).

#### UJ-18. Yanis (Tech Lead) & Nadia (ONTOLOGY_LEAD) govern multi-nature Sources, `SHA-256` freshness, `codegraph-mcp`, DNA chain & Glossary `L4 → L1` promotions
- **Persona + context**: Yanis manages technical and documentary resources for his *Payment* Space in **📦 My Spaces** (`/workspaces/$wsId/sources`), while Nadia (designated `ONTOLOGY_LEAD`) oversees semantic consistency of the DNA chain (`DIRECTIVE ➔ STANDARD ➔ MECHANISM`) and arbitrates Glossary promotion proposals from Run (`L4`) up to Enterprise (`L1`).
- **Entry state**: The *Payment* Space exists in **My Spaces**; Nadia holds the `ONTOLOGY_LEAD` role on her scope.
- **Path**:
  1. **Multi-Nature Sources, Guided Git Onboarding, Source Code RAG, `SHA-256` Freshness & `codegraph-mcp` (`CAP-011`, `CAP-080`, `CAP-180`, `CAP-320`, `CAP-330`)**: In `/workspaces/$wsId/sources`, Yanis uses guided Git repository onboarding backed by the native `GITHUB` connector and Ed25519 SSH deploy keys (`CAP-320`), attaches multiple sources (`git://`, `confluence://`, `jira://`, `db://`, and `codegraph-mcp` backed by the isolated sidecar), qualifies their role (`ACTIVE` vs `REFERENCE`) and mode (`Read-only` vs `Target`), and enables Source Code RAG indexing (doc + AST chunks with RRF ranking) plus workspace URI authorization (`CAP-330`). When a webhook or `POLLING_24H` probe sweep detects a `SHA-256` digest drift, a `[STALE_WARNING]` alert appears and the tripartite `Confluence ↔ Jira ↔ Git` graph updates during incremental reindexing.
  2. **Artifact Location Cascade & Waivers (`CAP-080`, `CAP-081`)**: Yanis configures the Space's default deliverable destination and, if an alert targets a local Standard (`3_WORKSPACE`), may record a temporary waiver (`workspace_exception_waivers`) — whereas a `1_ENTERPRISE` Directive cannot be waived without SecOps/Admin approval (`Lock V1`).
  3. **DNA Chain & Compilation to Verified Mechanism (`CAP-081`, `CAP-084`)**: In the *Glossary* tab, Yanis links a Standard to a compiled, self-tested (`PASS`/`FAIL`) executable mechanism attached to the Space, and triggers doc generation if needed.
  4. **`ONTOLOGY_LEAD` Glossary Promotions (`CAP-010`, `CAP-084`)**: In `/ontology` and *My Spaces › Glossary*, Nadia reviews the `✨ To validate` queue, runs *What-If* impact previews across dependent templates/workflows, approves or dismisses candidates, and approves `L4 → L3 → L2 → L1` promotions reserved for `ONTOLOGY_LEAD`.
- **Climax**: Space sources stay faithful to live code and specifications, and semantic capital evolves under strict control without cross-scope key collisions.
- **Resolution**: Attached sources, freshness statuses, waivers, DNA rules, and promoted concepts survive `F5` reload.
- **Edge case**: A user without `ONTOLOGY_LEAD` cannot approve a promotion to `L2`/`L1` (`HTTP 403`), attempting to create a concept with a colliding key in the same scope returns `HTTP 409`, and attaching a `db://` source indexes only the DDL schema (zero transactional rows).
- **Expected PostgreSQL 18 persistence**: Tables `workspaces`, `workspace_datasources`, `workspace_exception_waivers`, `workspace_customization_overrides`, `datasource_webhook_deliveries`, `domain_events_outbox`, `code_graph_edges`, `kb_documents`, `kb_chunks`, `tripartite_trace_edges`, `kb_stale_alerts`, `ontology_concepts`, `ontology_relations`, `ontology_axioms`, `ontology_promotion_proposals`, `ontology_rejected_candidates`, and `catalog_items` (`CAP-010`, `CAP-011`, `CAP-080`, `CAP-081`, `CAP-084`, `CAP-180`, `CAP-320`, `CAP-330`).

#### UJ-19. Karim (Platform Engineer) & Marc (Tech Lead) build 6-block Agents, MCP/A2A Services (Test Bench), Declarative Packs, Wizards & Process Studio v2 (11-stage VSM, 5-block Studio, HITL)
- **Persona + context**: Karim industrializes reusable building blocks (6-block Agents, Skills, MCP Servers / A2A Remote Agents, 100% declarative Business Packs, Onboarding Wizards) and Marc assembles, tests, and executes full value streams and processes in **Process Studio v2**.
- **Entry state**: Karim and Marc hold authoring permissions on the Space and Catalog; declarative packs (`packs/sdlc`, `packs/orcia-docs`, `orcia-pack-builder`) are registered.
- **Path**:
  1. **6-Block Agents, Skills & MCP/A2A Services (`CAP-090`, `CAP-091`, `CAP-092`, `CAP-082`)**: In **🤖 My Agents** (`/agents`), Karim creates an agent via the `6`-block structured editor (A..F), checks the `6/6` checklist of the pinned assistant and pack-level visibility, then connects an MCP service or A2A remote agent via the **Live Test Bench `🔌`** (`5s` timeout, `ADMIN_CONNECTION_TEST` logging, non-blocking `Passthrough` detection).
  2. **RBAC Federated Catalog, Declarative Packs & Wizards (`CAP-002`, `CAP-055`, `CAP-056`, `CAP-057`)**: In `/catalog`, `/settings/packs`, and `/wizards`, Karim publishes the resource with split permissions (`DISCOVER` vs `READ_SOURCE`), activates a single business pack per scope (exclusivity enforced), and verifies resumability of a durable wizard after closing.
  3. **Process Studio v2: `11`-Stage Macro-VSM, `5`-Block Studio & `4`-Action HITL (`CAP-140`, `CAP-150`)**: In **☍ My Processes** (`/processes`, `/processes/vsm/$vsmId`, `/processes/studio/$workflowId`), Marc navigates the interactive `11`-stage Macro-VSM, edits a process in the `5`-block Studio (with dual Objective vs Milestones mode), launches an interactive run, and completes a `4`-action human validation on an artifact diff.
  4. **`orcia-pack-builder` Workshop & Companion Help (`CAP-083`)**: Karim runs processes `1` through `5` of the `orcia-pack-builder` workshop (including `generate-and-attach-help` and `validate_help`) to ship a documented pack whose every help guide is validated prior to activation.
- **Climax**: From a single agent to a multi-step VSM workflow and full business pack, the entire design, live-test, and execution chain is declarative, governed, and testable without polluting production.
- **Resolution**: Agents, MCP services, pack activations, wizard sessions, VSM/Studio v2 definitions, and runs survive `F5` reload.
- **Edge case**: Activating a second competing business pack cleanly replaces the scope's single active pack, a Test Bench `🔌` trial never creates a production run, and activating a generated pack without `validate_help` approval is denied.
- **Expected PostgreSQL 18 persistence**: Tables `catalog_items`, `catalog_acl_entries`, `workspace_customization_overrides`, `workflow_definitions`, `workflow_definitions_v2`, `vsm_definitions_v2`, `declarative_pack_bundles`, `claim_check_artifacts`, `workflow_runs`, `platform_settings`, `wizard_sessions`, `enterprise_connectors`, `audit_ledger`, and `org_units` (`CAP-002`, `CAP-055`..`CAP-057`, `CAP-082`, `CAP-083`, `CAP-090`..`CAP-092`, `CAP-140`, `CAP-150`).

#### UJ-20. Nadia (Team Member) navigates the 4-zone Shell (Desktop & Mobile Companion), searches via 2-speed `⌘K`, consults `ⓘ` Help (`/help`) and Showcase `/showcase`
- **Persona + context**: Nadia alternates between her Desktop workstation at the office and her smartphone on the move. She wants fast navigation across ORCIA's 8 entries, sub-second retrieval of any folder, run, or glossary rule via `⌘K`, jargon-free contextual help, and a live product `/showcase` to share with an internal sponsor.
- **Entry state**: Nadia is authenticated in the Direction C interface (Desktop `>= 1280px` or Mobile Companion `< 768px`).
- **Path**:
  1. **4-Zone Shell & Mobile Companion (`CAP-060`, `CAP-042`)**: On Desktop, Nadia uses the sidebar's dual `(Team/BU, Space)` selector, collapses the rail with keyboard (`[`), and finds her My Account popover at bottom-left. On the go at `< 768px`, the UI switches to the 3-tab Mobile Companion (*Cockpit*, *My Assistant / Arbitration*, *Decisions*) without horizontal overflow, explicitly blocking Desktop-only actions (Studio, Configuration).
  2. **2-Speed Federated `⌘K` Search & Localized Errors (`CAP-062`, `CAP-230`)**: Nadia presses `⌘K`, chooses scope (*This screen* | *This Space* | *All my Spaces*), and types a keyword: lexical matches appear instantly at the top with zero layout shift, followed on typing pause by semantic matches below; `Enter` jumps directly to the target item, and network errors surface as localized RFC 9457 banners matching her active `FR`/`EN` locale.
  3. **Canonical Bilingual Headers, Hybrid Contextual Help `ⓘ` & `/help` (`CAP-064`, `CAP-068`, `CAP-230`)**: Every primary screen renders canonical localized FR/EN headers with zero forbidden emoji clutter. On an empty screen or clicking `ⓘ`, the right help column opens to the localized guide (free of internal architecture jargon), and `/help` exposes practical guides plus the explanation of Space vs Organizational Unit mapping.
  4. **Product Showcase `/showcase` (`CAP-066`)**: From the Help Center banner or `/showcase`, Nadia browses the live showcase of delivered ORCIA capabilities, automatically aligned with the capabilities registry.
- **Climax**: Users stay oriented on both Desktop and Mobile, locate any asset via `⌘K` without visual disruption, and access live documentation consistent with the real product.
- **Resolution**: Sidebar visibility state, help open/closed state, and navigation preferences survive `F5` reload.
- **Edge case**: `⌘K` search never surfaces any item Nadia is not authorized to view, and opening Studio or Configuration on Mobile displays an explicit banner directing to Desktop.
- **Expected PostgreSQL 18 persistence**: Tables `org_units`, `workspaces`, `user_preferences`, `catalog_items`, `kb_chunks`, `ontology_concepts` (plus `read_only_surface: true` views for `CAP-042`, `CAP-066`, `CAP-068` — `CAP-042`, `CAP-060`, `CAP-062`, `CAP-064`, `CAP-066`, `CAP-068`, `CAP-230`).

#### UJ-21. Karim (Platform Engineer) & Marc (Tech Lead) compose, publish, export/import signed declarative APM packs (.zip), bind workspace slots, invoke @/# autocomplete, and enforce 409 unlink guards
- **Persona + context**: Karim industrializes portable, 100% declarative APM packs bundling agents, workflows, VSMs, ontology concepts, and permission policies, while Marc imports signed `.zip` bundles into a fresh Space, wires required workspace slots, invokes namespaced pack entities with `@`/`#` autocomplete in **My Assistant**, and relies on `409` unlink guards to keep active published packs consistent.
- **Entry state**: Karim and Marc are authenticated with authoring rights; Day-0 declarative packs are seeded and a target fresh Space is available in `/settings/packs`.
- **Path**:
  1. **Compose & Publish Draft Pack (`CAP-310`)**: In `/settings/packs`, Karim opens the Declarative Pack Composer, selects eligible workspace entities (agents, skills, workflows, VSMs, ontology concepts, DNA mechanisms), validates closure dependencies, and publishes an immutable versioned pack bundle (`declarative_pack_bundles`).
  2. **Signed `.zip` Export & Fresh-Space Import (`CAP-310`)**: Karim exports the published pack as a signed `.zip` archive (with secret scrubbing and safe manifest verification). Marc imports the `.zip` into a fresh Space, confirming qualified namespacing prevents collisions with existing resources.
  3. **Workspace Slot Binding (`CAP-310`)**: Marc activates the imported pack on the target Space (`workspace_pack_activations`) and binds every declared capability slot (`workspace_pack_slot_bindings`) to concrete Space resources before unlocking pack workflows.
  4. **`@`/`#` Autocomplete & Cold `F5` Persistence (`CAP-310`)**: Inside `/spaces/$workspaceId/assistant`, Marc types `@` and `#` to autocomplete pack-namespaced agents, skills, and ontology terms, then reloads (`F5`) to confirm activations, slot bindings, and qualified references persist verbatim.
  5. **`409` Unlink Guard (`CAP-310`)**: When Karim attempts to delete or unlink an agent or entity still referenced by a published/draft pack membership, ORCIA blocks the destructive action with `HTTP 409` (`pack_draft_memberships` integrity guard) and lists the blocking pack reference.
- **Climax**: Declarative packs move cleanly from composition to cross-Space signed `.zip` distribution without silent collisions, broken slots, or orphaned dependencies.
- **Resolution**: Published bundles, activations, slot bindings, DNA mechanisms, and qualified ontology terms survive cold `F5` reload and remain strictly scoped to their Space.
- **Edge case**: Importing an unsigned/tampered archive or activating a pack with invalid scope fails with `HTTP 422` (plus DB scope trigger); cross-Space activation is rejected, and deleting an entity bound to a pack returns `HTTP 409`.
- **Expected PostgreSQL 18 persistence**: Tables `declarative_pack_bundles`, `pack_draft_memberships`, `pack_dna_mechanisms`, `workspace_pack_activations`, `workspace_pack_slot_bindings`, `catalog_items`, `workflow_definitions_v2`, `vsm_definitions_v2`, `ontology_concepts`, `ontology_relations`, `ontology_axioms`, `permission_broker_policies`, and `audit_ledger` (`CAP-310`).

---

## 3. Glossary

*Downstream workflows (UX, Architecture, Epics/Stories, Implementation) must use these exact terms without synonyms.*

1. **Workflow**: Declarative, versioned definition of a business or personal process composed of an ordered graph of **Steps** (including optional **Sub-Workflows** up to nesting depth 3) separated by **Gates**, enforcing by default the `Intention -> Code` discipline (with `Code -> Doc` retro-documentation reserved for *Brownfield Bootstrap* initialization).
2. **Workflow Run (or Run)**: Execution instance of a **Workflow**, immutably pinned (*Version Pinning*) to the exact versions (`SHA-256`) of the **Workflow**, any **Sub-Workflows**, and all its federated resources.
3. **Step**: Atomic unit of work within a **Workflow**, executed by an **Executor Agent**, a **Sub-Workflow (`SUB_WORKFLOW`)**, a human, or a deterministic script, reading filtered context from the **Blackboard** and producing one or more **Artifacts**.
4. **Mandatory Human Anchor (Human-Led Anchor)**: Critical section or decision of a **Step**, **Artifact Template**, or **Autonomy Contract** flagged `human_authored_required: true` (e.g., business intent, cost-of-inaction risk, tactical breakdown, architecture choice, autonomous trigger contract) that the AI is forbidden to pre-fill in order to eliminate anchoring bias and keep human thinking (*Think*) at the right level.
5. **Gate**: Mandatory checkpoint between two **Steps**. Multiple **Gates** may be chained between two **Steps** across 3 typologies:
   - **Deterministic Gate**: Automated script validation in **Sandbox**, formal verification of the **Artifact Template**, **Ontology** axioms, tests/linters, and **Pattern Drift** detection.
   - **Agentic Gate**: Critical evaluation by an independent **Evaluator Agent** (subject to **Model Orthogonality**), verifying semantic compliance, running the **Cross-Step Invariant Check**, and generating the **Review Briefing**.
   - **Human Gate**: Go/No-Go approval (holistic or chunked) or co-editing by an authorized **Human Profile**, governed by an **Adaptive Gate Policy** (`mandatory_full`, `risk_or_exception_based`, or `sampling`).
6. **Adaptive Gate Policy**: Trigger rule for a **Human Gate** designed to prevent overload and blind approval (*Rubber-Stamping*): 100% mandatory review (`mandatory_full`), review triggered only on risk/exception/drift threshold (`risk_or_exception_based`), or statistical sampling audit (`sampling`).
7. **Model Orthogonality (Cross-Model Evaluation)**: Security constraint requiring the **Evaluator Agent** of an **Agentic Gate** to use a distinct model/provider from the **Executor Agent** and operate in an isolated context (without access to the executor's internal reasoning scratchpad).
8. **Cross-Step Invariant Check (Cross-Step Alignment)**: Verification performed during a **Gate** at step $N$ directly comparing the produced **Artifact** against foundational upstream **Artifacts** (e.g., Step 1 Intent / Architecture / **Ontology**) to prevent drift amplification across steps.
9. **Pattern Drift**: Risk of uncontrolled growth in design or code pattern variability across **Workflow Runs**, degrading global comprehension debt and **Human Reversibility**, detected by **Deterministic Gates** and **Agentic Gates**.
10. **Human Reversibility**: Operational capability for the organization to pause agentic execution at any time while retaining full intellectual comprehension and human maintainability of produced **Artifacts** and code.
11. **Assistant Agent**: Default conversational AI entry point of ORCIA in the **Chat-First + Canvas** interface, adapting its language, synthesis level, and actions to its interlocutor's **Human Profile** via the **Ontology**.
12. **Executor Agent**: Specialized AI agent assigned to carrying out a **Step** or orchestrating a **Workflow Run**.
13. **Evaluator Agent**: Independent AI agent mandated by an **Agentic Gate** to audit an **Artifact** and produce the **Review Briefing**.
14. **Human Profile**: Complete organizational identity of a user combining hierarchical position (Organization / BU / Team), cross-functional groups (Business roles), **Workspaces**, and effective permissions.
15. **Artifact**: Structured deliverable produced by a **Step**, stored and versioned in the **Blackboard**, optionally exposing both a decision view for humans and a structured view for downstream agents.
16. **Artifact Template**: Formal contract (Markdown Jinja/Mustache skeleton and/or JSON/YAML Schema anchored to the **Ontology**) defining **Mandatory Human Anchors**, expected multi-audience structure of an **Artifact**, and chunking boundaries for human review.
17. **Review Briefing**: Cognitive synthesis generated to assist a human reviewing a large **Artifact**, mandatorily comprising: *Summary*, *Key elements*, *Decisions made*, and *Retained assumptions (Assumptions)*.
18. **Human Arbitration (Tie-Break)**: Requirement for an **Executor Agent** encountering multiple equivalent options to ask the human (`WAITING_FOR_HUMAN_ARBITRATION`), or — under `AUTONOMOUS_CONTRACT` — to apply the declared deterministic policy (`tie_break_policy`: `ONTOLOGY_AXIOM_FIRST`, `DEFER_AND_CONTINUE_WITH_ASSUMPTION`, or `PAUSE_AND_ESCALATE`).
19. **Blackboard**: **Ontology**-typed state store scoped to each **Workflow Run**, managing selective, filtered context passing between **Steps** (with lexical isolation for **Sub-Workflows**).
20. **Ontology (Dynamic Multi-Level Ontology)**: Living semantic model structured in 4 inherited layers (*1. Enterprise*, *2. Domain/BU*, *3. Team/Workspace*, *4. Ephemeral/Run*), enriched across conversations and source analysis via governed promotion, and fulfilling 3 roles: **Blackboard**/Template typing, translation per **Human Profile**, and **Gate**/RAG/autonomous tie-break enforcement.
21. **Federated Catalog**: Governed ORCIA registry storing metadata, access rights, and versioned URIs (`db://`, `git://`, `nexus://`) of resources (**Workflows**, **Agents**, **Skills**, **Artifact Templates**, **Ontologies**, **Knowledge Bases**), resolved on the fly with an immutable local cache (`SHA-256`).
22. **Auditable Provenance**: Immutable record for every **Step** and **Gate** capturing exact URIs/hashes of federated resources, model, parameters, assembled prompt, **Knowledge Base** excerpts, FinOps costs, and human decisions or autonomy contracts, guaranteeing deterministic context replay.
23. **Skill**: Modular capability invocable by an agent or **Step** (Markdown + scripts bundle, **MCP** tool, HTTP/OpenAPI connector, or script executed in **Sandbox**).
24. **Knowledge Base (KB / Context)**: Documentary or structured source queried via **Ontology**-guided RAG/GraphRAG to assist **Step** orchestration or execution.
25. **Permission Broker**: Mechanism and AI assistant that checks permissions (user *Passthrough* or agent *Service Principal*) and, upon missing rights, queries the enterprise access-procedure repository to give the human exact step-by-step instructions.

---

## 4. Features

*Each subsection describes a cohesive functional area followed by globally numbered functional requirements (`FR-1` to `FR-36`) with testable consequences and explicit links to User Journeys (`UJ-1` to `UJ-20`) and Glossary terms (§3).*

### 4.1 "Chat-First + Canvas" Experience, Adaptive Assistant Agent & Multi-Run Notification Center

**Description:** Default access to ORCIA is through a hybrid **Chat-First + Canvas** interface where the **Assistant Agent** continuously adapts its tone, synthesis depth, and vocabulary to the signed-in **Human Profile** using the **Ontology**. Users manage personal and team notifications in the **Notification Center** and monitor multiple dynamic **Workflow Runs** concurrently, distinguishing runs where they are *Read-Only Observers*, runs needing intervention (*Contributor / Reviewer*), and runs executing in *Autonomy under Contract*. Implements `UJ-1`, `UJ-4`, `UJ-8`, `UJ-11`, `UJ-12`.

**Functional Requirements:**

#### FR-1 : Default Chat-First + Canvas Interface, Hierarchical Scope Selector (`⌘W`), Global Menu (7 Modules) and Assistant Agent Adaptation to Human Profile
Authenticated users land by default in the **Chat-First + Canvas** interface where the **Assistant Agent** automatically adapts responses, displayed indicators, and terminology to their **Human Profile** (Role, Business Unit, Team, Permissions) via the **Ontology**, while providing a sidebar-header **Hierarchical Scope Selector (`⌘W`: `🌐 Global Platform → 🏢 BU / Tribe → 👥 Team → 🗂️ Software Solution Workspace`)** and an RBAC-filtered **Global Navigation Menu** covering ORCIA's 7 functional areas: (1) *Cockpit & Conversation*, (2) *Inbox, Runs & Workspaces Command Center*, (3) *Federated Catalog*, (4) *Ontology & Knowledge Bases (KB)*, (5) *Governance, Gates & Permissions*, (6) *FinOps, Audit & Reversibility*, and (7) *Administration & Connectors*. Implements `UJ-1`, `UJ-2`, `UJ-4`, `UJ-8`, `UJ-9`.

**Consequences (testable):**
- When a user with the `BU Director` role (`UJ-8`, `UJ-11`) queries a **Workflow Run**, the **Assistant Agent** returns budget KPIs, TTM, and business risks using *Enterprise/BU*-level **Ontology** terms.
- When a user with the `Tech Lead` role (`UJ-3`, `UJ-5`, `UJ-12`) queries the same **Workflow Run**, the **Assistant Agent** returns technical details, API schemas, **Sandbox** logs, and *Team / Workspace*-level **Ontology** terms.
- The **Hierarchical Scope Selector (`⌘W`)** and **Global Navigation Menu** allow switching at any time to any of the 7 modules or filtering the app to the entire enterprise (`PLATFORM_ADMIN`), a BU/Tribe (`BU_DIRECTOR`), a team (`TEAM_LEAD`), or a specific **Workspace** in the main **Canvas** while keeping the contextual **Assistant Agent** accessible alongside.

#### FR-2 : Unified Notification Center (Individual & Team) with Claim and Real-Time Presence
Users can inspect and resolve in a unified inbox all notifications addressed to them personally or to their team/cross-functional group, covering 3 intervention types: **Artifact** approval at a **Human Gate**, response to an AI agent question (**Human Arbitration**), and response to a human question/challenge, while grouping compliant autonomous runs noiselessly per trigger. Implements `UJ-4`, `UJ-11`, `UJ-12`.

**Consequences (testable):**
- Notifications are filterable by scope (*Mine*, *My Team*, *Autonomous Runs*) and by type (*Artifact to Validate*, *AI Agent Question / Autonomous Escalation*, *Human Question*, *Permission / Staleness Alert*).
- When a team member opens or claims a team notification, the system acquires a real-time presence lock (`< 500 ms` via WebSocket/SSE) displaying *"In progress by [User]"* to teammates and preventing conflicting concurrent approvals.

#### FR-3 : Multi-Level Unified Workspaces Command Center (*Runs, Sources, Agents/Workflows, Teams*), Multi-Workflow Supervision and Observer vs Contributor Separation
Users have a **Unified Workspaces Command Center (`/workspaces` and `/workspaces/[workspaceId]`)** structured into **4 consolidated tabs** (*1. `Workflow Runs` & Artifacts*, *2. Dedicated & shared sources `N × git://`, `N × jira://`, `N × confluence://`, `db://`, `nexus://`*, *3. Workflows, Agents, Triggers & 4-level Overrides `Base → Team → Workspace → User`*, and *4. Teams, Members & Governance*), scaling fractally (upward *Roll-up* and downward *Drill-down*) to the selected scope (`⌘W`) and **Human Profile**:
- **Global Level (`🌐 Global Platform` — `PLATFORM_ADMIN`, `UJ-9`)**: inspection and administration of 100% of BUs, teams, sub-teams, Workspaces, sources, agents/workflows, and `Workflow Runs` instances across the platform (technical and FinOps metadata of `CONFIDENTIAL_RESTRICTED` Workspaces remain visible for operations, while their *Blackboard* business content is hidden unless explicitly authorized).
- **Organization / BU Level (`🏢 My BU / Tribe` — `BU_DIRECTOR` `UJ-8` or Parent Team Lead)**: consolidated (*Roll-up*) view across all teams, sub-teams, and Workspaces in their organization (supervision of all `Workflow Runs` in **Read-Only `READ_ONLY_OBSERVER`** mode excluding `CONFIDENTIAL_RESTRICTED`, source mapping and `[STALE_WARNING]` alerts, management of `SHARED_BU` / `SHARED_TEAM` agents/workflows and team overrides).
- **Team Level (`👥 My Team` — `TEAM_LEAD`) & Solution Level (`🗂️ Workspace` — Contributors `UJ-1..7`, `UJ-10..12`)**: full management of the team's solution Workspaces, their multiple sources (`git://`, `jira://`, `confluence://`), agents/workflows, autonomous triggers and `WORKSPACE` overrides, and steering of `Workflow Runs` in two strict modes: **Read-Only (`READ_ONLY_OBSERVER`)** or **Contributor / Reviewer (`CONTRIBUTOR_ACTION_REQUIRED`)**. Implements `UJ-1` to `UJ-12`.

**Consequences (testable):**
- In *Read-Only* mode (including *Roll-up* supervision by a BU Director or Parent Team Lead), the user views **Step** and **Gate** progress as well as authorized **Review Briefings**, while any action to edit an **Artifact**, submit arbitration, or pass a **Gate** is disabled in the UI and rejected with `HTTP 403` by the API.
- From the 4 tabs of the **Unified Command Center (`/workspaces`)**, a `PLATFORM_ADMIN` (globally), `BU_DIRECTOR` (across their BU), or `TEAM_LEAD` (across their team and Workspaces) can filter, inspect, and manage **Workflow Runs**, **Sources (`git://`, `jira://`, `confluence://`)**, **Agents/Workflows/Triggers (and overrides)**, and **Teams/Members** in one place, and jump in `< 1 s` into any Run's **Cockpit**.

---

### 4.2 "Human-Led" Posture, Cognitive Ergonomics & Inter-Step Feedback Loops

**Description:** To preserve the intellectual accountability of human experts ("keeping *Think* at the right level") and avoid cognitive anchoring bias, ORCIA enforces **Mandatory Human Anchors** ahead of AI generation, forbids silent arbitrary choices among equivalent options (**Human Arbitration** or explicit autonomous ontological tie-breaking), equips large **Artifact** reviews (**Review Briefing** and **Chunked Validation**), and lets downstream stakeholders challenge and evolve upstream **Artifacts**. Implements `UJ-1`, `UJ-2`, `UJ-3`, `UJ-5`, `UJ-6`, `UJ-11`, `UJ-12`.

**Functional Requirements:**

#### FR-4 : Anti-Anchoring Mandatory Human Anchors (Human-Led Anchors)
A **Workflow** or **Artifact Template** designer can flag critical sections or decisions as `human_authored_required: true` (e.g., *Business intent*, *Risk of inaction*, *Tactical breakdown*, *Architecture principles*, or an autonomous trigger's **Autonomy Contract**) that the AI agent is strictly forbidden from pre-filling. Implements `UJ-1`, `UJ-2`, `UJ-5`, `UJ-11`, `UJ-12`.

**Consequences (testable):**
- Until a **Step**'s `human_authored_required: true` fields (or an autonomous workflow's **Autonomy Contract**) are authored and submitted by an authorized human, the **Executor Agent** cannot generate the full **Artifact** or activate an autonomous trigger.
- If the user asks the agent to fill the field on their behalf, the agent politely declines and switches to Socratic questioning to help the human articulate their own decision.
- **Auditable Provenance** explicitly distinguishes human-authored sections from AI-generated or co-edited sections.

#### FR-5 : Systematic Human Arbitration on Equivalent Options (No Silent Arbitrary Choice) & Autonomous Tie-Break Policy (`tie_break_policy`)
When an **Executor Agent** encounters during a **Step** at least two equivalent technical, functional, or business options not resolved by the **Ontology**, **Knowledge Base**, or **Mandatory Human Anchors**, it is forbidden from making a silent implicit choice: in interactive mode (`INTERACTIVE_COACHING`), it pauses execution and requests **Human Arbitration**; on an autonomous step or under `AUTONOMOUS_CONTRACT`, it applies the `tie_break_policy` declared in the contract (`ONTOLOGY_AXIOM_FIRST`, `DEFER_AND_CONTINUE_WITH_ASSUMPTION`, or `PAUSE_AND_ESCALATE`). Implements `UJ-1`, `UJ-3`, `UJ-4`, `UJ-5`, `UJ-11`, `UJ-12`.

**Consequences (testable):**
- In interactive mode or under `PAUSE_AND_ESCALATE`, the **Workflow Run** transitions to `WAITING_FOR_HUMAN_ARBITRATION`, emits a notification (`FR-2`), and displays a structured matrix of equivalent options (description, pros, cons, SI/FinOps impacts) until human decision.
- Under `ONTOLOGY_AXIOM_FIRST` (`UJ-11`, `UJ-12`), the engine evaluates weighted **Ontology** axioms (`N3_WORKSPACE -> N3_TEAM -> N2 -> N1`): if an axiom resolves the options with confidence score $\ge 0.85$, the agent continues while logging `[AUTONOMOUS_TIE_BREAK: ONTOLOGY_RULE]` and rationale in `step_memlog_jsonb`; otherwise, per contract, it falls back to `DEFER_AND_CONTINUE_WITH_ASSUMPTION` (for `LOW_NON_CRITICAL`) or `WAITING_FOR_HUMAN_ARBITRATION`.
- Every tie-break (human or ontological rule) is recorded in the **Blackboard** and **Auditable Provenance**.

#### FR-6 : Review Briefing and Chunked Validation for Large Artifacts
When an **Artifact** produced by a **Step** exceeds a configurable size threshold `[ASSUMPTION: > 1,500 words or > 3 Template sections]` or enters a **Human Gate**, the system automatically presents a **Review Briefing** and **Chunked Validation** mode in the **Canvas**. Implements `UJ-1`, `UJ-2`, `UJ-4`, `UJ-6`.

**Consequences (testable):**
- The **Review Briefing** mandatorily displays 4 distinct blocks: *1. Executive summary*, *2. Key elements*, *3. Decisions made by the agent*, and *4. Retained assumptions (Assumptions)*.
- **Chunked Validation** segments the **Artifact** by the sections of its **Artifact Template**; the user can approve, comment on, co-edit, or request regeneration of an individual section without regenerating already-approved sections.

#### FR-7 : Inter-Step Challenge & Feedback Loop with Impact Preview (Upstream Challenge, What-If Impact Preview & Rewind Loop)
Any contributor in a downstream **Step** (e.g., Architect at **Step** 2 in `UJ-2`, or Tech Lead at **Step** 3 in `UJ-3`) can raise a formal challenge toward an upstream **Step** (e.g., PM at **Step** 1) when a business rule or specification proves overly complex, inconsistent, or incompatible with the SI or a partner API, with an immediate *What-If* impact graph preview. Implements `UJ-2`, `UJ-3`, `UJ-4`.

**Consequences (testable):**
- The downstream stakeholder selects the relevant upstream rule or **Artifact** section and triggers *Challenge / Request upstream revision*.
- The system computes and displays a **What-If Impact Preview** listing the exact downstream **Steps**, **Blackboard** **Artifact** sections, and **Ontology** axioms that will be invalidated or require replay if the change is accepted, while the agent translates the technical/SI impact into the upstream **Human Profile**'s vocabulary via the **Ontology** and creates a *Human Question/Challenge* notification (`FR-2`).
- Following arbitration (e.g., revising the business rule in the `PRD` or requesting a partner API change while pausing the run), the **Blackboard** creates a new versioned revision of the upstream **Artifact** (`v1.1`) and triggers a targeted **Replay** (`FR-16`) of only the impacted downstream **Steps**.

---

### 4.3 Dynamic Multi-Level Ontology

**Description:** The **Ontology** forms ORCIA's semantic backbone. Structured into 4 inherited strata, it grows through conversations and document analysis with a governed promotion mechanism, acting simultaneously on **Blackboard**/Template typing, translation per **Human Profile**, and **Gate**/RAG enforcement. Implements `UJ-1`, `UJ-2`, `UJ-5`, `UJ-8`.

**Functional Requirements:**

#### FR-8 : 4-Level Ontology Structure (Including Team Tree & Solution Workspace) with Inheritance and Alignment
The system manages a 4-tier hierarchical **Ontology**: *Level 1 (Enterprise Core)* $\rightarrow$ *Level 2 (Domain / BU)* $\rightarrow$ *Level 3 (Level 3A: Hierarchical Team `Parent Team -> Sub-Team` shared across all team solutions $\rightarrow$ Level 3B: `Workspace` specific to a given software solution)* $\rightarrow$ *Level 4 (Ephemeral / Workflow Run)*, inheriting concepts, axioms, and cross-level terminological mappings. Implements `UJ-1`, `UJ-2`, `UJ-5`, `UJ-8`.

**Consequences (testable):**
- A concept defined at *Level 1 (Enterprise)* or at a *Parent Team (`3_TEAM`)* level is automatically inherited by sub-teams, all *Workspaces (software solutions)* of the team, and *Level 4 (Run)*, and can be specialized or mapped to a local synonym (e.g., `"Strategic Asset"` at Level 1 $\leftrightarrow$ `"Tier-1 Microservice"` at IT Level 3) without contradicting parent axioms.
- Level 1–3 **Ontology** definitions are versioned and resolved via the **Federated Catalog** (`db://`, `git://`, `nexus://`).

#### FR-9 : Real-Time Ontological Extraction, Impact Simulation and Governed Promotion
During human conversation or **Knowledge Base** analysis, the system detects new concepts, synonyms, rules, or semantic conflicts, records them immediately at *Level 4 (Run)*, and proposes governed promotion to upper levels after *What-If* impact simulation. Implements `UJ-3`, `UJ-5`.

**Consequences (testable):**
- When an unseen business term or ambiguity is resolved during a **Workflow Run**, the agent creates an entry in the *Run (Level 4)* **Ontology** and displays a promotion proposal card to *Level 3 (`3_WORKSPACE` for the solution or `3_TEAM` for the team)* or *Level 2/1*.
- Before any promotion or edit of a concept/axiom at *Levels 3, 2, or 1*, the system runs an **Ontological Impact Simulation** identifying all **Artifact Templates**, **Federated Catalog** **Workflows**, and active **Workflow Runs** referencing that concept.
- Promotion to *Level 3* is approved by the team lead (`TEAM_LEAD` / Tech Lead / PM); promotion to *Levels 2 and 1* requires a dedicated governance **Human Gate**.

#### FR-10 : Triple Active Execution of the Ontology (Blackboard/Template Typing, Profile Translation, Gate/RAG Enforcement)
During every **Workflow Run**, the engine applies the active **Ontology** across three dimensions: (1) validating typing of **Blackboard** objects and **Artifact Templates**, (2) translating vocabulary by the **Assistant Agent** per **Human Profile**, and (3) expanding RAG queries and checking axioms in **Deterministic Gates** and **Agentic Gates**. Implements `UJ-1`, `UJ-2`, `UJ-6`, `UJ-8`.

**Consequences (testable):**
- If a produced **Artifact** violates an axiom or uses a banned/ambiguous term from the active **Ontology**, the **Deterministic Gate** or **Agentic Gate** reports the exact discrepancy (concept, violated rule, affected line) and blocks transition.

---

### 4.4 Workflow Modeling, Multi-Audience Artifact Templates & `Intention -> Code` Discipline

**Description:** Processes are defined declaratively (**Workflow-as-Code** in MVP) and rely on multi-audience **Artifact Templates** (human view vs agentic view) while enforcing the `Intention -> Code` lifecycle discipline. Implements `UJ-1`, `UJ-2`, `UJ-5`.

**Functional Requirements:**

#### FR-11 : Declarative Workflow-as-Code Definition (YAML/JSON), Criticality, Execution Regime and Assistant-Guided Composition
Designers can define a **Workflow** via a schema-validated declarative YAML/JSON file (mandatorily declaring `criticality: LOW_NON_CRITICAL | STANDARD | HIGH_CRITICAL`, `execution_regime: INTERACTIVE_COACHING | BACKGROUND_FAST_PATH | AUTONOMOUS_CONTRACT`, and `tie_break_policy`), or ask the **Assistant Agent** to conversationally compose and refine a **Workflow-as-Code** manifest by assembling existing **Federated Catalog** building blocks (**Steps**, **Sub-Workflows**, **Executor Agents**, **Skills**, **Knowledge Bases**, **Artifact Templates**, **Mandatory Human Anchors**, **Gates**, and feedback routes) before saving it to the **Workspace** and running it (interactively, in background, or via contract-governed autonomous trigger). Implements `UJ-1`, `UJ-5`, `UJ-9`, `UJ-10`, `UJ-11`, `UJ-12`.

**Consequences (testable):**
- Any invalid YAML/JSON definition (written manually or proposed/modified by the **Assistant Agent**) — missing URI reference, unbounded loop without exit condition, incomplete gate schema, or declaring a `HIGH_CRITICAL` workflow as end-to-end autonomous — is rejected at save time with a detailed error report (line and rule).
- When a user asks the **Assistant Agent** (`UJ-10`) to propose and then modify a **Workflow** (e.g., Documentation vs Codebase audit), the **Assistant Agent** renders the graph preview and updated YAML manifest in the **Canvas**, allowing `DRAFT` / `WORKSPACE` saving and asynchronous background launch.

#### FR-12 : Multi-Audience Artifact Templates (Human vs Agent)
Each **Step** may reference an **Artifact Template** combining a Markdown structure (with Jinja/Mustache variables and mandatory sections for human review and `FR-6` chunking) and/or a formal schema (JSON Schema / YAML Schema typed by the **Ontology** for consumption by downstream **Steps**). Implements `UJ-1`, `UJ-2`, `UJ-5`, `UJ-6`.

**Consequences (testable):**
- The generated **Artifact** exposes the human-readable document view in the **Canvas** while serializing structured data validated against the JSON/YAML Schema into the **Blackboard** for the next **Step**.

#### FR-13 : Enforcing `Intention -> Code` Discipline (Interactive Mode & Governed Auto-Remediation Loop)
In any nominal software engineering **Workflow**, the engine enforces that any source code or infrastructure (`IaC`) modification is preceded by an intent declaration or validated update of the upstream specification/architecture/remediation **Artifact**, followed by a **Gate** checking ongoing alignment between product documentation and codebase. Implements `UJ-1`, `UJ-2`, `UJ-3`, `UJ-5`, `UJ-12`.

**Consequences (testable):**
- Retro-documentation **Workflows** (`Code -> Doc`) are explicitly typed `mode: brownfield_bootstrap` and cannot run continuously on routine commits without human intent validation, preventing code defects from being automatically documented as intended features.
- In autonomous auto-remediation mode (`UJ-12`), no application or infrastructure patch generation may begin without (1) a **Remediation Intent Artifact** validated at root-cause confidence $\ge 0.90$ and linked to the Jira incident ticket (`Jira SPECIFIES/FIXES`), and (2) first writing a failing unit test reproducing the error in **Sandbox** (`Red -> Green`).
- **Traceability (Addendum A2 of 2026-10-28)**: this discipline is carried by the `orcia-pack-sdlc` business pack (`orcia.workflow_policies` plugin, `AD-20`) rather than Core; it activates whenever the pack is installed on any workflow whose steps carry `sdlc.*` `tags` / `policies` (`sdlc.writes_code`, `sdlc.declares_intention`, `sdlc.mode.brownfield_bootstrap`).

---

### 4.5 Orchestration Engine, Blackboard, Sub-Workflows, Version Pinning & Replay

**Description:** The orchestration engine executes **Workflow Runs** under three regimes (*Interactive coaching*, *Fast-Path / Background*, and *Autonomous under Contract*), supports fractal **Sub-Workflow** nesting, routes calls to Cloud or Local LLMs, manages shared state via the **Blackboard**, immutably pins resource versions, and supports partial **Replay**. Implements `UJ-3`, `UJ-5`, `UJ-7`, `UJ-10`, `UJ-11`, `UJ-12`.

**Functional Requirements:**

#### FR-14 : Hybrid Agnostic Multi-LLM Orchestration, Confidence-Threshold Conditional Routing and Filtered Blackboard
The engine orchestrates sequential, parallel, or conditional **Step** execution (including automatic branching on an Agentic Gate confidence predicate `confidence_threshold_gate`, e.g., `root_cause_confidence >= 0.90` in `UJ-12`), abstracts model providers (OpenAI, Anthropic, Google Gemini, Ollama, vLLM), and injects into each **Step**'s context only the subset of **Blackboard** **Artifacts** explicitly declared as inputs to that **Step**. Implements `UJ-1`, `UJ-2`, `UJ-5`, `UJ-10`, `UJ-11`, `UJ-12`.

**Consequences (testable):**
- Switching an **Executor Agent**'s model from a Cloud provider to a local Ollama/vLLM model requires configuration only, without changing **Workflow** code.
- **Step** $N$ never receives in its prompt **Artifacts** from **Steps** $1..N-1$ absent from its declared `inputs` list (FinOps optimization and confidentiality).
- When an autonomous diagnostic **Step** (`UJ-12`) yields a confidence score below the declared threshold (`< 0.90`), the engine automatically branches to `PAUSED_AUTONOMOUS_ESCALATION` without running downstream code-modification steps.

#### FR-15 : Immutable Version Pinning of In-Flight Workflow Runs
Upon starting a **Workflow Run**, the engine freezes in a lock manifest (`run-lock.json`) the exact versions and `SHA-256` cryptographic digests of the **Workflow**, its nested **Sub-Workflows**, **Agents**, **Skills**, **Artifact Templates**, and **Ontology** resolved from `db://`, `git://`, or `nexus://`. Implements `UJ-3`, `UJ-7`, `UJ-9`, `UJ-11`, `UJ-12`.

**Consequences (testable):**
- If a **Workflow Run** stays paused for 10 days on a **Human Gate** or awaiting an external partner (`UJ-3`) while a newer **Workflow** or **Agent** version is published in the meantime, resuming the **Workflow Run** strictly uses the `SHA-256` versions frozen in its `run-lock.json` via the immutable local cache.

#### FR-16 : Targeted Replay from Step $N$ (Time-Travel Execution)
An authorized user can relaunch a **Workflow Run** from a specific **Step** $N$ (including inside a child **Sub-Workflow**, reusing the **Blackboard** state frozen at the end of **Step** $N-1$) following permission resolution (`UJ-7`), an upstream **Artifact** adjustment (`UJ-2`, `UJ-3`), or to test an alternative parameter/model. Implements `UJ-2`, `UJ-3`, `UJ-7`.

**Consequences (testable):**
- During a **Replay** starting from **Step** 3, **Steps** 1 and 2 are not re-executed (0 tokens spent on steps 1 and 2), and the **Blackboard** creates a new execution branch/revision recording the **Replay** origin.

---

### 4.6 Multi-Criteria Gate System, Model Orthogonality, Cross-Step Checks & Anti-Pattern Drift

**Description:** Between two **Steps**, ORCIA chains multiple **Gates** (Deterministic, Agentic, and Human) with active reliability safeguards: **Sandbox** script execution, **Model Orthogonality** (reviewer model $\neq$ executor model), **Cross-Step Invariant Checks** against telephone-game drift, **Pattern Drift** detection, and anti-*Rubber-Stamping* **Adaptive Gate Policy**. Implements `UJ-2`, `UJ-3`, `UJ-6`, `UJ-8`, `UJ-11`, `UJ-12`.

**Functional Requirements:**

#### FR-17 : Deterministic Gates (Sandbox, Template/Ontology Compliance & Pattern Drift Detection)
A **Deterministic Gate** executes in an automated, reproducible manner: (1) validation of **Artifact Template** schema and formal **Ontology** rules, (2) verification scripts, compilers, linters, or test suites inside the **Sandbox**, and (3) static analysis rules detecting **Pattern Drift** (introduction of non-standard patterns or dependencies). Implements `UJ-5`, `UJ-6`, `UJ-12`.

**Consequences (testable):**
- A non-zero exit code (`exit code != 0`) or schema violation immediately blocks transition to the next **Step** or **Human Gate** and returns the structured error report.

#### FR-18 : Agentic Gates with Model Orthogonality, Atomic Fact Verification and Cross-Step Invariant Checks
An **Agentic Gate** mandates an independent **Evaluator Agent** (structured as a DAG of parallel lenses) to audit the produced **Artifact**, decompose and verify its factual claims against **Knowledge Bases** and the **Ontology** (*`fact_verification` Lens*), perform a **Cross-Step Invariant Check** against foundational upstream **Artifacts** (e.g., **Step** 1 `PRD`, **Step** 2 Architecture), and generate the **Review Briefing** (`FR-6`). Implements `UJ-2`, `UJ-3`, `UJ-6`, `UJ-10`, `UJ-11`, `UJ-12`.

**Consequences (testable):**
- **Enforcing Model Orthogonality**: the engine verifies by configuration that the **Evaluator Agent** uses a different model/provider than the **Executor Agent** (or raises a configuration error if `enforce_distinct_evaluator_model: true` is violated) and never passes the **Executor Agent**'s internal reasoning history (*Chain-of-Thought* / scratchpad) to it.
- **Atomic Fact Verification (`fact_verification`)**: the lens decomposes the **Artifact** into individual claims, checks each against the **Ontology** and pinned sources with a confidence score (`0..1`), and flags or blocks any unsupported claim below the configured threshold.
- **Cross-Step Invariant Check**: even if **Step** 4 code matches the **Step** 3 Story, the **Agentic Gate** blocks or alerts if it contradicts a requirement or business rule in the `PRD` approved at **Step** 1.

#### FR-19 : Human Gates with Adaptive Policy and Anti-Rubber-Stamping Safeguard
Every **Human Gate** is configured with an **Adaptive Gate Policy** (`mandatory_full`, `risk_or_exception_based`, or `sampling` at $X\%$) and includes a safeguard against blind approval (*Rubber-Stamping*). Implements `UJ-4`, `UJ-6`, `UJ-8`.

**Consequences (testable):**
- Under `risk_or_exception_based`, the **Human Gate** auto-passes if and only if preceding **Deterministic Gate** and **Agentic Gate** checks return a risk score below threshold (`>= 0.85` in assisted mode, `>= 0.90` under autonomous contract) with 0 **Pattern Drift** anomalies; otherwise it blocks and notifies the authorized **Human Profile**.
- If a human reviewer clicks *Approve* on a large **Artifact** in under a configurable minimum time `[ASSUMPTION: < 15 seconds]` without inspecting the **Review Briefing** or chunked sections, the UI asks for active confirmation (*"Confirm you have reviewed the X retained assumptions?"*) and increments the *Rubber-Stamping* counter-metric (`SM-C1`).

---

### 4.7 Federated Catalog (`db://`, `git://`, `nexus://`, `confluence://`, `jira://`), Team Hierarchy, Multi-Source Workspaces & Permission Broker

**Description:** ORCIA faithfully models complex organizations by decoupling the **hierarchical team tree** (`Enterprise -> BU -> Tribe/Parent Team -> Sub-Team`) from **software solution Workspaces** (allowing one team to maintain multiple isolated software solutions, and **each Workspace to aggregate multiple `git://` repositories, multiple `jira://` projects, and multiple `confluence://` spaces** dedicated to that solution), federates resources on the fly without duplication across 4 declarative override layers (`Base -> Team -> Workspace -> User`), enforces 5 split permissions, and assists users via the **Permission Broker**. Implements `UJ-1` to `UJ-12`.

**Functional Requirements:**

#### FR-20 : On-the-Fly Federated Catalog Resolution (`db://`, `git://`, `nexus://`, `confluence://`, `jira://`), 4-Level Overrides (`Base → Team → Workspace → User`) and Local `SHA-256` Cache
The **Federated Catalog** stores only metadata, RBAC/ABAC governance, and versioned URIs of resources (**Workflows**, **Agents**, **Skills**, **Artifact Templates**, **Ontologies**, **Knowledge Bases**), resolves their content on the fly from ORCIA's DB (`db://`), Git repositories (`git://`), Nexus/Artifactory registries (`nexus://` `.tar.gz`/`.zip`/OCI bundles), **Confluence spaces (`confluence://<space_key>/<page_id>@v<N>`)**, or **Jira projects/issues (`jira://<project_key>/<issue_key>`)** into a local content-addressable cache (`SHA-256`), and applies a **4-level** declarative override resolution: **`1. Base Definition (Catalog) → 2. Team Standards (hierarchical `TEAM`) → 3. Solution Configuration (`WORKSPACE`) → 4. `USER` Preferences`**. Implements `UJ-1`, `UJ-3`, `UJ-5`, `UJ-7`, `UJ-9`, `UJ-10`, `UJ-11`, `UJ-12`.

**Consequences (testable):**
- When executing a **Step** referencing `nexus://.../security-skill@2.1.0.tar.gz`, one or more `confluence://...` pages, or `jira://...` issues/filters, the engine checks whether the `SHA-256` hash (or exact source revision) is present in the local cache; if not, it downloads the content, verifies cryptographic integrity, extracts it into the immutable cache, and executes it.
- A team working on 3 software solutions defines shared standards once at **`2. TEAM`** (automatically inherited by sub-teams and all 3 Workspaces), then overrides at **`3. WORKSPACE`** the list of `git://` repositories (`1..N`), `jira://` projects (`1..N`), and `confluence://` spaces (`1..N`) dedicated to each solution (qualified by logical alias/role, e.g., `git:backend`, `git:frontend`, `jira:product`, `jira:secops`, `confluence:specs`, `confluence:architecture`).

#### FR-21 : Hybrid Authentication (OIDC SSO & Local), Team Hierarchy (`OrgUnit`) Decoupled from Multi-Source Solution Spaces (`Workspaces`), `TEAM_LEAD` Role and 5 Split Catalog Permissions
The system authenticates users via a dual-mode hybrid model (**Enterprise SSO `OIDC / OAuth 2.1`** AND **standalone Local Auth `Email + Argon2id + optional TOTP MFA`** with signed invite links, using `15 min` JWT sessions + Redis-revocable `HttpOnly` Refresh Tokens), and structures the organization along three composable axes:
1. **Hierarchical Tree of Organizational Units & Teams (`org_units` at $N$ levels: `Enterprise -> BU -> Department/Tribe/Parent Team -> Sub-Team/Squad`)** holding members, their **Team Lead (`TEAM_LEAD`)**, `TEAM` standards, and shared assets;
2. **Cross-functional Groups / Business Roles** (e.g., Architects Guild, SecOps);
3. **Solution Spaces (`Workspaces`)**: operational containers each representing **a software solution or product** able to aggregate **multiple dedicated `git://` repositories** (e.g., backend API, web frontend, OpenAPI contracts, IaC), **multiple dedicated `jira://` projects/boards** (e.g., product backlog, security/ops project), and **multiple dedicated `confluence://` spaces/trees** (e.g., functional specs, architecture ADRs, runbooks), as well as `db://` schemas, `ARCHITECTURE-SPINE.md`, **Workflow Runs**, and **Artifacts**, where **a single Team can own and work across multiple Workspaces** and invite a partner team to one Workspace without exposing its other Workspaces.
On each **Federated Catalog** resource, the system separates 5 permissions (`DISCOVER`, `EXECUTE`, `READ_SOURCE`, `EDIT`, `ADMIN`) across a hierarchical publication lifecycle (`DRAFT` $\rightarrow$ `SHARED_WORKSPACE` $\rightarrow$ `SHARED_TEAM` $\rightarrow$ `SHARED_BU` $\rightarrow$ `PENDING_APPROVAL` $\rightarrow$ `PUBLISHED_ORG`). Implements `UJ-4`, `UJ-5`, `UJ-8`, `UJ-9`.

**Consequences (testable):**
- **Solution (`Workspace`) Isolation & Upward Hierarchical Supervision (*Roll-up*)**: All dedicated sources (`N x git://`, `N x jira://`, `N x confluence://`), artifacts, and *Blackboard* of `Workspace A` (e.g., *Payment Solution*) are strictly isolated from `Workspace B` (e.g., *Loyalty Solution*) of the same team; the lead of a **Parent Team / Tribe / BU** receives by upward inheritance **Read-Only (`READ_ONLY_OBSERVER`)** visibility and FinOps consolidation over child sub-teams' Workspaces (unless a Workspace is marked `CONFIDENTIAL_RESTRICTED`).
- **Downward Catalog Inheritance**: An **Agent**, **Skill**, or **Workflow** published as `SHARED_TEAM` or `SHARED_BU` by a parent team is automatically discoverable (`DISCOVER`) and executable (`EXECUTE`) by all its child sub-teams and across all Workspaces of the team; if published without `READ_SOURCE`, any attempt to view its system prompt or source scripts returns `HTTP 403`.
- A **Team Lead (`TEAM_LEAD`)** can autonomously create sub-teams, create and configure multiple **Workspaces** (software solutions) for their team, attach as many `git://` repositories, `jira://` projects, and `confluence://` spaces to each Workspace as needed, invite members while assigning their **Human Profile** and execution roles, and temporarily delegate **Gate** approvals during absence.

#### FR-22 : Execution Permission Model (Passthrough / Least-Privilege Service Principal) and Jira-Connected AI Permission Broker
During a **Workflow Run**, every access to a resource, **Knowledge Base** (including page restrictions across every Confluence space and project/transition rights across every Jira project in the Workspace), or **Skill**/**MCP** executes by default under the triggering user's permissions (*Passthrough* via `3LO` OAuth 2.0 binding or `AES-256-GCM`-encrypted `PAT` token in the user identity vault), or — for autonomous triggers via Webhook, Log Sink, or Cron (`UJ-11`, `UJ-12`) — via a **Workspace-dedicated Service Principal** (`sp:<workspace_id>:<slug>`) configured **read-only by default** (with any external write kept as a **Staged Action** or restricted to an allowlist of reversible non-destructive actions after an Agentic Gate $\ge 0.90$); upon access denial, the **Permission Broker** queries the enterprise access-procedure **Knowledge Base** and guides the human (with pre-filled **Jira** access-request ticket creation). Implements `UJ-7`, `UJ-11`, `UJ-12`.

**Consequences (testable):**
- On authorization errors (`HTTP 401/403`, including when an agent attempts a read or transition on one of the Workspace's Git repos, Confluence spaces, or Jira projects for which the user or Service Principal lacks permission), the **Permission Broker** returns in chat and notification: (1) the exact source (`git://`, `confluence://`, or `jira://`) and missing role, (2) the procedure or pre-filled link to create an access ticket in **Jira**, and (3) the identified approver, while pausing the **Step** ready for **Replay** (`FR-16`).

---

### 4.8 Knowledge Bases (Multi-Source Tripartite Graph Confluence ↔ Jira ↔ Git), Governed Jira Actions, Skills, Bidirectional MCP & Sandbox

**Description:** Agents and **Steps** rely on **Knowledge Bases** pre-indexed with differentiated pipelines at each **Workspace** scale (federating its **multiple `confluence://` spaces** and **multiple `jira://` projects** via *Parent-Child* chunking, and its **multiple `git://` repos** via *AST + Code Graph* syntactic chunking, all linked inside a **Multi-Source Tripartite Graph `Confluence (1..N) ↔ Jira (1..N) ↔ Git (1..N)`**), query and drive **Jira** workflows (real-time multi-project JQL queries, Gate-staged ticket creation/updates/transitions routed to the target Jira project + bidirectional Webhooks), run **Skills** in an isolated **Sandbox**, and operate via **bidirectional MCP**. Implements `UJ-1` to `UJ-12`.

**Functional Requirements:**

#### FR-23 : Differentiated Multi-Source Indexing (N × Confluence/Doc & N × Jira Projects in Parent-Child, N × Code Repos AST+Graph, DB Schema), Unified Tripartite Graph (`Confluence ↔ Jira ↔ Git`), `data-freshness` Check and Staleness Alert
The system indexes incrementally (by `SHA-256` delta on each Git repo, `page_version` on each Confluence space, or `jira:issue_updated` webhook on each Jira project attached to the Workspace) across 3 tailored pipelines: (1) documentary **Knowledge Bases** and structuring tickets (**multiple Confluence spaces `confluence://`** filtered by space/labels and **multiple Jira projects `jira://`** filtered by JQL across Epics, Stories, Bugs, and Post-mortems, plus Markdown, PDF, OpenAPI) in hierarchical *Parent-Child* chunking (`256-512` indexed tokens with contextual header $\rightarrow$ `1024-2048` injected tokens), (2) the Workspace's **multiple Codebases (`git://`)** in syntactic AST symbol chunking (`150-800` tokens) paired with a cross-repo *Code Knowledge Graph* (`CALLS`, `IMPORTS`, `TESTED_BY`), and (3) strictly the **DDL schema** (0 transactional rows) for `db://`, all normalized as `halfvec(1024)` vectors and connected inside a Workspace-scoped **Multi-Source Tripartite Graph `Confluence (DOCUMENTS) ↔ Jira (SPECIFIES / FIXES) ↔ Git (IMPLEMENTS_ISSUE)`**. It further exposes the `data-freshness` block and raises a **Knowledge Staleness Alert (`STALE_WARNING`)** whenever a Confluence/doc page exceeds its `freshness_ttl_days` or is contradicted by a newer Jira ticket or one of the Workspace's code repositories (`UJ-3`, `UJ-10`). Implements `UJ-1`, `UJ-2`, `UJ-3`, `UJ-5`, `UJ-10`, `UJ-11`, `UJ-12`.

**Consequences (testable):**
- Enrolling multiple **Confluence** spaces, multiple **Jira** projects, and multiple **Git** repositories into a single **Workspace** via `init-datasource` qualifies each source with a logical alias/role, enforces source-by-source *Passthrough* read restrictions, and automatically extracts cross-links across all Confluence spaces, all ticket keys from different Jira projects (`PAY-123`, `SEC-45`), and commits/PRs across the Workspace's Git repositories.
- During a `UJ-10` audit (single-repo or multi-repo within the Workspace), if repository code differs from a Confluence page yet matches a change approved in a newer linked Jira ticket, the agent classifies the divergence as `[DOC_OBSOLETE_SUSPECTED]` citing the justifying Jira ticket.
- When a **Knowledge Staleness Alert** triggers (`UJ-3`, `UJ-10`), the document is marked `STALE_WARNING`, dependent active **Workflow Runs** are flagged for arbitration (`FR-7`), and updating it enables targeted **Replay** (`FR-16`).

#### FR-24 : Governed Jira Workflow Actions & Transitions (Multi-Project), Skill Execution (Isolated Sandbox) and Bidirectional MCP Protocol (IDE Client & Server)
A **Step** or **Gate** can: (1) query all **Jira** projects attached to the Workspace in real time via JQL, prepare drafts (*Staged Action* subject to **Gates** targeting the proper Jira project by alias/component or the Workspace default project) and execute ticket creation (`create_issue`), updates/comments (`update_issue`, `add_comment` with **Auditable Provenance** link), and **Jira** workflow transitions (`transition_issue` after checking legal transitions `GET /transitions` on the target project), while receiving **Jira** Webhooks (`jira:issue_updated`) from all linked projects to trigger a new contract-governed autonomous **Workflow Run** or wake a paused **Workflow Run** (`UJ-3`, `UJ-12`); (2) invoke **Skills** (Markdown+Scripts bundles, *MCP Client*, or scripts in isolated **Sandbox**); and (3) expose **ORCIA's governed MCP Server (`/api/v1/mcp`)** to external IDEs (VS Code, Cursor, Claude Code, Antigravity) in *Passthrough* mode. Implements `UJ-1`, `UJ-2`, `UJ-3`, `UJ-5`, `UJ-6`, `UJ-7`, `UJ-10`, `UJ-12`.

**Consequences (testable):**
- Any **Jira** ticket creation, edit, or state transition proposed by an executor agent explicitly specifies the target Jira `project_key` among the Workspace's attached projects, is prepared as *Staged* in the step draft (`Chunked Validation` `FR-6`), and is applied in Jira only after approval of the associated **Gate** (`AD-11`).
- When an external **Jira** ticket blocking a suspended **Workflow Run** (`UJ-3`) moves to resolved status (`Done`), the Jira Webhook notifies ORCIA in `< 500 ms` (SSE) and prompts the user to trigger **Replay** (`FR-16`).
- Running a script in **Sandbox** is subject to strict CPU, memory, `timeout` (`< 5s`), and network-isolation limits, and every call to the **MCP Server (`/api/v1/mcp`)** enforces *Passthrough* mode, the **Permission Broker**, and the ban on writing `human_authored_required: true` sections.

---

### 4.9 Auditable Provenance, Observability, Complete FinOps (Setup + Run), Autonomous Execution under Contract, Sub-Workflows & Human Reversibility

**Description:** Rather than chasing illusory word-for-word idempotence on probabilistic LLMs, ORCIA guarantees structural invariance and 100% **Auditable Provenance**, supports contract-governed autonomous steps and workflows (triggered by Human, Webhook, Log Sink, or Cron) and fractal **Sub-Workflow** nesting, while giving leadership complete FinOps steering (Setup + Run vs TTM) and metrics for sustained human mastery (**Human Reversibility**). Implements `UJ-7`, `UJ-8`, `UJ-11`, `UJ-12`.

**Functional Requirements:**

#### FR-25 : Complete Auditable Provenance per Step and per Gate
For every **Step** and **Gate** of a **Workflow Run**, the system immutably records: URIs and `SHA-256` hashes of federated resources, LLM provider/model and hyperparameters, exact assembled prompt, injected **Knowledge Base** chunks, **MCP**/**Skill**/**Jira** calls and mutations, duration, tokens/costs, and the identity plus review duration of human reviewers (or **Autonomy Contract** signature and trigger ID for an autonomous run). Implements `UJ-6`, `UJ-7`, `UJ-8`, `UJ-11`, `UJ-12`.

**Consequences (testable):**
- Any authorized auditor can inspect or export in JSON/Markdown the full provenance trace of a **Workflow Run** and verify that no step used an unpinned resource.

#### FR-26 : Complete FinOps Accounting (Setup Cost + Run Cost vs TTM) and Budget Guardrails
The system accounts in real time for LLM inference tokens and costs as well as setup time and human contribution time per **Step**, per **Workflow Run** (rolling up child **Sub-Workflow** costs onto the root Run), per **Workflow**, per **Autonomous Trigger**, and per Team/BU, and enforces budget caps and infinite-loop circuit breakers. Implements `UJ-8`, `UJ-11`, `UJ-12`.

**Consequences (testable):**
- If a **Workflow Run** exceeds its cost cap (`max_cost_per_run`) or maximum retry loop count between two **Steps**/Gates (`max_step_retries`), or if an autonomous trigger exceeds its rolling budget (`max_daily_cost_usd` / `max_runs_per_hour`), the engine immediately pauses execution (`PAUSED_BUDGET_EXCEEDED` or `CIRCUIT_OPEN`) and alerts the owner.
- The FinOps dashboard compares full cost (amortized Setup + Run tokens + human time) against TTM gain relative to the process's declared baseline.

#### FR-27 : Cognitive Impact Indicators, Anti-Rubber-Stamping and Human Reversibility Index
The system computes and exposes per **Workflow** and per Team/BU indicators of human governance, contract autonomy, and technical mastery: (1) *Active Framing Time (`Human-Led Anchors` + `Autonomy Contracts` + `Arbitrations`) vs Pure Review Time* ratio, (2) *Rubber-Stamping* rate at **Human Gates**, (3) **Pattern Drift** / **Human Reversibility** index, and (4) dedicated autonomous run metrics (`SM-A1..A3`: net autonomy vs escalation rate, *post-hoc* audit compliance, and ROI per trigger). Implements `UJ-6`, `UJ-8`, `UJ-11`, `UJ-12`.

**Consequences (testable):**
- When a **Workflow** exhibits a **Human Gate** approval rate above `98%` with median review time below the minimum threshold or 0 edits/comments over a given period, the system emits a governance alert recommending either switching the **Gate** to `risk_or_exception_based` / `sampling` policy or strengthening **Mandatory Human Anchors**.

#### FR-28 : System Initialization Workflows, Self-Service Team & Multi-Source Multi-Workspace Onboarding by Team Lead (`TEAM_LEAD`) and Governed Self-Bootstrapping (`orcia://system/bootstrap/*`)
The system natively ships 6 initialization **System Workflows** guided by the **Assistant Agent** and enforced by blocking **Deterministic Gates**: (1) `init-organization` (OIDC SSO / Local Auth + RBAC, testing at least 2 orthogonal LLM model families, seeding Level-1 **Ontology** and core catalog), (2) `init-workspace` (self-serviceable by a **Team Lead (`TEAM_LEAD`)** to structure their team/sub-teams, invite members while pre-assigning their **Human Profile** and execution roles, define the standard `TEAM` override and `3_TEAM` **Ontology**, then create one or more **Workspaces (software solutions)** attached to the team with their `WORKSPACE` override and `3_WORKSPACE` **Ontology**), (3) `init-datasource` (enrollment by an Admin or **Team Lead** into a **Workspace** or `SHARED_TEAM` scope of **multiple `git://` repositories, multiple `jira://` projects, multiple `confluence://` spaces**, `db://` schemas, and `nexus://` registries dedicated to the solution, with logical aliases and CQL/JQL governance filters), (4) `init-existing-project` (scanning a Workspace's existing repositories toward its anti-**Pattern Drift** reference architecture contract `ARCHITECTURE-SPINE.md`), (5) `init-skill` (**Sandbox** `< 5s` certification), and (6) `init-user` (automatically triggered on each invited member's first login to confirm the **Human Profile** pre-assigned by their Team Lead and bind their **Jira**, **Confluence**, and **Git** accounts in *Passthrough* mode). Implements `UJ-1` to `UJ-12`.

**Consequences (testable):**
- No organization may enable **Agentic Gates** until `init-organization` has verified availability of at least two distinct model families.
- A **Team Lead (`TEAM_LEAD`)** can complete self-service onboarding for their team, create multiple **Workspaces** matching their team's software solutions, connect on each Workspace **as many dedicated `git://` repos, `jira://` projects, and `confluence://` spaces as the solution comprises** via `init-datasource`, and invite members (`init-user` on first login) without requiring Platform Administrator intervention.
- No federated data source or **Knowledge Base** (including any **Confluence** space or **Jira** project attached to the Workspace) may be published to the **Federated Catalog** via `init-datasource` until its **Permission Broker** procedure sheet (signed as a **Mandatory Human Anchor**) and freshness policy (`freshness_ttl_days`) are valid.

#### FR-29 : Autonomous Execution under Contract, Idempotent Event Triggers (Webhooks, Log Sinks, Cron), Closed-Loop Post-Action Verification & Post-Hoc Audit
The system supports running autonomous **Steps** within a governed workflow (*Form A*) as well as **Autonomous Workflows / Agents under Contract** (*Form B*, restricted to `LOW_NON_CRITICAL` and `STANDARD` criticalities, strictly forbidden end-to-end on `HIGH_CRITICAL`) triggered via 3 modes stored in `workflow_triggers`: (1) *Fire-and-Forget* human launch, (2) **Inbound Webhook** (`jira://`, `git://`, `confluence://`, generic, or log-sink alert `LOG_SINK_ALERT`), and (3) **Cron** schedule; every trigger guarantees strict idempotent deduplication, enforces a *Self-Trigger Guard*, supports a **Closed-Loop Post-Action Verification (`POST_ACTION_VERIFICATION`)** step with **Auto-Rollback** (`UJ-12`), exposes an emergency **Kill-Switch**, and subjects `10 to 20%` of successful autonomous runs to a *post-hoc* human audit review. Implements `UJ-11`, `UJ-12`.

**Consequences (testable):**
- No `workflow_trigger` can transition to `ACTIVE` without an **Autonomy Contract** signed by an authorized human (`human_anchor_signatures`) defining `max_cost_per_run_usd`, `max_daily_cost_usd`, `max_runs_per_hour`, `tie_break_policy`, and the associated `ServicePrincipal`.
- During a burst of identical events in the log sink (`UJ-12`) or Dramatiq worker retries, the `UNIQUE (trigger_id, trigger_idempotency_key)` constraint (keyed on `error_fingerprint_sha256` and a cooldown window) ensures only a single **Workflow Run** is created.
- In an auto-remediation loop (`UJ-12`), if the final `POST_ACTION_VERIFICATION` step detects persistence of the error line in the log sink after production rollout, it automatically triggers Rollback, trips the Trigger circuit breaker (`CIRCUIT_OPEN`), and alerts the team in `< 500 ms` via SSE.

#### FR-30 : Fractal Workflow Nesting (`Sub-Workflows` & `Workflow-as-Agent`)
Any **Workflow** in the **Federated Catalog** can be exposed as a composable **Agent** or invoked by a `SUB_WORKFLOW` step inside a parent workflow up to maximum depth `nesting_depth <= 3`, with recursive locking in the parent `run-lock.json`, lexical isolation of the child **Blackboard**, sharing of the root Run budget envelope (`root_run_id`), and support for targeted intra-sub-workflow **Replay**. Implements `UJ-11`, `UJ-12`.

**Consequences (testable):**
- Any sub-workflow declaration exceeding `nesting_depth > 3` or introducing a call cycle (`A -> B -> A`) is statically rejected at registration and instantiation time.
- A child sub-workflow's **Blackboard** receives only the `inputs` explicitly passed by the parent step and publishes into the parent **Blackboard** only its declared `outputs` once in `COMMITTED` status.

---

### 4.10 Administration Portal, Governed Assistant, Business Spaces, MCP/A2A Exposure & Agents (v2.0 Regularization — Epics 8 to 12 and Continuous Evolution)

**Description:** This section regularizes capabilities delivered after PRD v1.0 (Epics 8 to 12 and ad-hoc evolutions). Each FR maps to its concrete capabilities in `docs/product/capabilities.yaml` (`CAP-xxx`); the registry is the source of truth for status and surfaces (route, API, component, migration).

**Functional Requirements:**

#### FR-31 : Enterprise Governance & Settings (6-Verb RBAC/ABAC Permissions, AI Models and Routing, Connectors & Secrets, Packs, Wizards)
An authorized administrator configures from **⚙️ Configuration** permissions (`DISCOVER`, `EXECUTE`, `READ_SOURCE`, `EDIT`, `ADMIN` + ABAC conditions), AI models (multi-provider, automatic tier routing, connection test), connectors and their secrets, the business packs registry, and durable onboarding journeys (wizards). Capabilities: `CAP-050` to `CAP-058`, `CAP-190`. Implements `UJ-13`, `UJ-14`, `UJ-15`, `UJ-19`.

**Consequences (testable):**
- A sensitive object marked `hidden_when_unauthorized` appears neither in lists, nor in search, nor as a lock card for an unauthorized user.
- Any AI model endpoint URL targeting a Cloud link-local metadata address is rejected (SSRF guard); a secret is never returned in plaintext by the API.
- Only one business pack may be active at a time per scope; state survives URL reload.

#### FR-32 : Ergonomic Shell, ⌘K Search, Day-0 Progressive Onboarding, Contextual Help & Activity Log
The portal provides a 4-zone shell (8 fixed entries), 2-speed contextual federated `⌘K` search, Day-0 progressive onboarding, jargon-free hybrid contextual help (`ⓘ`), and an activity log filterable by author, period, and scope. Capabilities: `CAP-060` to `CAP-069`. Implements `UJ-8`, `UJ-13`, `UJ-14`, `UJ-16`, `UJ-20`.

**Consequences (testable):**
- Every modal dialog closes via `Escape` and provides a cancel escape hatch.
- The activity log displays only events within the active observation scope; its immutable provenance backing (`audit_ledger`) belongs to `FR-25` (Epic 6).
- Zero mock data is shown outside test mode.

#### FR-33 : Governed My Assistant (4-Level Customization, 3 Speeds, Deterministic Citations, Folders & Collaborative Threads)
Users converse with the assistant over a real stream (SSE) choosing a speed (target `TTFT < 1.2 s` on fast path), with thinking separated from content, verified citations `[S1]`/`[G1]`/`[O1]`, shareable thematic folders, saved conversations, and launching processes from a folder. Capabilities: `CAP-070` to `CAP-076`, `CAP-160`, `CAP-190`. Implements `UJ-1`, `UJ-10`, `UJ-15`, `UJ-17`.

**Consequences (testable):**
- A citation whose source cannot be resolved is filtered out before rendering.
- Markdown content (line breaks, code indentation) renders intact; no fake streaming by slicing a complete response.
- Folders, notes, and settings persist across page reload.

#### FR-34 : My Spaces — Business Space Governance (DNA, Glossary, Artifact Routing)
A space lead manages across 5 sub-tabs the `DIRECTIVE ➔ STANDARD ➔ MECHANISM` causal chain, glossary lifecycle (`✨ To validate` rules), 4-level artifact location cascade, team and billing linkage, and private spaces. Capabilities: `CAP-067`, `CAP-080`, `CAP-081`, `CAP-084`, `CAP-150`, `CAP-180`, `CAP-203`. Implements `UJ-5`, `UJ-9`, `UJ-14`, `UJ-18`, `UJ-19`.

**Consequences (testable):**
- An extracted term stays `To validate` until approved by an authorized human; it does not feed the ontology beforehand.
- Attaching a space to a team is reflected in the context selector and billing.

#### FR-35 : Governed MCP/A2A Exposure, Test Bench & orcia-pack-builder Workshop
An administrator registers MCP services and remote agents (A2A), live-tests them without polluting production runs, and builds business packs via the `orcia-pack-builder` workshop (processes 1 to 5, including `generate-and-attach` and `validate_help`). Capabilities: `CAP-082`, `CAP-083`, `CAP-084`, `CAP-140`, `CAP-150`, `CAP-180`. Implements `UJ-9`, `UJ-10`, `UJ-18`, `UJ-19`.

**Consequences (testable):**
- A Test Bench trial is never attached to any production run.
- A generated pack can only be activated after validation of its contextual help (`validate_help`).

#### FR-36 : Agent and Skill Management
Users create, view, run, and delete agents and skills from **My Agents**, with per-pack visibility and assistant bridge; skills run in sandbox (`FR-24`). Capabilities: `CAP-090` to `CAP-092`, `CAP-140`, `CAP-160`. Implements `UJ-9`, `UJ-10`, `UJ-17`, `UJ-19`.

**Consequences (testable):**
- An agent or skill unauthorized for the user cannot be executed (`403` refusal with Permission Broker procedure).
- Every user action on an agent displays explicit feedback (success or error), never a silent failure.

#### FR-37 : Bilingual FR/EN Internationalization & Localized RFC 9457 Problem Envelopes
The web portal, canonical screen headers, contextual help panels, Day-0/login flows, and backend API problem responses (`application/problem+json`) operate natively in French (`FR`) and English (`EN`), persisting each user's chosen locale across cold `F5` reload. Capabilities: `CAP-230`. Implements `UJ-13`, `UJ-16`, `UJ-20`.

**Consequences (testable):**
- Switching UI locale in user settings persists in `user_preferences` across cold `F5` reload with zero flash and updates primary headers, shell navigation, and contextual help cleanly.
- Backend API error responses emit localized RFC 9457 problem envelopes (`title`/`detail`) honoring the active locale, and client error banners (including `⌘K` network errors) display localized messages with zero forbidden emoji clutter.

#### FR-38 : Declarative APM Pack Composer, Publish, Signed .zip Roundtrip, Slot Binding, @/# Autocomplete & 409 Unlink Guard
Platform engineers and space leads compose declarative APM packs, publish versioned bundles, export/import signed `.zip` archives with secret scrubbing and qualified namespacing, bind workspace capability slots, autocomplete pack entities via `@`/`#` in **My Assistant**, and enforce `409` unlink guards against breaking active pack memberships. Capabilities: `CAP-310`. Implements `UJ-19`, `UJ-21`.

**Consequences (testable):**
- Exporting a published pack produces a signed `.zip` archive that imports into a fresh Space without name collisions and preserves qualified entities, slot bindings, and `@`/`#` autocomplete across cold `F5` reload.
- Cross-Space pack activation is rejected by API validation and PostgreSQL trigger, and deleting/unlinking an entity referenced by a pack returns `HTTP 409`.

#### FR-39 : Native GitHub Connector, Ed25519 SSH Deploy Keys & Guided Git Sources Onboarding
Platform administrators configure a native `GITHUB` enterprise connector with server-generated Ed25519 SSH deploy keys (public-key-only display, write-only encrypted private key) and SSRF-guarded repository probes, feeding guided Git repository onboarding inside **My Spaces › Sources**. Capabilities: `CAP-320`. Implements `UJ-15`, `UJ-18`.

**Consequences (testable):**
- Private SSH key material and plaintext secrets are never exposed in API responses, DOM, or logs; only the public key and fingerprint are displayed.
- Repository probe requests reject SSRF/metadata targets, and attached Git sources persist across cold `F5` reload.

#### FR-40 : Source Code RAG Indexing (Doc + AST, RRF), POLLING_24H Sweep, Workspace URI Authorization & Governed CodeGraph Sidecar
Spaces index Git repositories for Source Code RAG (document + AST chunks combined via RRF ranking), maintain freshness via `POLLING_24H` sweeps and webhook deliveries, enforce strict workspace URI authorization on every read/retrieval path, and expose governed CodeGraph sidecar tools to **My Assistant** with verified `[S1]`/`[G1]` citations. Capabilities: `CAP-330`. Implements `UJ-17`, `UJ-18`.

**Consequences (testable):**
- Cross-workspace URI access attempts are rejected (`HTTP 403`) with zero snippet or chunk leakage.
- Incremental doc + AST indexing and `POLLING_24H` pruning keep `kb_documents`, `kb_chunks`, and `code_graph_edges` synchronized with repository HEAD while surfacing verified `[S1]`/`[G1]` citations in governed Assistant tool calls.

---

## 5. Non-Goals (Explicit)

To protect team focus on ORCIA's distinctive value, here is what the product **does not do** in v1 (MVP):
- **No pursuit of word-for-word textual LLM idempotence**: ORCIA does not try to force two LLM executions to emit the exact same character string; instead it guarantees **Structural and Ontological Invariance** (via **Artifact Templates**, **Ontology**, and **Deterministic Gates**) and full **Auditable Provenance**.
- **No continuous automatic `Code -> Doc` generation in production**: ORCIA never uses newly AI-generated code as the sole source of truth to overwrite product documentation without upstream intent validation (preventing defects from becoming documented features).
- **No training or fine-tuning of proprietary LLM weights**: ORCIA orchestrates and routes existing models (Cloud or Local via Ollama/vLLM) enriched by the **Ontology** and RAG, and is not an MLOps model-weight training platform.
- **No replacement of enterprise ALM tools / Git forges / Registries**: ORCIA integrates, federates, and orchestrates `git://`, `nexus://`, `confluence://`, and `jira://`, but does not aim to replace GitLab/GitHub, Sonatype Nexus, or Atlassian Jira/Confluence for native hosting of tickets, wikis, source code, or binaries.
- **No black-box autonomous execution outside an Autonomy Contract or on `HIGH_CRITICAL` processes**: No autonomous agent or workflow may execute without a previously signed **Autonomy Contract** as a **Mandatory Human Anchor**, `run-lock.json` pinning, **Deterministic and Orthogonal Agentic Gates**, FinOps circuit breakers, and immediate **Kill-Switch**; processes classified `HIGH_CRITICAL` forbid end-to-end autonomy and always require a **Human Gate** (`mandatory_full`).

---

## 6. MVP Scope

### 6.1 In Scope (Release 1 — MVP & IT Engineering Pilot)

- **Default "Chat-First + Canvas" Web Interface** with **Human Profile**-adaptive **Assistant Agent** (`FR-1`), individual/team **Notification Center** with *Claim* and real-time presence lock (`FR-2`), and multi-run tracking *Read-Only vs Contributor vs Autonomous under Contract* (`FR-3`).
- **"Human-Led" Posture & Cognitive Ergonomics**: **Mandatory Human Anchors** (`FR-4`), **Human Arbitration** on equivalent options and autonomous ontological tie-break policy (`FR-5`), **Review Briefing** and **Chunked Validation** (`FR-6`), and **Inter-Step Challenge / Feedback Loop with *What-If* Impact Preview** (`FR-7`).
- **Dynamic Multi-Level Ontology**: 4 strata (`Enterprise -> BU -> Team -> Run`), real-time extraction + impact simulation + governed promotion, and all 3 active roles (`FR-8`, `FR-9`, `FR-10`).
- **Declarative Design, Assisted Composition, Sub-Workflows & Templates**: YAML/JSON **Workflow-as-Code** and conversational workflow assembly/tuning by the **Assistant Agent** (`FR-11`, `UJ-10`), **fractal Sub-Workflow nesting (`<= 3`)** (`FR-30`), multi-audience Markdown/JSON Schema **Artifact Templates** (`FR-12`), and `Intention -> Code` discipline (`FR-13`).
- **Hybrid Orchestration Engine, Background Execution & Contract Autonomy**: Agnostic multi-LLM (OpenAI, Anthropic, Gemini, Ollama/vLLM), filtered **Blackboard** (`FR-14`), tri-modal execution (interactive *Coaching*, *Fast-Path / Background* `UJ-10`, and *Autonomous under Contract* triggered by Human, Webhook, Log Sink, or Cron with closed-loop post-action verification `FR-29`, `UJ-11`, `UJ-12`), `SHA-256` **Version Pinning** (`FR-15`), and **Replay** from **Step** $N$ (`FR-16`).
- **High-Assurance Gate System**: **Deterministic Gates** with **Pattern Drift** detection (`FR-17`), **Agentic Gates** with **Model Orthogonality**, **Atomic Fact Verification (`fact_verification`)**, and **Cross-Step Invariant Check** (`FR-18`), and **Human Gates** with **Adaptive Gate Policy** + anti-*Rubber-Stamping* (`FR-19`).
- **Federated Catalog, Hybrid Auth & Team Onboarding**: On-the-fly resolution `db://`, `git://`, `nexus://`, `confluence://`, `jira://` with local `SHA-256` cache (`FR-20`), dual-mode primary auth (`OIDC / OAuth 2.1` + local `Argon2id / TOTP`), three-dimensional RBAC/ABAC model with **Team Lead (`TEAM_LEAD`)** role for self-service onboarding (`FR-21`, `FR-28`), and **Permission Broker** guiding humans via the access-procedure KB and Jira (`FR-22`).
- **Execution Ecosystem, Tripartite Graph & Jira Actions**: **Knowledge Bases** with differentiated indexing (**Confluence `confluence://`**, **Jira `jira://`** issues, Markdown, PDF in *Parent-Child*, `git://` code in *AST + Code Graph*, `halfvec(1024)` vectors, **Tripartite Graph `Confluence ↔ Jira ↔ Git`**), `data-freshness` check and **Knowledge Staleness Alert** (`FR-23`), real-time JQL reads + Gate-staged **Jira** workflow creation/edit/transition + Jira Webhooks, Markdown+Scripts **Skills**, **Bidirectional MCP (Client + IDE Server `/api/v1/mcp`)**, and execution **Sandbox** (`FR-24`).
- **Provenance, FinOps, Reversibility & Bootstrapping**: Full **Auditable Provenance** (`FR-25`), Setup + Run FinOps accounting (`FR-26`), cognitive, autonomy, and **Human Reversibility** metrics (`FR-27`), and 6 initialization **System Workflows** (`FR-28`), validated across journeys `UJ-1` to `UJ-12`.

### 6.2 Out of Scope for MVP (Deferred to Releases 2 and 3)

- **Drag-and-Drop Visual Editor for creating all business Workflows from scratch** *(Release 2)* — In MVP, the visual node editor (`@xyflow/react`) is enabled for the **Assistant Agent** workflow and interactive graph visualization/inspection in the **Canvas**, while creating new business workflows uses YAML/JSON **Workflow-as-Code** or conversational assembly assisted by the **Assistant Agent** (`FR-11`, `UJ-10`).
- **Autonomous code synthesis of arbitrary agents or skills without Catalog building blocks** *(Release 3)*.
- **Complex quorum (e.g., 2/3 architects), automated strict Segregation of Duties (SoD), intra-process confidentiality (masking steps between participants of the same run), legacy SAML 2.0 federation, and automated SCIM 2.0 provisioning** *(Release 2)* — MVP already ships **OIDC / OAuth 2.1** auth, local **Argon2id + TOTP** auth, roles/groups/teams, self-service onboarding by **Team Lead (`TEAM_LEAD`)**, and the **Permission Broker**.
- **Dedicated external vector databases (Qdrant / distributed Neo4j GraphRAG) and other third-party office connectors outside Atlassian (SharePoint, Google Drive, ServiceNow)** *(Releases 2 & 3)* — MVP natively integrates PostgreSQL `pgvector` (`halfvec(1024)`), `git://`, `nexus://`, `db://`, plus governed **Confluence (`confluence://`)** and **Jira (`jira://`)** connectors.
- **Cosign/SLSA cryptographic bundle signing and cross-organization Marketplace** *(Release 3)*.

---

## 7. Success Metrics

### Primary Metrics (Business, Budget & Quality Value)

- **SM-1 (Overall Budget Optimization — Setup + Run)**: At least **25% reduction in total delivery cost** (including amortized **Workflow** setup time, LLM token cost, and human framing/review time) on the pilot IT Engineering use case after 5 runs compared to the baseline manual process. Validates `FR-14`, `FR-16`, `FR-26`.
- **SM-2 (Early Detection of Upstream Incompatibilities & Drift)**: **100% of cataloged structural, Ontology, or API contract incompatibilities** are intercepted before coding/merge via **Cross-Step Invariant Checks**, **Knowledge Staleness Alerts**, and **Gates** (`UJ-2`, `UJ-3`). Validates `FR-7`, `FR-10`, `FR-17`, `FR-18`, `FR-23`.
- **SM-3 (Multi-Workflow Fluidity & Permission Resolution)**: Median time to pick up a blocking notification (*Claim* $\rightarrow$ Arbitration decision or chunked validation) **under 10 minutes**, and **100% of permission blocks** accompanied by an actionable acquisition procedure via the **Permission Broker**. Validates `FR-2`, `FR-3`, `FR-6`, `FR-22`.

### Secondary Metrics (Adoption & Reuse)

- **SM-4 (Federated Reuse & Ontological Capitalization)**: At least **60% of Agents, Skills, and Artifact Templates** used in a new team **Workflow** originate from the **Federated Catalog** (`db://`, `git://`, `nexus://`), and at least **5 business concepts or rules** discovered during execution (*Level 4 Run*) are promoted to Team or BU **Ontology** (*Levels 3 and 2*) during the pilot. Validates `FR-8`, `FR-9`, `FR-20`, `FR-21`.
- **SM-5 (Time-to-Market / Lead Time Reduction)**: **30% reduction in end-to-end lead time** from PM need articulation (`UJ-1`) to deployment-ready approved Pull Request (`UJ-6`), without quality degradation at **Gates**. Validates `FR-1`, `FR-14`.

### Counter-Metrics & Autonomous Governance Metrics (Guardrails — What Must Never Be Optimized at the Expense of Mastery)

- **SM-C1 (Blind Approval / Human Rubber-Stamping Rate)**: The approval rate at **actually invoked Human Gates** (interactive runs, autonomous run escalations, and *post-hoc* audit reviews) without opening the **Review Briefing**, without comment/edit, or in under 15 seconds on complex **Artifacts** must remain **strictly below 5%**. *Why: Optimizing Gate throughput by turning experts into passive "rubber-stampers" destroys security and governance.* Counterbalances `SM-3` and `SM-5`. Validates `FR-4`, `FR-6`, `FR-19`, `FR-27`.
- **SM-C2 ("Human-Led" Framing vs Pure Review Ratio)**: Across interactive runs (`INTERACTIVE_COACHING`) and autonomy-contract governance, the share of human time spent on upstream thinking (**Mandatory Human Anchors**, **Autonomy Contracts**, **Human Arbitrations** on equivalent options, and architecture challenges) must never fall below **40% of total human time** invested. *Why: Prevent experts from drifting from "designer/decision-maker" into a purely passive "reader" role (without artificially diluting the ratio with `0 min`-human autonomous runs).* Counterbalances `SM-1` and `SM-5`. Validates `FR-4`, `FR-5`, `FR-27`, `FR-29`.
- **SM-C3 (Pattern Drift Index & Global Comprehension Debt)**: The rate of new architectural patterns or dependencies not cataloged in the **Ontology** introduced by generated code must remain **equal to 0%** (barring an architecture waiver explicitly signed at a **Human Gate**). *Why: Guarantee **Human Reversibility** and prevent a sequence of individually valid PRs from creating an unmaintainable heterogeneous codebase.* Counterbalances `SM-5`. Validates `FR-13`, `FR-17`, `FR-18`, `FR-27`.
- **SM-A1 (Net Autonomy Rate & Escalation Precision)**: Share of contract-governed autonomous runs (`UJ-11`, `UJ-12`) completing without human intervention while guaranteeing **100% clean escalation (`PAUSED_AUTONOMOUS_ESCALATION`)** whenever `root_cause_confidence < 0.90` or `agentic_score < 0.90`. Validates `FR-5`, `FR-29`, `FR-30`.
- **SM-A2 (Post-Hoc Compliance Rate & Zero Post-Deployment Regression)**: At least **98%** of autonomous runs checked via *post-hoc* sampling (`10-20%`) validated without human rejection, and **100%** of post-deployment verification failures in the log sink (`UJ-12`) automatically restored to stable state via **Auto-Rollback**. Validates `FR-27`, `FR-29`.
- **SM-A3 (FinOps Efficiency & Autonomous Trigger Deduplication)**: Unit cost per autonomous run strictly bounded by `max_cost_per_run_usd` and **0 duplicate runs** spawned during webhook/log storms or Dramatiq retries. Validates `FR-26`, `FR-29`.

---

## 8. Open Questions (Resolved in Architecture)

1. **OQ-1 (Authentication to private Git, Nexus, Confluence, and Jira repositories in Passthrough vs Service Principal mode)**: *[RESOLVED — AD-6]* User OIDC/OAuth/PAT *Passthrough* mode by default; *Service Principal* mode restricted to steps explicitly approved by an Administrator (notably background runs with human-initiator traceability).
2. **OQ-2 (Target ticketing / IAM tool for Permission Broker and task tracking)**: *[RESOLVED — AD-5, AD-6, AD-8]* **Atlassian Jira (`jira://`)** is the target ticketing tool (paired with the Markdown/YAML access-procedure KB).
3. **OQ-3 (Default sampling and risk thresholds for Adaptive Gates)**: *[RESOLVED — AD-11]* `sampling` threshold set to `20%` of compliant runs and minimum score `agentic_score >= 0.85` (with `0` ontology conflicts and `0` `[STALE_WARNING]` alerts) for `risk_or_exception_based` mode.

---

## 9. Assumptions Index

- **A-1 (§4.2, FR-6)**: An **Artifact** is considered large and mandatorily triggers **Chunked Validation** mode beyond `1,500 words` or `3 sections` defined in its **Artifact Template** (configurable per **Workflow**).
- **A-2 (§4.6, FR-19)**: A human approval completed in under `15 seconds` on a large **Artifact** without interacting with the **Review Briefing** is flagged as suspected *Rubber-Stamping* and triggers an explicit confirmation prompt.
- **A-3 (§4.7, FR-20)**: Bundles hosted on Nexus (`nexus://`) for MVP use standard archive formats (`.tar.gz` or `.zip`) containing a declarative `orcia-bundle.yaml` manifest and its `SHA-256` digest.

---

## 10. Cross-Cutting Non-Functional Requirements (NFRs) & Guardrails

### 10.1 Security, Isolation & Data Governance
- **NFR-SEC-1 (Sandbox Isolation)**: Every script execution of a **Skill** or **Deterministic Gate** must run in an isolated environment (ephemeral container or restricted non-root process, with an ephemeral filesystem confined to the **Step** workspace and network allowlist).
- **NFR-SEC-2 (Sovereignty, Confidentiality & Reversible PII Pseudonymization for LLM Data)**: The Multi-LLM router must allow (1) forbidding transmission of specific data-classification levels (defined in the **Ontology** or **Knowledge Base**) to external Cloud APIs by routing them exclusively to local/sovereign models (Ollama/vLLM), and (2) applying on-the-fly **reversible PII pseudonymization** (`anonymize_pii_reversible: true`) replacing personal data or business secrets with deterministic tokens prior to Cloud calls and re-hydrating them locally upon return.
- **NFR-SEC-3 (Provenance Immutability)**: **Auditable Provenance** logs (`FR-25`) and **Gate** decisions are write-only (*Append-Only*) and cryptographically timestamped.
- **NFR-SEC-4 (Protection of Secrets and Federated Tokens — extended by Addendum A2 of 2026-10-28)**: (a) personal *Passthrough* tokens (Git, Nexus, Confluence, Jira PATs) are encrypted at rest with AES-256-GCM using a per-user derived key and decrypted only in memory during resolution; (b) **no secret** may ever appear in platform tables (`dbos.*`, `audit_ledger`, `domain_events_outbox`, `step_executions`) or logs, enforced in CI by a **canary secret test** (canary secret injected and scanned everywhere); (c) secrets circulate solely as non-serializable opaque references (`SecretRef`) resolved by a secret provider (`SecretProviderPort`); no hard-coded default secret values exist.

### 10.2 Performance & Conversational Interface Responsiveness
- **NFR-PERF-1 (UI Response & Streaming Latency)**: The first response token from the **Assistant Agent** in the **Chat-First + Canvas** interface must appear in `< 1.5 s` (excluding deep reasoning time of a complex **Step**), and switching between two **Workflow Runs** from the **Notification Center** must complete in `< 1 s`.
- **NFR-PERF-2 (Federated Cache Performance)**: When a `git://` or `nexus://` resource is already present in the local `SHA-256` cache, resolving it at **Step** start must take `< 50 ms`.

### 10.3 Reliability, Resilience & Long-Running Processes
- **NFR-REL-1 (Long-Running Workflow Persistence)**: The complete state of a **Workflow Run** and its **Blackboard** is persisted to the database after every **Step** or **Gate** transition, enabling a **Workflow Run** to remain paused awaiting human action or an external partner (`UJ-3`) for weeks and survive a full ORCIA server restart with zero state loss.

### 10.4 Extensibility & Core Isolation (Addendum A2 of 2026-10-28)
- **NFR-EXT-1 (Adding a Connector without Modifying Core)**: A new source or action connector (e.g., `sap://`) can be added **without editing any Core file**, in **under 150 lines** (excluding tests) and **under half a day**, via the connector registry, and passes the shared connector conformance kit.
- **NFR-ISO-1 (Core Runnable without the SDLC Pack)**: ORCIA Core executes **without the SDLC business pack**: a non-IT workflow (Finance, "Invoice reconciliation") using a dummy ERP connector runs end-to-end in CI with the SDLC pack uninstalled (`core-without-sdlc` job). SDLC is the first business pack shipped in MVP, not Core.
