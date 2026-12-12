# Story 9.2 — Progressive Day 0 Onboarding Journey (`Accostage 1/6`), Anti-*First-User Takeover* Protection & Progressive Tier `1 Model → ≥ 2 Families AD-10`

- **Date**: 2026-10-31
- **Story / Sprint Key**: `9-2-parcours-d-accostage-progressif-jour-0-accostage-1-6-protecti` (`Epic 9`)
- **Author / Context**: Securing first access to `/welcome-setup` against concurrent takeovers (*First-User Takeover*) via exclusive lock `LOCK TABLE users IN EXCLUSIVE MODE` (`COUNT(*) FROM users == 0`) and bootstrap token `ORCIA_BOOTSTRAP_TOKEN` (`HTTP 403 ERR_INVALID_BOOTSTRAP_TOKEN` for `ORCIA_ENV != "local"`), enabling **Quick Trial Mode** from the very 1st configured LLM model followed by automatic unlocking of **Agentic Gates (`AD-10`)** as soon as a 2nd orthogonal family is added, and interactive `Accostage 1/6` progress banner (`Section 2`, `AD-10`, `AD-16`, `AD-19`).
- **Associated Commits**: `Story 9.2`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- On Day 0 on a fresh ORCIA instance (`COUNT(*) FROM users == 0`), two opposing risks threaten adoption:
  1. **Security risk (*First-User Takeover*)**: If two concurrent requests hit `/welcome-setup` simultaneously or if an instance exposed outside `local` (`ORCIA_ENV != "local"`) does not verify the bootstrap token `ORCIA_BOOTSTRAP_TOKEN`, an attacker could create the first `PLATFORM_ADMIN` account.
  2. **Day 0 cognitive friction risk**: Requiring $\ge 2$ orthogonal LLM model families upfront before even trying `Mon Assistant` blocks administrators who only have a single API key or a local `Ollama` instance. The system must allow **Quick Trial Mode** as soon as `1` model is configured (with a non-blocking amber warning `⚠️ 1 seule famille de modèles configurée — Ajoutez une 2e famille dans Configuration › Modèles IA pour activer les Gates Agentiques AD-10`), then unlock **Agentic Gates (`AD-10`)** once a 2nd distinct family is validated, while guiding the operator via the interactive **`Accostage 1/6`** banner.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_impact` on `repo: "ORCIA"`)**:
  - `ModelRouterService.evaluate_orthogonality` (`packages/orcia-core/src/orcia_core/bootstrap/models.py`): `risk: LOW`, `impactedCount: 1` (`enforce_orthogonality_gate`).
- **Refactoring & Line-Count Control Opportunities (`< 300 lines`)**:
  - Created a dedicated module `packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py` (`< 250 lines`) encapsulating:
    - `InvalidBootstrapTokenError` (`HTTP 403 ERR_INVALID_BOOTSTRAP_TOKEN`) and `FirstUserAlreadyInitializedError` (`HTTP 409 ERR_FIRST_USER_ALREADY_INITIALIZED`) registered in the RFC 9457 catalog (`orcia_kernel.errors`).
    - `ProgressiveDay0AccostageService` managing:
      - Atomic creation of the first `PLATFORM_ADMIN` (`LOCK TABLE users IN EXCLUSIVE MODE` + `COUNT(*) FROM users == 0` check + constant-time `hmac.compare_digest` check of `ORCIA_BOOTSTRAP_TOKEN` if `ORCIA_ENV != "local"`).
      - Evaluation of the progressive LLM tier (`UNCONFIGURED` $\rightarrow$ `QUICK_TRIAL_SINGLE_FAMILY` with amber badge $\rightarrow$ `FULL_ORTHOGONAL_AD10` with Agentic Gates unlocked).
      - Interactive progression from `Accostage 1/6` to `6/6` (6 Day 0 milestones).
  - Created the `@orcia/ui` primitive `ProgressiveDay0AccostageBanner.tsx` (`< 260 lines`) for `/welcome-setup` (3-step Welcome Wizard) and the `Accostage 1/6` banner in the `Cockpit`.

---

## 2. Implementation Plan

### 2.1 Business Core & SQL Concurrency (`packages/orcia-core/src/orcia_core/bootstrap/`)
- `packages/orcia-core/src/orcia_core/bootstrap/errors.py`:
  - Added `InvalidBootstrapTokenError` (`HTTP 403 ERR_INVALID_BOOTSTRAP_TOKEN`) and `FirstUserAlreadyInitializedError` (`HTTP 409 ERR_FIRST_USER_ALREADY_INITIALIZED`).
- `packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py`:
  - `ProgressiveDay0AccostageService` (in-memory + PostgreSQL 18 transactional execution `LOCK TABLE users IN EXCLUSIVE MODE`).

### 2.2 FastAPI Backend Layer & OpenAPI Contracts (`apps/api/`)
- `apps/api/src/orcia_api/schemas/bootstrap.py` & `apps/api/src/orcia_api/routers/bootstrap.py`:
  - `GET /api/v1/bootstrap/accostage-status`
  - `POST /api/v1/bootstrap/welcome-setup/first-admin`
  - `POST /api/v1/bootstrap/welcome-setup/progressive-llm`
- Regenerated the OpenAPI 3.1 SDK (`scripts/export_openapi.py` `0-diff`).

### 2.3 Design System (`@orcia/ui`) & Frontend (`apps/web/`)
- `packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx`:
  - Interactive `Accostage 1/6` banner (`Cockpit`), Quick Trial Mode amber badge (`1` family) vs Agentic Gates emerald badge (`>= 2 AD-10 families`), and 3-step Welcome Assistant (`/welcome-setup`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created & Modified
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/bootstrap/errors.py` | Modified | Added `InvalidBootstrapTokenError` (`403 ERR_INVALID_BOOTSTRAP_TOKEN`) & `FirstUserAlreadyInitializedError` (`409`) |
| `packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py` | Created | `ProgressiveDay0AccostageService` service (`LOCK TABLE users IN EXCLUSIVE MODE`, `ORCIA_BOOTSTRAP_TOKEN`, `1 Model -> >= 2 Families AD-10` tier & `Accostage 1/6`) |
| `apps/api/src/orcia_api/schemas/bootstrap.py` | Modified | HTTP/OpenAPI schemas for `/welcome-setup` and `Accostage 1/6` |
| `apps/api/src/orcia_api/routers/bootstrap.py` | Modified | `GET /accostage-status`, `POST /welcome-setup/first-admin`, and `POST /welcome-setup/progressive-llm` endpoints |
| `packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx` | Created | `@orcia/ui` primitive for the `Accostage 1/6` banner and 3-step Welcome Assistant |
| `tests/unit/test_epic_9_story_9_2_accostage_and_first_user.py` | Created | Unit & PG18 concurrency integration tests (`LOCK TABLE users IN EXCLUSIVE MODE`) |

### 3.2 Quantitative Results, Metrics & Quality
- **Test coverage**: `>= 90%` on `progressive_accostage.py` and `ProgressiveDay0AccostageBanner.tsx`.
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check .` & `.venv/bin/mypy --strict`: `0 errors`
  - `.venv/bin/lint-imports`: `0 broken`
  - `pnpm turbo run lint typecheck test`: `0 errors`

### 3.3 Validation & Testing Procedure (5 `AD-17` Layers)
- **Layer 1 (`pytest` + `Vitest`)**: Verified `ORCIA_BOOTSTRAP_TOKEN` (`ORCIA_ENV != "local"` -> `403 ERR_INVALID_BOOTSTRAP_TOKEN`), Quick Trial Mode (`1` model -> amber badge) then automatic unlocking of Agentic Gates (`>= 2 AD-10` families), and the `Accostage 1/6` banner.
- **Layer 2 (`testcontainers` PostgreSQL 18)**: Concurrent request test on an empty `users` table with `LOCK TABLE users IN EXCLUSIVE MODE` guaranteeing that only one first `PLATFORM_ADMIN` administrator is created.
- **Layer 3 (`OpenAPI 0-diff`)**: `scripts/export_openapi.py --check` (`0 diff`).
