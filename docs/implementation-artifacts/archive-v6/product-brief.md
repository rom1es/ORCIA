# Project Brief: ORCIA (Orchestration of Processes, Context, and Intelligent Agents)

> **Method**: BMAD (Breakthrough Method of Agile AI-Driven Development) — **Phase 1: Analyst**
> **Status**: Draft v1.0 (Awaiting validation for transition to Phase 2: PM / PRD)
> **Date**: October 24, 2026

---

## 1. Executive Summary & Vision

**ORCIA** is a complete software platform (**"Conversational-First" Web Interface with Dynamic Canvas** + Orchestration Engine) for designing, governing, and executing **complex enterprise processes or personal workflows**.

Default access to the platform is through an **intelligent conversational interface** where the **welcoming AI Agent (Assistant / Orchestrator)** dynamically adapts to the profile of its human counterpart (Role, Department/BU, Permissions): executive summaries and KPIs for a Director, technical details/code/logs for a Developer, compliance/risk focus for an Auditor. From this conversation (augmented by a *Canvas / Split-View* side pane), the user can launch and steer processes, pass Gates, co-edit deliverables, browse the catalog, or request permissions.

Each process is modeled as a sequence or graph of steps combining:
1. **Specialized AI Agents** (executors or orchestrators), agnostically powered by Cloud or Local models (Ollama/vLLM).
2. **Skills & Tools (MCP, Scripts, APIs)** and **Artifact Templates** resolved on the fly from ORCIA's DB, Git, or Nexus.
3. **Multi-Source Knowledge Bases (Contexts / RAG)** supporting both flow orchestration and the business execution of each step.
4. **Human Profiles (Human-in-the-Loop)** able to execute full steps, co-edit intermediate deliverables, intervene upon escalation, or validate transitions between steps.
5. **A Multi-Level Gate System** between every step, combining **Human**, **Agentic** (critic/verifier agent), and **Deterministic** (scripts, tests, template compliance) validations.

Designed from the ground up for **complex enterprise structures** while remaining fluid for individual use, ORCIA places **adaptive conversational experience, governance, authorizations (RBAC/ABAC), resource federation (DB, Git, Nexus)**, and **FinOps/Observability control** at the core of its architecture.

---

## 2. Problem Statement & Opportunity

Today, organizations and individuals face three major limitations with generative AI and automation:
- **The gap between freeform "AI Chat" and rigid automation (classic BPM/RPA)**: Traditional workflows (Camunda, Temporal, Zapier/n8n) enforce complex interfaces and handle probabilistic reasoning, human co-creation, and dynamic knowledge injection poorly, whereas classic AI chats are not connected to a governed process engine with formal gates.
- **Lack of enterprise-scale governance and permissions**: In a complex organization, teams create prompts, skills, agents, or document bases in silos without being able to expose them cleanly (with access control, Git/Nexus federation, and masking of sensitive sources) to the rest of the enterprise, a department, or a restricted group.
- **Lack of traceability, reproducibility, and cost control**: When a process fails or drifts at step 6 of 10, it is often impossible to replay only step 6 (Replay), pin the exact workflow version for long-running processes, or finely attribute token consumption by team or project.

---

## 3. The 10 Functional Pillars of ORCIA

