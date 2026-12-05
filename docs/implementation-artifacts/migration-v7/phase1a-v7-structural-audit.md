# BMAD v7 Migration — Phase 1A Virgin Install & Structural Audit

- **Date:** 2026-12-05
- **Worktree:** `/home/romain/Documents/Projects/ORCIA-bmad-v7` (`chore/bmad-v7-cleanroom`)
- **Installed Package / Version:** `bmad-method@7.2.0` (`core-tools` 7.2.0 + `method` 7.2.0)
- **Install Command:** `npx --yes bmad-method install -m method -t antigravity -y`

---

## 1. Installed Footprint & C0 Surface

### 1.1 Installation Paths & Status Verification

- **Tool target (`--list-tools`):** `antigravity` -> `.agents/skills` (also `antigravity-cli` -> `.agents/skills`, `universal` -> `.agents/skills`).
- **Installed directories:**
  - `.agents/skills/`: **26** directories (**2,697,199 B** total, `0` symlinks — real copied files):
    - 11 `core-tools` skills (`bmad`, `bmad-advanced-elicitation`, `bmad-brainstorming`, `bmad-customize`, `bmad-deep-recon`, `bmad-facilitate`, `bmad-forge-idea`, `bmad-ingest`, `bmad-party-mode`, `bmad-review`, `bmad-shard-pro`)
    - 13 `method` skills (`bmad-agent-analyst`, `bmad-agent-architect`, `bmad-agent-dev`, `bmad-agent-pm`, `bmad-agent-po`, `bmad-agent-ux-designer`, `bmad-build`, `bmad-build-auto`, `bmad-code-review`, `bmad-project-context`, `bmad-qa-generate-e2e-tests`, `bmad-retrospective`, `bmad-walkthrough`)
    - 2 module record folders (`bmod-core-tools`, `bmod-method`)
  - `.agent/skills/`: **3** retained non-BMAD directories (`gitnexus-cli`, `gitnexus-debugging`, `gitnexus-impact-analysis`), untouched.
  - `_bmad/`: **582,641 B** total, `0` symlinks, initialized by `bmad setup`:
    - `_bmad/config.toml` (156 B)
    - `_bmad/scripts/` (12 shared Python scripts from `bmad/scripts/`)
    - `_bmad/method/scripts/` (`frontmatter.py`, `spec_lint.py`, `tickets.py`)
    - `_bmad/custom/.gitignore` (`*.user.toml`)
    - `_bmad/render/.gitignore` (`*` / `!.gitignore`)
  - `skills-lock.json`: generated at repo root (**8,355 B**).
- **Antigravity discovery confirmation:** Confirmed in builtin `agy-customizations/SKILL.md` that Antigravity discovers workspace skills under both `.agents/skills/*/SKILL.md` and `.agent/skills/*/SKILL.md`.
- **`npx --yes bmad-method status` output (post-setup, exit 0):**
  ```text
  Everything the modules ask for is in place.
  BMad Core Tools 7.2.0, skills installed: 11
  BMad Method 7.2.0, skills installed: 13
  ```

### 1.2 Installed Skills Surface (C0 Frontmatter Discovery Footprint)

