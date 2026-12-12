## Epic 15: Architectural Simplification of Packs & Connectors (`packages/orcia-connectors`, Merging `orcia-kernel` into `orcia-core` & 100% Declarative Packs `packs/<domain>/`) (`specs/epic-10-packs-simplification/`)

Radically simplify the backend Python architecture around **2 single Python packages** in `packages/` (`packages/orcia-core` absorbing `orcia-kernel` into `orcia_core.kernel`, and `packages/orcia-connectors` unifying Jira, Confluence, Git, SQL, and MCP behind the 4-method `OrciaConnectorProtocol`) and convert all domain Packs into **100% declarative bundles (YAML + Markdown, zero Python/React code)** under `packs/sdlc/` and `packs/orcia-docs/`.

### Story 15.1: Creation of `packages/orcia-connectors` (`OrciaConnectorProtocol`) & Merging `orcia-kernel` into `orcia-core` (`TASK-01`)
- **CA-15.1.1 (Single 4-Method Contract)**: `OrciaConnectorProtocol` (`healthcheck`, `read`, `preview_write`, `execute_write`) and adapters `atlassian_jira.py`, `atlassian_confluence.py`, `git_provider.py`, `sql_readonly.py`, `mcp_client_bridge.py` verifying the `SignedApprovalToken` signature from the *Permission Broker*.
- **CA-15.1.2 (2 Single Python Packages in `packages/`)**: Absorption of `packages/orcia-kernel` into `packages/orcia-core/src/orcia_core/kernel/` and deletion of `packages/orcia-kernel/`.

### Story 15.2: `DeclarativePackLoader`, `.zip` Exporter & Declarative Conversion of `packs/sdlc/` and `packs/orcia-docs/` (`TASK-02` & `TASK-03`)
- **CA-15.2.1 (100% Declarative Packs)**: Hot loading via `DeclarativePackLoader` of `packs/sdlc/` and `packs/orcia-docs/` (YAML + Markdown only) and permanent deletion of `packages/orcia-pack-sdlc/` and `packages/orcia-pack-builder/`.
- **CA-15.2.2 (Workspace Export as `.zip` Pack Archive)**: `POST /api/v1/packs/export/{workspace_id}` exporting Agents, Skills, Gates, and Workflows as a declarative `.zip` archive.

### Story 15.3: Simplified `/settings/packs` Screen (`PacksRegistryPage.tsx`) & Real-Time Monitoring of Required Connectors (`TASK-06`)
- **CA-15.3.1 (Declarative Packs Registry & Connector Healthcheck)**: Display of Packs loaded from `packs/`, their `bundle_sha256`, object counters, `healthcheck()` status of their `required_connectors`, and the `.zip` export button.