```mermaid
flowchart TB
    subgraph UX["0. Adaptive Conversational Experience & Cognitive Ergonomics"]
        Chat["Adaptive Assistant AI Agent (Role, BU, Permissions)\n+ Human Arbitration on Equivalent Options"]
        Canvas["Dynamic Canvas / Split-View\n(Decisions/Assumptions Briefing, Chunked Review)"]
        Chat <--> Canvas
    end

    subgraph Onto["1. Multi-Level Dynamic Ontology (Semantic Foundation)"]
        Levels["4 Levels: Enterprise -> Domain/BU -> Team/Project -> Ephemeral/Run"]
        Evo["Continuous Enrichment (Conversation & Source Analysis) + Governed Promotion"]
        Levels <--> Evo
    end

    subgraph Org["2. Organization, Federated Catalog & Permissions (RBAC/ABAC)"]
        Cat["Federated Catalog (Metadata & URI): Workflows, Agents, Skills, Templates, Contexts, Ontologies"]
        Sources["Sources of Truth (On-the-Fly Resolution + Versioned Cache)\ndb:// (ORCIA DB) | git:// (Code Repos) | nexus:// (Versioned Bundles)"]
        Perm["Visibility: Private / Team / Cross-Functional Group / Enterprise"]
        Sources --> Cat
    end

    subgraph Def["3. Design & Lifecycle"]
        Code["1. Workflow-as-Code (YAML/JSON/GitOps)"]
        Visual["2. Visual Editor (No-Code/Low-Code)"]
        Gen["3. AI-Assisted Generation"]
    end

    subgraph Engine["4. Orchestration Engine & Memory (Blackboard)"]
        Step1["Step N (AI Agent / Human / Script)\n+ Target Artifact Template"]
        Gates{"Multi-Criteria Gates\n1. Deterministic (Script / Template Schema / Ontology)\n2. Agentic (AI Critique vs Template & Ontology)\n3. Assisted Human (Chunked Review)"}
        Step2["Step N+1"]
        Step1 --> Gates --> Step2
    end

    subgraph Ecosystem["5. Execution Ecosystem"]
        KB["Knowledge Bases\n(Local Files, Vectors/Graphs, Connectors)"]
        Skills["Skills & Tools\n(MCP, Markdown+Scripts, OpenAPI, Sandbox)"]
        LLM["Agnostic Multi-LLM\n(OpenAI, Anthropic, Gemini, Ollama/vLLM)"]
    end

    subgraph Obs["6. Observability & FinOps"]
        Trace["Full Tracing & Replay"]
        Cost["Budgets, Quotas & Costs per Team/Run"]
    end

    UX <--> Onto
    Onto <--> Org
    Onto <--> Engine
    Onto <--> Ecosystem
    UX <--> Engine
    Org --> Def --> Engine
    Ecosystem <--> Engine
    Engine --> Obs
```

### Pillar 0: Default Conversational Interface, Adaptive AI Agent & Cognitive Ergonomics ("Chat-First + Canvas")
- **Universal conversational entry point**: When a user logs into ORCIA, the default home screen is an intelligent conversational interface paired with a dynamic side pane (**Split-View / Canvas**), while retaining direct access to dedicated views (Catalog, Administration, Monitoring).
- **Automatic adaptation to the human counterpart (Persona-Aware AI)**: The AI Agent conversing with the user knows their organizational profile (Role, Department/BU, Cross-functional groups, Permissions) and automatically adapts its stance, vocabulary (via the Multi-Level Ontology), and level of detail returned:
  - *Executive / Manager Profile*: Synthetic overview, macro process progress, KPIs, FinOps alerts, and business Go/No-Go decisions.
  - *Technical / Developer / Architect Profile*: Technical details, code diff inspection, sandbox execution logs, YAML/JSON schemas, MCP traces.
  - *Security / Compliance / Quality Profile*: Focus on Agentic/Deterministic Gate audit reports, template compliance, and permission traceability.
- **Cognitive Ergonomics & Support on Large Artifacts**:
  - When an artifact produced by a step is large or complex, the system never overwhelms the human with a raw wall of text. It dynamically selects an **appropriate cognitive support strategy**:
    1. **Structured Summary (Review Briefing)**: Immediate presentation of the **Executive Summary**, **Key Elements**, **Agent Decisions Made**, and **Assumptions Held** that warrant human attention.
    2. **Chunked / Step-by-Step Validation**: Logical splitting of the artifact into digestible sections or batches (e.g., by module, by template chapter, or by criticality level) allowing the human to validate, comment, or regenerate section by section in the *Canvas*.
- **Systematic Human Arbitration Principle on Equivalent Options (No Silent Arbitrary Choice)**:
  - During step execution or orchestration, **if an AI Agent faces multiple equivalent options or architectures** (business trade-offs, design choices, possible interpretations of a rule) without a Knowledge Base or the Ontology formally deciding, **it is forbidden from choosing arbitrarily in silence**. It suspends its action or immediately prompts the human in the conversation, clearly presenting the options, their pros/cons, and any recommendation to obtain an explicit arbitration.
- **Full Steering from the Conversation**:
  1. **Launching and tracking processes** in natural language (*"Launch the release workflow for the Payment service"*, *"Where are my team's processes at?"*).
  2. **Passing Gates, Guided Review & Co-editing**: The user can ask *"Which gates are awaiting my validation?"*, browse the decisions/assumptions briefing, validate via chunking in the *Canvas* pane, and approve/reject directly from the conversation thread.
  3. **Querying the Catalog, KBs, and Permission Broker**: Searching for available workflows/agents and interactive guidance to obtain a missing permission.