| Root | Skill Directory | `SKILL.md` (B) | Frontmatter `description` (B) |
| --- | --- | ---: | ---: |
| `.agents/skills` | `bmad` | 5,585 | 648 |
| `.agents/skills` | `bmad-advanced-elicitation` | 8,448 | 268 |
| `.agents/skills` | `bmad-agent-analyst` | 6,222 | 362 |
| `.agents/skills` | `bmad-agent-architect` | 7,963 | 497 |
| `.agents/skills` | `bmad-agent-dev` | 1,485 | 380 |
| `.agents/skills` | `bmad-agent-pm` | 6,811 | 213 |
| `.agents/skills` | `bmad-agent-po` | 1,921 | 802 |
| `.agents/skills` | `bmad-agent-ux-designer` | 9,148 | 379 |
| `.agents/skills` | `bmad-brainstorming` | 10,311 | 133 |
| `.agents/skills` | `bmad-build` | 1,839 | 461 |
| `.agents/skills` | `bmad-build-auto` | 1,558 | 175 |
| `.agents/skills` | `bmad-code-review` | 1,685 | 168 |
| `.agents/skills` | `bmad-customize` | 6,892 | 572 |
| `.agents/skills` | `bmad-deep-recon` | 11,300 | 454 |
| `.agents/skills` | `bmad-facilitate` | 14,743 | 172 |
| `.agents/skills` | `bmad-forge-idea` | 11,724 | 352 |
| `.agents/skills` | `bmad-ingest` | 7,422 | 236 |
| `.agents/skills` | `bmad-party-mode` | 11,086 | 296 |
| `.agents/skills` | `bmad-project-context` | 14,009 | 200 |
| `.agents/skills` | `bmad-qa-generate-e2e-tests` | 1,419 | 315 |
| `.agents/skills` | `bmad-retrospective` | 1,447 | 351 |
| `.agents/skills` | `bmad-review` | 9,909 | 528 |
| `.agents/skills` | `bmad-shard-pro` | 7,589 | 252 |
| `.agents/skills` | `bmad-walkthrough` | 1,175 | 82 |
| `.agents/skills` | `bmod-core-tools` | 287 | 48 |
| `.agents/skills` | `bmod-method` | 275 | 48 |
| **Subtotal (BMAD v7)** | **26 directories** | **162,253** | **8,392** |
| `.agent/skills` | `gitnexus-cli` | 8,280 | 223 |
| `.agent/skills` | `gitnexus-debugging` | 5,222 | 170 |
| `.agent/skills` | `gitnexus-impact-analysis` | 7,038 | 200 |
| **Combined Workspace** | **29 directories** | **182,793** | **8,985** |

### 1.3 Comparison Against v6.12 Baseline (`phase0-baseline.md`)

| Surface | v6.12 Pre-Purge Baseline | Post-Purge + Virgin v7.2.0 |
| --- | --- | --- |
| Active BMAD skills | 9 in `.agent/skills/bmad-*` | 26 in `.agents/skills/` (24 skills + 2 `bmod-*`) |
| Archived BMAD skills | 25 in `.bmad-archive/skills/` | 0 (removed) |
| `.agents/rules/` BMAD files | `bmad-model-routing.md` (4,439 B) | 0 |
| `.agents/agents/` BMAD files | 4 subagent `.md` files (7,138 B) | 0 |
| Custom TOML overrides | 8 files in `.agents/bmad-custom/` (12,979 B) | 0 custom overrides (`_bmad/custom/` virgin) |
| Custom agent playbooks | 4 files (`orchestrator/architect/coder/fixer.md`, 22,713 B) | 0 (purged; `GOVERNANCE-SSOT.md` + `layers/*.md` retained) |
| Always-on instructions | `AGENTS.md` (3,685 B) + `CLAUDE.md` (956 B) | `AGENTS.md` (3,394 B) + `CLAUDE.md` (616 B) |
| Runtime `_bmad/` | Local gitignored copy + worktree symlinks | Git-tracked `_bmad/` (582,641 B) + `skills-lock.json` (8,355 B) |

---

## 2. Configuration & Rules Schema

### 2.1 Central Config (`_bmad/config.toml`, `_bmad/custom/config.toml`, `config.user.toml`)

Generated virgin `_bmad/config.toml`:
```toml
[core]
project_name = "ORCIA"
output_folder = "{project-root}/_bmad-output"

[modules.core-tools]
design_system = ""

[modules.method]
repo_topology = "monorepo"
```
(Note: `communication_language` is no longer a v7 core key; `migrate_v6.py` lists `("core", "communication_language")` as a stale v6 key.)

Per `_bmad/scripts/config_utils.py` (`central_config_layers_for_roots`) and `bmad-customize/references/central-and-rules.md`, effective central config merges **4 layers** (lowest -> highest):
1. Shipped module `[bmod.config_defaults]`
2. `{project-root}/_bmad/config.toml` (setup-owned; never hand-edited via `bmad-customize`)
3. `{project-root}/_bmad/custom/config.toml` (committed team overrides)
4. `{project-root}/_bmad/custom/config.user.toml` (gitignored personal overrides; falls back read-only to main checkout in a linked git worktree)

