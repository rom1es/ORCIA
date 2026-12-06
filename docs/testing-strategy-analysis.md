# AD-17 Test Strategy — Architectural Review & Blind Spots

> **Context**: Independent technical audit of `testing-strategy.md` (`AD-17`) for reuse in Antigravity planning, ADR refinements, and backlog grooming.

## 1. Executive Summary

The `AD-17` testing strategy demonstrates high engineering maturity. It is explicitly designed to prevent common failure modes in AI-assisted and agentic codebases—such as coverage padding, brittle mock choreography, and redundant test bloat—by enforcing automated architectural fitness functions and real-container integration boundaries.

---

## 2. Core Strengths

* **Anti-Goodhart's Law Coverage**: Excluding declarative files (`schemas`, `locales`, `error_catalogs`, generated SDKs) while enforcing `diff-cover >= 80%` and Tier-1 mutation testing (`mutmut >= 75%`) turns coverage into a genuine behavioral signal rather than a vanity metric.
* **Strict Test-Double Hygiene**: Banning simulated persistence in `L2` (requiring real PostgreSQL 18 + `pgvector`, Redis 7.4, SeaweedFS) and capping mocks in `L1a` (`<= 5` target, `> 10` forbidden) prevents false-positive unit tests decoupled from real SQL/concurrency constraints.
* **Automated Governance (Fitness Functions)**: Constraints are enforced programmatically (`lint_tests.py`, `agent_check.py budget`, `lint-imports`, `capabilities.yaml` bijection) rather than relying on manual code review.
* **Deterministic `$0` AI Evaluation (`L4`)**: `DeterministicCassetteLLM` and golden datasets (`tests/evals/golden/*.jsonl`) guarantee reproducible, zero-cost verification of prompt assembly, citation stripping, and safety refusals.
* **Mutation-Backed Consolidation**: Requiring `0` new surviving mutants before merging or deleting tests provides a safe, objective mechanism to pay down test debt.

---

## 3. Weaknesses & Operational Risks

* **High Cognitive & Tooling Overhead**: Navigating 5 layers (`L1a`–`L5`), 3 cross-cutting gates, custom runners (`agent_check.py`), AST linters, and TLR documentation rules creates a steep onboarding curve and potential friction for both humans and coding agents.
* **Custom AST Linter Fragility**: Maintaining `lint_tests.py` (mock counting, assertion detection, naming bans) risks false positives, maintenance overhead, and incentivizes gaming (e.g., hiding mocks inside helper factories).
* **Local Mutation Testing Bottleneck**: Running `mutmut` on complex Python modules can take several minutes; if triggered too frequently in the inner dev loop rather than selectively (or in nightly CI), it will slow down delivery.
* **Traceability Friction**: Banning story/epic IDs from filenames and test names is healthy long-term, but relying solely on `@pytest.mark.story()` makes reverse lookup (Ticket -> Tests) harder without dedicated tooling.

---

## 4. Alignment with Software Engineering Patterns

| Pattern / Principle | Alignment in `AD-17` |
| :--- | :--- |
| **Testing Trophy / Diamond** | Prioritizes high-confidence real-container integration (`L2`) and contract verification (`L3`) over isolated mock-heavy unit tests. |
| **Hexagonal Architecture (Ports & Adapters)** | Enforces strict separation between pure domain logic (`L1a` + fakes), `ConnectorPort` conformance (`L3`), and dependency boundaries (`import-linter`). |
| **Schema-First Contract Testing** | Locks OpenAPI 3.1 (`0-diff`) and auto-generates fail-closed Vitest mocks, reducing reliance on slow Playwright E2E (`L5`). |
| **Evolutionary Architecture (Fitness Functions)** | Automates architectural invariants via AST audits, runtime budgets, and capability-to-test bijection. |

---

## 5. Blind Spots & Recommended Actions

To harden `AD-17` further, consider addressing the following six blind spots in future iterations:

1. **Fault Injection & Partial Degradation (Resilience)**
   * *Gap*: Only container crash/kill is mentioned; no structured testing for network latency, DB/Redis timeouts, connection pool exhaustion, or upstream LLM `429`/`503` errors.
   * *Action*: Add targeted resilience tests for async agentic workflows (retries, idempotency, compensation logic).

2. **Cassette Drift vs. Live LLM Behavior**
   * *Gap*: `$0` `DeterministicCassetteLLM` tests protect orchestration plumbing but cannot detect subtle upstream model drift (Markdown formatting, tool-calling syntax, verbosity).
   * *Action*: Introduce a scheduled (e.g., weekly, budget-capped) live evaluation suite against real model endpoints to detect drift and recalibrate cassettes.

3. **True Concurrency & Race Conditions**
   * *Gap*: `FOR UPDATE SKIP LOCKED` and `Redis SET NX` are referenced, but there is no dedicated multi-worker/multi-thread concurrency test pattern.
   * *Action*: Add concurrent execution tests (e.g., parallel workers claiming the same job or competing state mutations) in `L2`.

4. **Real Browser Accessibility (RGAA) vs. `jsdom`**
   * *Gap*: Testing RGAA only in Vitest (`L1b` / `jsdom`) misses computed CSS rendering (color contrast, visual hiding vs. screen-reader visibility, real focus traps).
   * *Action*: Integrate `axe-core` accessibility audits into key Playwright (`L5`) user journeys.

5. **Data Migrations vs. Schema Migrations**
   * *Gap*: Alembic reversibility (`upgrade -> downgrade -> upgrade`) validates schema catalogs (`information_schema`) on near-empty databases, not data transformations on realistic legacy rows.
   * *Action*: Require seeded-data migration tests whenever an Alembic migration alters non-nullable columns, constraints, or JSONB payloads.

6. **Shift-Right Feedback Loop (Production -> Golden Evals)**
   * *Gap*: The strategy is 100% Shift-Left (pre-deploy). Agentic systems face unpredictable real-world inputs.
   * *Action*: Define a lightweight pipeline/playbook to capture anonymized production failures or hallucinations and convert them into regression cases in `tests/evals/golden/*.jsonl`.
