# Tech Lead Analysis & Implementation Report — Story 10.4: Thematic Folders (`📁 Dossiers`), Layer 5 Memory Continuity, Collaborative Sharing (`🔒 Privé | 👥 Partagé | 📦 Espace`) & Redis Turn Lock

- **Story Key**: `10-4-dossiers-thématiques-continuité-mémoire-couche-5-partage-verr`
- **Epic**: Epic 10 — All-in-One `Mon Assistant` Experience (`AD-15`, `AD-4`, `AD-6`, `AD-21`)
- **Date**: `2026-10-31`
- **Author**: Antigravity (Tech Lead / Senior Dev)
- **Status**: `done`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Coding)

### 1.1 Business Context & Problem Statement (`epics.md`, `ARCHITECTURE-SPINE.md`, `DESIGN.md`)
An enterprise conversational assistant loses 80% of its value if every new discussion starts from a blank slate or if two team members cannot co-build a scoping document in the same thematic folder without overwriting each other or accidentally sharing their personal access tokens (`Passthrough OIDC/PAT`).

**Story 10.4** closes **Epic 10** by equipping `Mon Assistant` with:
1. **Clean 3-tab organization (`Principle K.6`, Component 15)**:
   - `💬 Discussion active` (with `📁 Dossier : [Nom] ⌄` selector pill and `📌 Notes du dossier` drawer),
   - `📁 Dossiers (N)` (grid of the Workspace's thematic folders),
   - `🕘 Historique & Recherche` (cross-cutting search across discussions, folders, and artifact cards).
2. **Automatic Layer 5 memory continuity (`AD-15`) & 1-click Process Bridge**:
   - Every discussion attached to a `📁 Dossier` (e.g., `📁 Refonte Tunnel Checkout`) automatically injects into **Layer 5 (`5_UTILISATEUR / DOSSIER`)**:
     - decisions pinned in `📌 Notes du dossier`,
     - folder attachments and artifact drafts (`@draft`),
     - consolidated summaries of previous discussions in the same folder.
   - The **`☍ Lancer un Processus à partir de ce dossier →`** button pre-populates a Process `Workflow Contract` in 1 click (in particular the **Week 1 Pilot Workflow `orcia://pack-sdlc/workflows/ticket-to-tech-spec`**) with the folder's consolidated synthesis, pinned notes, and `[S1..Sn]` evidence.
3. **3-level collaborative sharing strictly confined to the current Workspace (`AD-21`)**:
   - `PRIVATE` (`🔒 Privé`, default),
   - `SHARED_SELECTED` (`👥 Partagé avec des collègues choisis` within the Workspace as `READ_ONLY` `👁️ Lecture seule` or `CO_CONTRIBUTOR` `✍️ Co-contributeur`),
   - `WORKSPACE_OPEN` (`📦 Ouvert à tout l'Espace`),
   - Strict rejection (`HTTP 403 ERR_SCOPE_ACCESS_DENIED`) of any attempt to share with a user outside the current Workspace (`workspace_id`),
   - Explicit preventive warning in the sharing modal whenever the folder or discussion references restricted sources (`🔒 Source restreinte` filtered per reader via Story 10.3).
4. **Lightweight Redis turn lock & strict per-message-author `Passthrough` isolation (`AD-6`)**:
   - When a **Co-contributor (`✍️`)** sends a message in a shared discussion, the engine atomically acquires the Redis lock **`SET lock:thread:<thread_id> <user_id> NX EX 60`** (`HTTP 409 ERR_THREAD_TURN_LOCK_HELD` if a peer is already querying the assistant),
   - Streams the **`✍️ {Prénom} interroge l'assistant...`** indicator in real time via SSE,
   - Executes all external connectors and MCP tools exclusively under the **personal `Passthrough` identity of the current message's author** (`author_passthrough_user_id = sender.id`, never the folder's original creator token).

### 1.2 GitNexus Impact Analysis
- `gitnexus_impact({target: "AssistantCitationAndV5GuardService", direction: "upstream", repo: "ORCIA"})`: `0` broken callers (`risk: LOW`).
- Creation of a dedicated module `packages/orcia-core/src/orcia_core/orchestration/assistant_folders_and_sharing.py` (`< 380` lines) strictly adhering to `AD-19` (`0` framework imports in `orcia_core`).

### 1.3 Refactoring Opportunities & Technical Debt
- Direct reuse of `ThreadTurnLockHeldError` (`ERR_THREAD_TURN_LOCK_HELD`, HTTP 409) and `ScopeAccessDeniedError` (`ERR_SCOPE_ACCESS_DENIED`, HTTP 403) already declared in `orcia_core.orchestration.errors`.
- No residual technical debt in Epic 10.

---

## 2. Implementation Plan