### Pillar 1: Multi-Level Dynamic Ontology (Living Semantic Foundation)
- **4-level structure with inheritance and alignment**:
  1. **Level 1 — Enterprise Core (Corporate)**: Universal concepts, global glossary, organization-wide policies and axioms.
  2. **Level 2 — Domain / Business Unit (BU)**: Domain-specialized concepts (e.g., *Finance*, *IT Engineering*, *Legal*, *SecOps*) inheriting from the Enterprise core.
  3. **Level 3 — Team / Project / Workspace**: Local concepts, team conventions, and specific mappings.
  4. **Level 4 — Ephemeral / Execution (Run-level)**: Concepts, entities, and relations discovered on the fly during a conversation with the human or analysis of documentary sources during a workflow execution.
- **Continuous Evolution and Governed Promotion**:
  - Throughout the conversation with the human or source ingestion (KB), agents detect new concepts, synonyms, rules, or semantic ambiguities in real time.
  - These discoveries are immediately leveraged at **Level 4 (Run)** and the system proposes their **governed promotion** (via an interactive card in the chat or a dedicated Gate) to the **Team (Level 3)**, **BU (Level 2)**, or **Enterprise (Level 1)** ontology.
- **The 3 Combined Active Roles of the Ontology in ORCIA**:
  1. **Blackboard & Template Anchoring (Semantic Data Contract)**: Execution dossier (Blackboard) variables and Artifact Template sections/schemas are typed by ontology concepts, ensuring all agents in a workflow share the exact same definitions and mandatory attributes.
  2. **Profile-Adaptive Translation (Linguistic Bridge)**: The Assistant Agent relies on mappings across ontology levels to automatically translate technical concepts (e.g., *Tier-1 Microservice / P99 Latency* for the Developer) into business/executive concepts (e.g., *Strategic Asset / SLA Impact* for the Director).
  3. **RAG Guidance & Gate Control (Semantic Safeguard)**: Knowledge Base search uses ontology relations to expand relevant context, while **Deterministic and Agentic Gates** formally verify that produced artifacts comply with authorized vocabulary and active ontology axioms.

### Pillar 2: Process Modeling & Artifact Templates
- **3 supported process authoring modes**:
  1. **Declarative / Workflow-as-Code (MVP Priority)**: Structured definition in YAML/JSON with strict schemas.
  2. **Visual Editor (Phase 2)**: Graph-based UI (No-Code/Low-Code) bidirectionally synchronized with the declarative representation.
  3. **AI-Assisted Generation (Phase 3)**: Creation and modification of workflows via natural-language prompts using agents and skills available in the catalog.
- **Artifact Templates to Produce**:
  - Each step can enforce one or more **output Templates**: structured documents (Markdown with mandatory sections and Jinja/Handlebars/Mustache variables) or strict data schemas (JSON Schema / YAML Schema) anchored to the **Ontology**.
  - These templates guide the AI Agent (or human) during generation, **structure the chunking for human validation**, and serve as a **formal contract automatically verified by Gates**.

### Pillar 3: Orchestration & Role of AI Agents
- **3 orchestration modes**:
  1. **Hybrid (MVP Priority)**: Each step mobilizes a specialized agent (or a human/script) while an orchestrator supervises the flow, context passing, and gate evaluation.
  2. **Step-by-Step Deterministic**: Fixed graph where AI acts solely as an isolated executor for a bounded task.
  3. **Dynamic / Autonomous**: An "Orchestrator-in-Chief" agent dynamically plans and adapts sub-steps and agents to activate based on the objective and knowledge bases.
- **Multi-Model Abstraction**: Agnostic routing to Cloud providers (OpenAI, Anthropic, Google Gemini) and sovereign/local engines (Ollama, vLLM, OpenAI-compatible endpoints).

### Pillar 4: Gate System (Milestones) & Assisted Human-in-the-Loop
- **Multiple composable gates between steps**: A transition between step $N$ and step $N+1$ may require passing one or more combined gates:
  - **Deterministic Gate**: Execution of a developed script, **automatic validation of structural compliance of the produced artifact against its Template (JSON/YAML Schema, mandatory Markdown sections) and formal Ontology rules**, unit tests/linters, business rules.
  - **Agentic Gate**: An independent "Judge / Critic / Auditor" agent evaluates the step deliverable against a rubric, a reference KB, **the active Ontology, and the semantic requirements of the Artifact Template**, while preparing the critical synthesis (attention points, decisions, and detected assumptions) to facilitate the subsequent Human Gate.
  - **Assisted Human Gate**: Validation by one or more authorized human profiles, enriched with a **guided review mode** (Summary, Key Elements, Decisions Made, Assumptions Held, and **Chunked Validation** for large deliverables).