Allowed top-level tables in `_bmad/custom/config*.toml`: `[core]` and `[modules.<code>]`.
Allowed `[core]` keys (`_CORE_CONFIG_KEYS`, `config_utils.py:51-63`):
- `project_name` (`str`)
- `output_folder` (`str`)
- `active_initiative` (`str`)
- `standalone` (`bool` — disables outer workspace inheritance)
- `models` (table — see §3)
- `capabilities` (table — see §3)
- `tooling` (table)
- `knowledge_sources` (keyed subtables `[core.knowledge_sources.<id>]` with `kind`, `target`, `tool`, `scope`, `guidance`, `mode`)
- `artifact_destinations` (keyed subtables `[core.artifact_destinations.<id>]` with `kind`, `target`, `for`, `tool`, `format`, `mode`, `guidance`)

### 2.2 Per-Skill Overrides & Cross-Skill Rules (`_bmad/custom/rules.toml`)

Per `_bmad/scripts/config_utils.py` (`load_customization_for_roots`, lines 1450-1496), per-skill customization merges **5 layers** (lowest -> highest):
1. `<skill-dir>/customize.toml`
2. `_bmad/custom/rules.toml` (matching `[[rules]]` entries)
3. `_bmad/custom/<skill>.toml` (team override)
4. `_bmad/custom/rules.user.toml` (matching `[[rules]]` entries; worktree fallback supported)
5. `_bmad/custom/<skill>.user.toml` (personal override; worktree fallback supported)

**Merge semantics:** scalars replace; tables merge recursively by key (open `{}` subtables accept user keys); arrays of tables with `code` or `id` merge by key (matching replaces, new appends); other lists (`persistent_facts`, `activation_steps_prepend`, `activation_steps_append`, `principles`, `on_complete`, `template_libraries`) append.

**`rules.toml` / `rules.user.toml` schema (`_parse_rules_data`, lines 1254-1298):**
- Top-level key: `[[rules]]` array of tables only.
- Entry fields (`_RULE_ENTRY_FIELDS`):
  - `id` (optional unique `str`)
  - `match` (`str` or non-empty `list[str]` of globs matched against skill directory name; defaults to `"*"`)
  - `surface` (optional `"agent"` or `"workflow"`)
  - `[rules.agent]` and/or `[rules.workflow]` tables.
- Keys absent from a matched skill's shipped `customize.toml` (outside open `{}` tables) are skipped at runtime and reported as warnings by `resolve_customization.py --check`.
- Reserved filenames in `_bmad/custom/`: `config.toml`, `config.user.toml`, `bmad-state.user.toml`, `rules.toml`, `rules.user.toml`.

### 2.3 Global `~/.bmad/` Check

- `/home/romain/.bmad` **does not exist** on this host.
- Searching all files under `.agents/skills/` and `_bmad/` confirms **zero references** to `~/.bmad/`. BMAD v7.2 stores all configuration and state project-locally under `_bmad/`.

---

## 3. Model Tier & Capabilities Config (Critical for Q-03)

### 3.1 Native v7.2 Central Schema (`config_utils.py`, `detect_env.py`, `resolve_config.py`, `model-catalog.toml`)

BMAD v7.2 includes a deterministic model-tier and capabilities subsystem in core scripts:
- **Tiers (`MODEL_TIERS`):** `("quick", "standard", "deep", "router")`.
- **Central config blocks:**
  - `[core.models]` (and optional per-harness `[core.models.<harness>]`, e.g. `[core.models.antigravity]` + `seen_models = [...]`): each tier accepts a string (optionally `|`-delimited), `{ model = "...", tool = "..." }`, or a list of ordered preference entries. Fallback chain (`resolve_models`, `config_utils.py:2329-2335`): `quick`/`deep`/`router` empty -> `standard` -> `[]` (active session model).
  - `[core.capabilities]` (and optional `[core.capabilities.<harness>]`): `subagents` (`bool`), `inline_visuals` (`bool`), `computer_use` (`{ enabled, tool }`), `browser_interaction` (`{ enabled, provider }`).
  - `[core.tooling]`: `ignore`, `preferred`, `clis`, `deep_research`, `media`, `external_services`.