### 2.1 Alembic Migration (`0025_story_10_4_assistant_folders_and_threads.py`)
- Creation of PostgreSQL 18 tables (`UUIDv7` primary keys, idempotent raw SQL with `upgrade()` / `downgrade()`):
  - `assistant_folders` (`folder_id`, `workspace_id`, `owner_user_id`, `title`, `pinned_notes_markdown`, `visibility_mode` `CHECK IN ('PRIVATE', 'SHARED_SELECTED', 'WORKSPACE_OPEN')`, `consolidated_summary`, `has_restricted_sources`, `created_at`, `updated_at`),
  - `assistant_threads` (`thread_id`, `workspace_id`, `folder_id`, `creator_user_id`, `title`, `thread_summary`, `turn_count`, `last_author_user_id`, `last_author_passthrough_identity`, `created_at`, `updated_at`),
  - `assistant_folder_shares` (`share_id`, `folder_id`, `workspace_id`, `grantee_user_id`, `access_role` `CHECK IN ('READ_ONLY', 'CO_CONTRIBUTOR')`, `created_at`).

### 2.2 Hexagonal Core (`packages/orcia-core/src/orcia_core/orchestration/assistant_folders_and_sharing.py`)
- `AssistantFoldersAndSharingService`:
  - `create_or_update_folder(...)`: creation/update of `📁 Dossier`, pinning of `📌 Notes du dossier` and attachments.
  - `build_layer5_folder_memory_injection(...)`: deterministic assembly of **Layer 5 (`AD-15`)** injecting pinned notes, `@draft` artifacts, and consolidated summaries from prior discussions in the folder.
  - `prepare_workflow_launch_from_folder(...)`: 1-click pre-filling of a Process input contract (`orcia://pack-sdlc/workflows/ticket-to-tech-spec` by default) from the folder.
  - `configure_folder_sharing(...)`: management of the 3 visibility levels (`PRIVATE`, `SHARED_SELECTED`, `WORKSPACE_OPEN`), strict confinement to members of the current Workspace, and generation of the preventive warning on restricted sources.
  - `send_collaborative_thread_turn(...)`: atomic acquisition of the Redis turn lock `SET lock:thread:<thread_id> <user_id> NX EX 60`, emission of the SSE indicator `✍️ {Prénom} interroge l'assistant...`, and execution under the personal `Passthrough` identity of the message author (`AD-6`).
  - `search_history(...)`: search across the 3rd tab `🕘 Historique & Recherche` (discussions, folders, artifacts).

### 2.3 FastAPI Backend & OpenAPI SDK (`apps/api`)
- New endpoints in `apps/api/src/orcia_api/routers/epic10_assistant.py`:
  - `POST /api/v1/assistant/folders`
  - `POST /api/v1/assistant/folders/{folder_id}/share`
  - `POST /api/v1/assistant/folders/{folder_id}/launch-process`
  - `POST /api/v1/assistant/threads/{thread_id}/turns`
  - `GET /api/v1/assistant/workspaces/{workspace_id}/overview`

### 2.4 `@orcia/ui` SPA Interface (`packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx`)
- Direction C component implementing the 3 tabs (`💬 Discussion active` with `📁 Dossier ⌄` pill and `📌 Notes du dossier`, `📁 Dossiers (N)` with `☍ Lancer un Processus à partir de ce dossier →` button, `🕘 Historique & Recherche`), the 3-level sharing modal with restricted-source alert, and the real-time banner `✍️ {Prénom} interroge l'assistant...`.

---

## 3. Summary of Changes & Results

### 3.1 Created / Modified Files
| File | Action | Role |
| :--- | :--- | :--- |
| `infra/migrations/versions/0025_story_10_4_assistant_folders_and_threads.py` | Created | PG18 tables `assistant_folders`, `assistant_threads`, `assistant_folder_shares` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_folders_and_sharing.py` | Created | `AssistantFoldersAndSharingService` (Layer 5, sharing, Redis `NX EX 60` lock, `Passthrough`) |
| `apps/api/src/orcia_api/schemas/assistant.py` | Modified | Pydantic v2 schemas for Story 10.4 |
| `apps/api/src/orcia_api/dependencies.py` | Modified | Injection `get_assistant_folders_and_sharing_service` |
| `apps/api/src/orcia_api/routers/epic10_assistant.py` | Modified | Story 10.4 REST routes |
| `packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx` | Created | Direction C UI primitive (3 tabs + sharing + turn lock) |
| `packages/ui/src/__tests__/epic10-assistant.test.tsx` | Modified | Story 10.4 Vitest tests |
| `tests/unit/test_epic_10_story_10_4_folders_and_sharing.py` | Created | Story 10.4 unit & API tests |
| `tests/integration/test_story_10_4_folders_and_turn_lock_postgres18_redis.py` | Created | Real PG18 + Redis 7.4 `testcontainers` integration tests |

### 3.2 5-Layer Test Validation (`AD-17`) & Boundaries (`AD-19`)
- `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **PASS (`0` errors)**
- `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: **PASS (`0` issues)**
- `.venv/bin/lint-imports`: **PASS (`8 kept, 0 broken`)**
- `.venv/bin/pytest` (unit + PG18 & Redis 7.4 `testcontainers` integration): **PASS**
- `pnpm turbo run lint typecheck test`: **PASS**
