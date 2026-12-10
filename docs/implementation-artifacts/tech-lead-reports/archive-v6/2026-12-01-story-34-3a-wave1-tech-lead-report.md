# Tech Lead Report — Story 34.3a (Wave 1 Security Matrix Consolidation)

**Date:** 2026-12-01
**Story:** `34.3a` — `mutmut`-Verified Security Matrix Consolidation (SSRF, Codegraph RBAC, Webhook HMAC)
**Scope:** Canonical consolidation in `tests/security/` and `scripts/lint_tests_ratchet.json` (`<= 12` files).

## 1. Needs Analysis

Three security test clusters are duplicated across unit and security test files without canonical ownership:
1. **SSRF policy & URL validation**: Duplicated across `tests/security/test_api_security_baseline.py`, `tests/security/test_epic_18_sources_and_codegraph_security.py`, `tests/unit/test_story_24_3_mcp_bench_audit_and_redis.py`, `tests/unit/test_story_17_5_ai_models_hub_secrets_and_lifecycle.py`, `tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py`, `tests/security/test_story_7_0b_log_sink_security.py`, and `tests/unit/test_story_7_0b_log_sink_and_otel_tracing.py`.
2. **Codegraph RBAC & path/span confinement**: `can_manage_workspace_codegraph` and `validate_read_span_params` / `resolve_confined_graph_dir` cases duplicated across `tests/security/test_epic_18_sources_and_codegraph_security.py`, `tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py`, `tests/unit/connectors/test_story_18_3_codegraph_mcp_tools_and_providers.py`, and `tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py`.
3. **Webhook HMAC-SHA256 verification**: `verify_webhook_hmac_sha256` / `_verify_hmac` cases duplicated across `tests/security/test_epic_18_sources_and_codegraph_security.py` and `tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py`.

## 2. Implementation Plan

- **AD-17 Test Delta:**
  - **Create:** `tests/security/test_ssrf_policy_matrix.py` (single canonical SSRF matrix covering `is_safe_llm_endpoint_url`, `validate_safe_llm_endpoint_url`, `remote_test_bench.is_safe_llm_endpoint_url`, `validate_safe_connector_base_url`, and `is_safe_observability_endpoint_url` / `validate_safe_log_sink_url`).
  - **Extend:** `tests/security/test_epic_18_sources_and_codegraph_security.py` with missing Codegraph RBAC, `validate_read_span_params`, `resolve_confined_graph_dir`, and `verify_webhook_hmac_sha256` / `compute_webhook_hmac_sha256` cases.
  - **Consolidate/Delete:** Remove redundant SSRF, Codegraph RBAC/traversal, and Webhook HMAC matrices from the scoped legacy files while retaining one wiring check per SSRF entrypoint.
  - **Ratchet:** Record `mutmut_verified_consolidations` in `scripts/lint_tests_ratchet.json` after verifying `0` additional surviving mutants on each target guard module (`ssrf_guard.py`, `ssrf_policy.py`, `enterprise_connectors_crypto.py`, `url_guard.py`, `webhook_security.py`, `workspace_sources_governance.py`, `models.py`).
  - **N/A layers:** Production code, `apps/web/`, integration/E2E layers.

## 3. Summary of Changes

- **Created:** `tests/security/test_ssrf_policy_matrix.py` (single canonical SSRF matrix across LLM endpoint, remote test bench, connector base URL, and log-sink/OTLP URL guards).
- **Extended:** `tests/security/test_epic_18_sources_and_codegraph_security.py` (canonical Codegraph RBAC, `validate_read_span_params`, `resolve_confined_graph_dir`, and `verify_webhook_hmac_sha256` / `compute_webhook_hmac_sha256` matrices).
- **Consolidated/Trimmed:**
  - `tests/security/test_api_security_baseline.py` (removed duplicate SSRF unit matrix; retained real route SSRF wiring check)
  - `tests/unit/test_story_24_3_mcp_bench_audit_and_redis.py` (removed duplicate `is_safe_llm_endpoint_url` matrix; retained `check_remote_endpoint_anti_ssrf` wiring check)
  - `tests/unit/test_story_17_5_ai_models_hub_secrets_and_lifecycle.py` (replaced duplicate SSRF assertions with single `test_ssrf_guard_entrypoint_wiring`)
  - `tests/unit/test_story_17_4_connectors_passthrough_and_rag_referent.py` (replaced duplicate SSRF matrices with single `test_validate_safe_connector_base_url_wiring`)
  - `tests/security/test_story_7_0b_log_sink_security.py` & `tests/unit/test_story_7_0b_log_sink_and_otel_tracing.py` (consolidated log-sink SSRF matrix into `test_ssrf_policy_matrix.py`, retained single `test_log_sink_ssrf_guard_wiring`)
  - `tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py` (removed duplicate `can_manage_workspace_codegraph` matrix)
  - `tests/unit/connectors/test_story_18_3_codegraph_mcp_tools_and_providers.py` (removed duplicate `validate_read_span_params` bounds/traversal test)
  - `tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py` (removed duplicate HMAC & `resolve_confined_graph_dir` traversal tests)
- **Ratchet & `mutmut` Verification:**
  - Updated `scripts/lint_tests_ratchet.json` (`mutmut_verified_consolidations`).
  - `ssrf_guard.py`: `9/16` -> `11/16` killed (`6` -> `4` survived)
  - `ssrf_policy.py`: `108/209` -> `112/217` killed (new lines covered by placeholder/port cases)
  - `enterprise_connectors_crypto.py`: `68/106` -> `68/106` killed (`38` -> `38` survived)
  - `url_guard.py`: `31/48` -> `36/48` killed (`17` -> `12` survived)
  - `webhook_security.py`: `30/31` (`1` survived) -> `40/42` (`2` survived; `compute_webhook_hmac_sha256` newly covered, 0 regression in `verify_webhook_hmac_sha256`)
  - `workspace_sources_governance.py`: `108/160` -> `108/160` killed (`52` -> `52` survived)
  - `codegraph/models.py`: `25/27` -> `28/30` killed (`2` -> `2` survived)