- **4 modes of human intervention**:
  1. **Go / No-Go at Gates (Global or Chunked)** with comments and ability to send all or part of the deliverable back to an earlier step.
  2. **Co-creation and direct editing** of artifacts/deliverables produced by AI agents before validation.
  3. **Full execution of a step by a human** (structured forms, business input, file upload).
  4. **Arbitration of equivalent options & Intervention on escalation / exception**: The agent systematically comes back to the human whenever multiple equivalent options arise (architecture choice, business rule, ontological ambiguity, or direction), when its confidence score is insufficient, or when it detects an authorization block.

### Pillar 5: Complex Organization, Federated Catalog (DB / Git / Nexus) & Permissions
- **Three-dimensional organizational structure**:
  1. **Hierarchical**: Organization $\rightarrow$ Department / Business Unit $\rightarrow$ Team $\rightarrow$ Individual.
  2. **Cross-Functional (Roles & Business Groups)**: E.g. *Architects*, *SecOps*, *Legal*, *Release Managers*.
  3. **Workspaces (Project Spaces)**: Isolated spaces grouping invited members and dedicated resources.
- **Pure Federated Catalog Architecture (URI Resolution + Versioned Local Cache)**:
  - Definitions of **Agents**, **Skills**, **Workflows**, **Artifact Templates**, and **Ontologies** can reside either in ORCIA's database or in **shared enterprise repositories (Git alongside source code or Sonatype Nexus / Artifactory)**.
  - **On-the-fly URI Resolution**: ORCIA's catalog does not unnecessarily duplicate external content; it stores metadata, permission rules, and the versioned URI of the resource:
    - `db://org/team/agent-architect@1.2.0` (Stored natively in ORCIA's DB).
    - `git://git.entreprise.internal/repo/project.git///.orcia/agents/reviewer.yaml?ref=v1.4.0` (Colocated in the source code Git repository).
    - `nexus://nexus.entreprise.internal/repository/orcia-bundles/security-skill-bundle@2.1.0.tar.gz` (Versioned `.tar.gz`/`.zip`/OCI/NPM/PyPI packages/bundles published in Nexus containing Agents, Skills + scripts, Workflows, Ontologies, or Templates).
  - **Immutable Local Cache & Content-Addressable (SHA-256)**: At execution time, the ORCIA engine resolves and downloads the bundle or file from Git/Nexus/DB, verifies its cryptographic fingerprint, and stores it in a versioned local cache to guarantee performance and *Version Pinning*.
- **Granular Rights & Catalog Publication Lifecycle**:
  - **Rights**: *Discovery (Catalog)* vs *Execution (Usage)* vs *Read/Inspection (view prompt/code/sources)* vs *Edit* vs *Administration*.
  - **Publication lifecycle**: `Private Draft` $\rightarrow$ `Shared (Team/Workspace)` $\rightarrow$ `Submitted for validation` $\rightarrow$ `Published (Global Catalog or Restricted Group)`.
  - **Fork & Override (Inheritance)**: A team can clone or override a standard enterprise workflow/agent/template/ontology by injecting its own context or additional gates.
- **Runtime Permissions & AI "Permission Broker"**:
  - **Hybrid Model (MVP Priority)**: Default execution with the triggering user's rights (*Passthrough*), with the ability to delegate a *Service Principal* (agent-specific service account) on certain encapsulated resources (including authentication to the team's private Git or Nexus repositories).
  - **Intelligent Permission Assistant (Differentiating Feature)**: If an AI agent or user attempts to execute a step or access a Skill/Context/Repository without holding the required permission, the agent does not merely fail: **it consults a reference knowledge base/application of enterprise access procedures and precisely guides the human on the steps to follow** (who to contact, which access form/workflow to trigger, which role to request).
- **Gate Governance**:
  - **MVP**: Assignment to roles/groups + temporary delegation.
  - **Roadmap (TODO)**: Quorum / multiple approvals (e.g., $2/3$ architects), *Separation of Duties* (the executor cannot validate their own gate), intra-process confidentiality (masking certain steps/data by participant), and SSO/OIDC/SAML/LDAP federation + immutable Audit Log.

