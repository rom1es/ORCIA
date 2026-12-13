# AD-13 — Per-Step Just-In-Time Hydration, Structured Memlog & Tri-Modal Execution (Interactive Coaching, Background Fast-Path & Autonomous Under Contract) [ADOPTED]

> Verbatim detail moved from `ARCHITECTURE-SPINE.md` on 2026-11-27 (baseline `bf44884`). The condensed binding form lives in the spine; this file is the full rationale.

- **Binds:** `FR-1`, `FR-2`, `FR-3`, `FR-4`, `FR-5`, `FR-6`, `FR-11`, `FR-13`, `FR-23`, `FR-29`
- **Prevents:** LLM attention dilution (*Context Rot*) caused by loading future step instructions, losing the reasoning thread when resuming a step, or needlessly blocking mid-way through a background audit (`UJ-10`) or an autonomous run under contract (`UJ-11`, `UJ-12`).
- **Rule:** Inspired by BMAD's `step-file` and `.memlog.md` architecture (with DBOS integration gated on spike `3.2s` verdict):
  1. **Just-In-Time Hydration**: The step's `@DBOS.step` injects into the *Executor Agent*'s context only the instructions for the current step $k$ and its declared inputs (`orcia://...`), never the instructions for future steps $k+1 \dots N$.
  2. **Step Memlog (`step_executions.step_memlog_jsonb`)**: Each step maintains a structured append-only log (rejected hypotheses, intermediate decisions, arbitrations) separate from the deliverable itself, feeding generation of the *Review Briefing*.
  3. **Tri-Modal Execution (`execution_regime`)**:
     - **`INTERACTIVE_COACHING` (Coaching Mode)**: short interactive passes and durable suspension in `WAITING_FOR_HUMAN_ARBITRATION` (`DBOS.recv`) on every ambiguity.
     - **`BACKGROUND_FAST_PATH` (Background Task Mode `UJ-10`)**: the durable DBOS workflow chains steps in the background without blocking on intermediate ambiguities; every open choice is tagged with `[ASSUMPTION]` (Core marker) and every business finding with a pack-provided namespaced marker (e.g., `sdlc.bug_code_suspected`, `sdlc.doc_obsolete_suspected` for Doc/Code discrepancies — Amendment A2, `AD-20`) in `step_memlog_jsonb`, then consolidated in the final report for grouped arbitration (`FR-5`).
     - **`AUTONOMOUS_CONTRACT` (Autonomous Under Contract Mode `UJ-11`, `UJ-12`, `FR-29`)**: reserved for `LOW_NON_CRITICAL` or `STANDARD` criticality workflows or steps carrying a signed *Autonomy Contract*; executes steps end-to-end (and any `POST_ACTION_VERIFICATION` step) as long as all deterministic and agentic ($\ge 0.85$) *Gates* pass, applying the declared `tie_break_policy` (`ONTOLOGY_AXIOM_FIRST`, `DEFER_AND_CONTINUE_WITH_ASSUMPTION`, or `PAUSE_AND_ESCALATE`).
  4. **Real Step Executors (Amendment A2 of 2026-10-28)**: JIT hydration feeds the executor resolved in `orcia.step_executors` (`AD-2` rule 3); injected context comes from `ContextSourcePort` (JSON, CAS, document) rather than local Markdown files (`DEC-CTX-01`).
