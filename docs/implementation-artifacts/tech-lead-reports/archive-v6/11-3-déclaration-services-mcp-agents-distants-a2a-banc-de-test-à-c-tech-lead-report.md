# Tech Lead Report — Story 11.3: Guided Declaration of MCP Services / Servers & `@Agents Distants (MCP / A2A)`, Governed MCP Exposure (`/api/v1/mcp`) and 4-Step Hot Test Bench (`🔌`)

## 1. Needs Analysis & Tech Lead Impact Assessment

### 1.1 Context & Problem Statement
**Story 11.3** delivers two symmetric capabilities around the MCP and A2A protocols (`Principles M.1, M.2 & M.4`):
1. **4-Step Automatic Hot Test & Discovery Bench (`🔌`, `POST /api/v1/settings/connectors/test-and-discover`)**:
   - **Step 1 (`1. Réseau, TLS & Anti-SSRF`)**: DNS/TLS validation and blocking of any private IP, loopback, or cloud metadata address (`169.254.169.254`, `127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) not explicitly allowlisted;
   - **Step 2 (`2. Authentification`)**: Secret validation via `SecretProviderPort`; in **`Passthrough` (`AD-6`)** mode without an administrator's personal token, displays **`🟠 En attente de jeton utilisateur (Passthrough)`** (`WAITING_USER_PASSTHROUGH_TOKEN`), **without blocking the `Activer` button** as long as steps 1 and 3 are green (`can_activate = True`);
   - **Step 3 (`3. Découverte Automatique du Contrat`)**: Automatic classification of each discovered tool as **`👁️ Lecture seule`** (`READ_ONLY`) vs **`✍️ Écriture -> Action Staged obligatoire (AD-3)`** (`WRITE_STAGED_REQUIRED`);
   - **Step 4 (`4. 💬 Essai Rapide à Chaud (Dry-Run)`)**: Execution of a read-only test call bounded by a **strict `5 s` timeout**, a **maximum response size of `1 MB`** (`1_048_576` bytes), and traced under `actor_type: ADMIN_CONNECTION_TEST` (`run_id: null`), returning `_meta.usage` FinOps metrics.
2. **Governed MCP Exposure of Local Agents & `Mon Assistant` (`/api/v1/mcp/spaces/{ws_slug}`, `/api/v1/mcp/agents/{agent_slug}`)** under the **7 Hardware Security Locks (`Principle M.4`)**:
   - Scoped `pat_mcp_*` (`SHA-256`) validation;
   - Mandatory `Passthrough` identity (`AD-6`);
   - Intellectual property protection (`execute` $\neq$ `read`, full masking of Layer 1–4 `system_prompt`, `SecretRef`, and restricted `[S1]` snippets -> `[S1 · 🔒 Source restreinte]`);
   - Traversal of `🔒 AssistantHarness` & `PiiReversibleScrubber` + anti-phantom citation;
   - Sanctuarization of Human Anchors (`HTTP 422 ERR_HUMAN_ANCHOR_REQUIRED`) and Observer Mode (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`);
   - External mutations via `Action Staged` only;
   - `_meta.usage` FinOps quotas, `💻 Appelé via MCP (IDE)` badge, and `actor_type: MCP_IDE_CLIENT` trace.

### 1.2 GitNexus Impact Analysis
- `gitnexus_impact({target: "GovernedMcpServerService", direction: "upstream", repo: "ORCIA"})`: `risk: LOW`, `impactedCount: 1`.

---

## 2. Implementation Plan

### 2.1 Hexagonal Core (`packages/orcia-core`)
- `packages/orcia-core/src/orcia_core/orchestration/remote_test_bench_and_mcp_exposure.py`: `RemoteServiceTestBenchAndGovernedMcpService` implementing the 4-step test bench (Anti-SSRF, non-blocking Passthrough, `READ_ONLY` vs `WRITE_STAGED_REQUIRED` classification, Dry-Run `< 5 s` / `<= 1 MB` `ADMIN_CONNECTION_TEST`) and governed MCP exposure with its 7 hardware locks.

### 2.2 FastAPI Backend & OpenAPI SDK (`apps/api`)
- Schemas in `apps/api/src/orcia_api/schemas/epic11_mcp_test_bench.py` and endpoints in `apps/api/src/orcia_api/routers/epic11_mcp_and_test_bench.py`.

### 2.3 Direction C SPA Interface (`packages/ui`)
- `@orcia/ui` primitive `RemoteServiceTestBenchAndMcpExposureView.tsx` (`remote-service-test-bench`) displaying the 4 real-time steps, the `🟠 En attente de jeton utilisateur (Passthrough)` badge, the `🔌 Exposer en MCP` toggle, and the 7 hardware locks.

---

## 3. Summary of Changes & Results

| File | Action | Role |
|---|---|---|
| `packages/orcia-core/src/orcia_core/orchestration/remote_test_bench_and_mcp_exposure.py` | Created | 4-step test bench & Governed MCP server (7 hardware locks) |
| `apps/api/src/orcia_api/schemas/epic11_mcp_test_bench.py` | Created | Story 11.3 OpenAPI 3.1 schemas |
| `apps/api/src/orcia_api/routers/epic11_mcp_and_test_bench.py` | Created | `/api/v1/settings/connectors/test-and-discover` & `/api/v1/mcp/*` endpoints |
| `packages/ui/src/primitives/RemoteServiceTestBenchAndMcpExposureView.tsx` | Created | `@orcia/ui` Direction C primitive (`remote-service-test-bench`) |
| `tests/unit/test_epic_11_story_11_3_test_bench_and_mcp_exposure.py` | Created | Unit & FastAPI API contract tests |
| `tests/integration/test_story_11_3_mcp_and_test_bench_postgres18_redis.py` | Created | Real PG18 + Redis 7.4 `testcontainers` integration tests |