- **Curated catalog:** `.agents/skills/bmad/assets/model-catalog.toml` (`schema_version = 1`) maps public model families to tiers (`router`, `quick`, `standard`, `deep`), including Google Gemini entries (`gemini-decision` -> `router`; `gemini-hydrogen`/`gemini-argon`/`gemini-flash` -> `quick`; `gemini-neon` -> `standard`; `gemini-carbon`/`gemini-pro` -> `deep`).
- **Live resolution on virgin install:**
  `.venv/bin/python _bmad/scripts/resolve_config.py --project-root . --root .agents/skills --resolve-models --resolve-capabilities --harness antigravity` returns `configured: false`, all tiers `[]`, `subagents: null`, `inline_visuals: null`.

### 3.2 Actual Usage in `method` Skills (Gap Analysis for Q-03)

- **No `customize.toml` model-tier keys in build/review skills:** Scanning every `customize.toml` across all 24 installed skills confirms that `bmad-build`, `bmad-build-auto`, `bmad-review`, and `bmad-code-review` declare **zero** model, tier, effort, or capability fields. (`bmad-deep-recon/customize.toml` is the sole skill declaring `subagents = ""` and `subagent_models = []`.)
- **No `resolve_config.py --resolve-models` calls in `method`:** None of `bmad-build`, `bmad-build-auto`, `bmad-review`, or `bmad-code-review` invoke `--resolve-models` or `--resolve-capabilities`.
- **Explicit same-model rule in review steps:**
  - `.agents/skills/bmad-build/step-04-review.md:11`: *"All review subagents must run at the same model capability as the current session."*
  - `.agents/skills/bmad-build-auto/step-04-review.md:13`: *"All review subagents must run at the same model capability as the current session."*
  - `.agents/skills/bmad-code-review/step-02-review.md:9`: *"All review subagents must run at the same model capability as the current session."*
  - `.agents/skills/bmad-build/step-oneshot.md:15`: *"Review subagents must use the same model level as this session."*
- **Supported hook for custom model routing:** In `bmad-build/customize.toml` and `bmad-build-auto/customize.toml`, `implementation_handoff` and `[[workflow.quick_lenses]]` / `[[workflow.thorough_lenses]]` `instruction` strings are explicitly documented as the override mechanism to run a different model or external tool.

---

## 4. Build & Review Mechanics (Critical for Q-02 & T-D3)

### 4.1 `bmad-build` & `bmad-build-auto` `customize.toml` Surface

Both `.agents/skills/bmad-build/customize.toml` and `.agents/skills/bmad-build-auto/customize.toml` expose `[workflow]` with identical defaults (except `open_plan = ""`, present only in `bmad-build`):
- `activation_steps_prepend = []`
- `activation_steps_append = []`
- `persistent_facts = []`
- `route = "auto"` (`"oneshot" | "full" | "auto"`)
- `route_selection = """..."""` (`<= 100` LOC -> `oneshot`, else `full`; `> 5` non-mechanical files -> consider `full`)
- `on_complete = ""`
- `open_plan = ""` (`bmad-build` only)
- `implementation_handoff = """Launch a subagent with no prior conversation context..."""` (substitutes `{plan_file}`)
- `review = "quick"` (`"none" | "quick" | "thorough" | "auto"`)
- `[[workflow.quick_lenses]]`: `id = "quick"` (`name = "Quick"`)
- `[[workflow.thorough_lenses]]`:
  1. `id = "blind-hunter"` (`N = min(floor(sqrt(kB) + 1), 10)` floor)
  2. `id = "edge-case-hunter"` (loads `{skill-root}/review-prompts/edge-case-hunter.md` + `{claims_file}`)
  3. `id = "verification-gap"` (loads `{skill-root}/review-prompts/verification-gap.md` + `{verbatim_intent}`)
  4. `id = "intent-alignment"` (audits `{verbatim_intent}` vs `{diff_file}`)

### 4.2 Exact Answer to Q-02 (`review_loop_iteration` Cap)

