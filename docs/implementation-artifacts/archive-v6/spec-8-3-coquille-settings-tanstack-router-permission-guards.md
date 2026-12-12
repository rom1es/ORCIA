# Implementation Specification — Story 8.3: `/settings/*` Shell, Versioned Settings (`ETag`/`If-Match`), Write-Only Secrets Protocol & Outbox Replay (`AD-21`, `DEC-SEC-01`)

- **Story Key**: `8-3-coquille-settings-tanstack-router-permission-guards`
- **Epic**: `Epic 8` (`AD-21`, `DEC-SEC-01`, `UX-DR17`)

## 1. Acceptance Criteria & Invariants
1. **Optimistic Concurrency on `platform_settings` (`If-Match` / `ETag`)**:
   - Any `PATCH /api/v1/settings/entries` mutation without an `If-Match` header is rejected with `HTTP 428 ERR_PRECONDITION_REQUIRED`.
   - Any mutation with a stale `ETag` is rejected with `HTTP 412 ERR_SETTINGS_VERSION_CONFLICT`.
   - Any valid mutation increments `version`, computes the new `ETag`, and publishes `SettingsChanged` to `domain_events_outbox`.
2. **Write-Only `SecretInput` / `SecretStatus` Protocol & Canary Test (`DEC-SEC-01`)**:
   - Secret mutations via `SecretInputSpec(action="keep" | "set" | "clear", plaintext_value=...)`.
   - Reads via `SecretStatusView(configured: bool, fingerprint: "sha256:<8-hex salted by id>", updated_at, updated_by)` — no plaintext secret is ever returned or logged.
3. **`/settings` Shell & `@orcia/ui` Primitives**:
   - `/settings` route with `iam`, `connectors`, `ai-models`, `packs`, `workflows`, `audit` tabs, protected by `<PermissionGuard />` and using `<SecretField />`.
4. **Bounded Outbox Replay (`/api/v1/admin/outbox/replays`)**:
   - Limited to `max_events <= 500`, `dry_run: true` by default, restricted to registered idempotent consumers.