### Pillar 6: Knowledge Bases (Contexts)
- Usable at two levels: **orchestration assistance** (choosing the right route, checking governance rules, guiding on permissions) and **execution assistance** (providing business context to a step's agent), enriched by the **Multi-Level Ontology**.
- **3 supported typologies**:
  1. **Local Documents & Files (MVP Priority)**: Markdown, PDF, local file repositories, local RAG indexing guided by the ontology.
  2. **Vector Databases & Knowledge Graphs (Phase 2)**: pgvector, Qdrant, Neo4j/GraphRAG.
  3. **External Enterprise Connectors (Phase 3)**: GitHub/GitLab, Notion, Confluence, Google Drive, SharePoint, business APIs.

### Pillar 7: Skills, Tools & Technical Execution
- **4 Skill formats (resolved via `db://`, `git://`, or `nexus://`)**:
  1. **"Prompt + Resources" Skills (Markdown + Scripts)**: Structured skill folders or bundles (similar to Antigravity/Claude skills) reusable across multiple agents.
  2. **MCP Protocol (Model Context Protocol)**: Standardized connection to tool and context MCP servers.
  3. **Script Execution Sandbox**: Isolated execution (Python, Bash, Node/TS) essential for both technical Skills and **deterministic Gates**.
  4. **HTTP / OpenAPI / Webhook Connectors**: Declarative calls to the enterprise IT landscape.

### Pillar 8: Context Management & Inter-Step Memory
- **Ontology-Typed Blackboard / Execution Dossier**: Each process instance has a structured state space where each step reads its inputs and deposits its versioned artifacts/deliverables (compliant with **Artifact Templates** and **Ontology** concepts).
- **Selective Context Passing (Context Pruning & Privacy)**: Each step receives only the relevant subset of artifacts and memory (token optimization, hallucination reduction, and confidentiality compliance).
- **Episodic Memory & Ontological Learning Loop**: Decisions made at human gates, arbitrations of equivalent options, newly discovered concepts, and co-editing corrections can be promoted to the ontology and knowledge bases to improve subsequent executions.

### Pillar 9: Versioning, Lifecycle, Observability & FinOps
- **Immutable Version Pinning**: Any process instance started on version `v1.2` of a workflow (and its `git://...@commit` or `nexus://...@1.0.0` URIs, including the ontology version) retains those exact versions until completion via the immutable local cache, even if the process spans several days/weeks.
- **GitOps & Registry-Native Approach**: Native resolution from Git and Nexus artifact registries.
- **Time-Travel, Simulation & Replay**: Ability to replay an execution from step $N$ onward (modifying an artifact, prompt, template, or model) without re-executing steps $1$ through $N-1$.
- **Observability & FinOps**:
  - **Granular tracing**: Full inspection of every step (exact resolved URI of agent/skill/template/ontology, assembled prompt, injected KB documents, MCP/Skill calls, latency, raw output, gate report).
  - **FinOps accounting**: Real-time tracking of tokens and costs per Execution, Workflow, Team/Department, and User.
  - **Guardrails**: Quotas and max budgets per execution or team, detection of infinite loops between agents/gates, and smart routing to lightweight models for simple steps.

---

## 4. Pilot Use Case (MVP Validation): Software Engineering / IT

To validate ORCIA's architecture end-to-end as early as the MVP, the first reference workflow will be a **Software Engineering Process (e.g., "From feature request / ticket to validated, deployment-ready Pull Request")**:
- **Mobilized federated resources & Ontology**:
  - *Multi-Level Ontology*: Enterprise Core + IT BU Ontology + Team Ontology (with real-time enrichment during requirements analysis).
  - *Agents & Templates* resolved from the project's Git repository (`git://...`) and ORCIA's DB (`db://...`).
  - *Security/quality verification skills* resolved as a versioned bundle from Nexus (`nexus://...`).
  - *Contexts (KB)*: Team architecture and coding conventions (local Markdown), enterprise security policies, and IT permissions directory.
- **Steps & Gates**:
  1. **Step 1 (Analyst/Architect Agent + Conventions KB + Ontology + Technical Spec Template)**: Requirements analysis, arbitration with the human if multiple equivalent architecture options arise, Run ontology enrichment, and generation of the technical specification per the official Template.
     - *Gate 1.1 (Deterministic & Agentic)*: Automatic validation of Template structure (Markdown sections + YAML schema), Ontology compliance, then Critic Agent verifying compliance with architecture standards and generating the Review Briefing (Summary, Key Elements, Decisions, Assumptions).
     - *Gate 1.2 (Assisted Human - Tech Lead Role)*: Chunked guided review of the spec in the *Canvas*, optional co-editing, and Go/No-Go validation from Chat.
  2. **Step 2 (Developer Agent + MCP Skills/Scripts)**: Implementation of code and tests.
     - *Gate 2.1 (Deterministic)*: Automatic execution of the compiler, linter, and unit test suite in sandbox.
     - *Gate 2.2 (Agentic)*: Automated code review (quality & security).
  3. **Step 3 (Deployment / Release Preparation)**: Verification of deployment rights on the target environment (triggering the *Permission Broker* in chat if the user or agent lacks the required permission) and final approval by the *Release Manager* (Human Gate with summary translated to their profile via the Ontology).

---

## 5. Phasing Strategy (MVP vs Roadmap)

| Domain | Batch 1: MVP (Foundations & IT Pilot) | Batch 2: Enterprise Scale & Visual | Batch 3: Advanced Ecosystem & Autonomy |
| :--- | :--- | :--- | :--- |
| **Experience & Cognitive Ergonomics** | **Default "Chat-First + Canvas/Split-View" interface**, **Adaptive Assistant AI Agent**, **Briefing (Summary/Decisions/Assumptions), Chunked validation & Arbitration of equivalent options** | Bidirectional YAML Visual Graph Editor (No-Code/Low-Code), advanced Generative UI widgets | AI-assisted workflow creation and modification directly in chat |
| **Multi-Level Ontology** | **Declarative 4-level ontology (`Enterprise -> BU -> Team -> Run`)**, **Real-time extraction + Governed promotion**, **3 uses (Blackboard/Template anchoring, Profile translation, Gate/RAG control)** | Visual ontology graph editor (OWL/RDF/Property Graph), advanced cross-BU semantic conflict detection | Autonomous cross-enterprise ontological alignment and full neuro-symbolic reasoning |
| **Federation & Templates** | **On-the-fly resolution `db://`, `git://`, `nexus://` + Versioned local cache**, **Markdown/JSON Schema templates + Gate validation** | One-click publishing from ORCIA UI to Git (PR) or Nexus (Bundle), multi-file scaffolds | Cryptographic signing of bundles (Cosign/SLSA) and cross-registry governance |
| **Orchestration** | **Hybrid** mode (Per-step agents + supervised Orchestrator) | High-performance optimized **Pure Deterministic** mode | **Dynamic / Autonomous** mode (Planning by orchestrator-in-chief agent) |
| **Gates** | Multi-gates: **Assisted Human (Chunked)**, **Agentic**, **Deterministic (Script, Template & Ontology compliance)** | Quorum (multiple approvals), Separation of Duties (SoD) | Predictive and self-adapting gates based on risk level |
| **Permissions** | Org/Team/Groups/Workspaces, Catalog RBAC, Passthrough + Service Principal, **AI Permission Acquisition Guide** | Intra-process confidentiality (step masking), SSO (OIDC/SAML), immutable Audit Log | Cross-organization federated governance and dynamic ABAC policies |
| **Knowledge Bases** | **Local files (Markdown, PDF)** & Ontology-enriched local RAG indexing + Access procedures KB | Dedicated vector databases (pgvector/Qdrant) & Graphs (Neo4j/GraphRAG) | Real-time external connectors (Confluence, Notion, GitHub, Drive...) |
| **Skills & Tools** | **Markdown+Scripts Skills (DB/Git/Nexus)**, Sandbox execution, initial **MCP** tools | Declarative HTTP/OpenAPI connectors, Enterprise MCP Catalog | Internal marketplace of versioned Skills with automated security testing |
| **Context & Versioning** | **Ontology-typed Blackboard**, per-step filtering, **Version Pinning**, **Step replay** | Git/Nexus webhook sync, comparative Dry-Run between 2 versions | Self-learning episodic memory from human gate feedback |
| **Observability & FinOps** | Per-step tracing, token/cost calculation per Run/Team, per-execution ceiling | FinOps dashboards per BU/Department, monthly quotas, alerts | Automatic multi-model FinOps routing (cost/quality optimization) |