- **Location & enforcement:**
  - `bmad-build/plan-template.md:14` and `bmad-build-auto/plan-template.md:14` initialize frontmatter `review_loop_iteration: 0`.
  - `.agents/skills/bmad-build/step-04-review.md:84`:
    > *"Before each loopback, read `{plan_file}` frontmatter `review_loop_iteration` (missing means `0`), increment it by 1, and write it back. If it exceeds 5, HALT and escalate to the human."*
  - `.agents/skills/bmad-build-auto/step-04-review.md:107`:
    > *"Before each bad_plan loopback, read `{plan_file}` frontmatter `review_loop_iteration` (missing means `0`), increment it by 1, and write it back. If it exceeds 5, append the triage-log entry for this pass, then HALT with status `blocked` and blocking condition `review repair loop exceeded 5 iterations (non-convergence)`."*
- **Is it configurable via TOML?** **No.** Neither `bmad-build/customize.toml`, `bmad-build-auto/customize.toml`, nor `_bmad/config.toml` exposes any loop-limit key, and `resolve_customization.py` / `render_skill.py` reject undeclared keys in `<skill>.toml` and skip them in `rules.toml`. Changing the cap without editing shipped skill files can only be done via prompt directives in `activation_steps_append` or `persistent_facts` (in `rules.toml` or `bmad-build*.toml`), or via a custom skill.

### 4.3 `bmad-review` Diff Handling & Lenses

- **Diff & claims staging (`bmad-review/SKILL.md:33`):** Stages diffs once to a uniquely-named temp file (`{diff_file}`) in the system temp directory (branch diff vs merge-base; uncommitted work includes untracked files) and stages `{claims_file}` separately so only `edge-case-hunter` reads it. Classifies content as `code` or `docs`. (In `bmad-build` / `bmad-build-auto` / `bmad-code-review`, `{diff_file}` diffs everything since `baseline_revision`, untracked included, without running `git add`.)
- **Lens execution (`bmad-review/customize.toml:107-141`):** `[[workflow.lenses]]` keyed by `code`:
  - `adversarial` (`applies_to = "any"`, `when = "always"`, requires >= 10 concrete findings)
  - `edge-case-hunter` (`applies_to = "any"`, behavioral content)
  - `verification-gap` (`applies_to = "code"`, inside repo with tests)
  - `structure` (`applies_to = "docs"`)
  - `prose` (`applies_to = "docs"`, `after = "structure"` — runs sequentially after `structure` finishes)
- **Output (`bmad-review/SKILL.md:40-54`):** Canonical JSON fields (`lens`, `location`, `trigger_condition`, `guard_snippet`, `potential_consequence`) and/or Markdown (`output_format = "both"` by default; `report_path = ""`).

---

## 5. Tickets & Module System (Prep for Phases 2–3)

### 5.1 `_bmad/method/scripts/tickets.py` Subcommands & Tree Schema

- **Subcommands (11):** `next`, `status`, `trace`, `find`, `body`, `pull`, `mark`, `mirror`, `note`, `add`, `move`.
- **Directory layout (`tickets.py:13-22, 192-218`):**
  - Container folder (`program-<slug>/`, `initiative-<slug>/`, `epic-<slug>/`) holds `<type>-<slug>.md` at top level and its breakdown inside `<container>/tickets/`: `tickets.toml`, child containers (`initiative-*` or `epic-*`), leaf files (`story-<slug>.md`, `spike-<slug>.md`, `bug-<slug>.md`), and plan files.
  - `backlog/` has no container `.md` and holds leaf files and plans directly.
- **`tickets.toml` schema (`bmad-agent-po/assets/tickets-template.toml`):**
  - Optional top-level `next_id = <int>` (set by `move` to prevent ID reuse).
  - One table array kind per file: `[[initiative]]`, `[[epic]]`, or `[[entry]]`.
  - `[[entry]]` keys: `id`, `type` (`story|spike|bug`), `title`, `description`, `verify`, `covers`, `okrs`, `invariants`, `context`, `after`, `hitl`, `risk` (`low|medium|high`), `estimate`, `unknown`, `references`, `notes`, `refine`, `plan_checkpoint`, `done_checkpoint`.
- **Plan & status contract:**
  - Plan filenames use a **single hyphen**: `<leaf stem>-plan.md` (e.g., `story-shoppers-build-a-cart-plan.md`, verified at `tickets.py:2786, 2822` and `bmad-agent-po/workflow.md:118-119`), NOT `--plan.md`.
  - `status` (`draft`, `ready-for-dev`, `in-progress`, `in-review`, `built`, `done`, `blocked`, `dropped`) lives **only** in the plan's frontmatter (`tickets.py mark`), never in leaf files (`tracker_status` lives in leaf files via `mirror`).

### 5.2 `bmod.toml` Module Manifest Schema (`bmod_utils.py`, `validate_manifests.py`)

- **Module record skill (`bmod-<code>/bmod.toml`) `[bmod]` keys:**
  - Required: `code`, `version` (semver), `update_source` (`github:`, `https://`, `file:`, or `plugin:`).
  - Optional: `skills` (`list[str]`), `required_skills`, `recommended_skills`, `scripts` (`list[str]` under `scripts/...`, copied into `_bmad/<code>/scripts/` by `setup.py`), `knowledge` (`[{ path, skills }]`), `pre_install_message`, `post_install_message`, `changelog_url`, `tour_highlights`, `[bmod.config_defaults]` (flattened to `[modules.<code>]`), `[[bmod.config_questions]]` (`key`, `prompt`, `default`, optional `scope = "team"|"user"`).
- **Member skill (`<skill>/bmod.toml`) `[skill]` keys:**
  - `bmod` (`"bmod-<code>"`), `source`, optional `scripts`, `required_skills`, `recommended_skills`, `[skill.help]` (`persona`, `phase`, `when`, `not_when`, `writes`, `after`).

---

## 6. Worktree Interaction Check

### 6.1 How v7.2 Resolves `_bmad/` in a Linked Git Worktree

- `config_utils.py` (`_find_worktree_roots`, `find_project_root`, `_resolve_personal_custom_file`) performs pure-filesystem discovery (zero git subprocesses):
  1. Walks upward from CWD looking for `_bmad/`.
  2. If absent locally in a linked worktree, reads `.git` (`gitdir:`) -> `commondir` to locate the main checkout and searches upward from `main_root`.
  3. Checks `git config bmad.workspace` (unless `core.standalone = true` or `--no-workspace`).
  4. For personal files (`config.user.toml`, `rules.user.toml`, `<skill>.user.toml`), if absent in `$WORKTREE/_bmad/custom/`, automatically falls back read-only to `$MAIN_ROOT/_bmad/custom/<file>` (`worktree_fallback_custom_file_path`).
- **Live observation:** Running `resolve_config.py --project-root . --check` inside `ORCIA-bmad-v7` automatically resolved `checked_files: ["/home/romain/Documents/Projects/ORCIA/_bmad/custom/config.user.toml"]` because `ORCIA-bmad-v7/_bmad/custom/config.user.toml` did not exist yet.

### 6.2 Required Updates for `scripts/init_worktree.sh` (Deferred to Phase 2/3)

Once `_bmad/` is Git-tracked (per Q-01) and `.agents/bmad-custom` is gone:
1. **Remove main-checkout `.agents/bmad-custom` migration/symlink logic** (`scripts/init_worktree.sh:25-40`).
2. **Remove `_bmad/*` and `_bmad/custom` directory symlinking in worktree mode** (`scripts/init_worktree.sh:148-165`): git worktrees now check out `_bmad/` (`config.toml`, `scripts/`, `method/`, `custom/*.toml`) directly from Git; replacing `$ROOT/_bmad/*` or `$ROOT/_bmad/custom` with symlinks to `$MAIN_ROOT` would break Git tracking and dirty the worktree.
3. **Personal `*.user.toml` handling:** Either rely on v7.2's built-in read-only fallback (`worktree_fallback_custom_file_path`) or symlink *only* untracked `$MAIN_ROOT/_bmad/custom/*.user.toml` files into `$ROOT/_bmad/custom/`.
4. **Add `core.standalone = true` consideration (optional):** If worktrees or outer parent folders ever hold another `_bmad/`, `core.standalone = true` in `_bmad/custom/config.toml` prevents unintended outer-workspace inheritance.
