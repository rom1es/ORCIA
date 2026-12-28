"""Layer 3 OpenAPI 3.1 Contract Tests (`0-diff` SDK gate + `Schemathesis` fuzzing, AD-1, AD-17)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
import schemathesis
from fastapi.testclient import TestClient
from hypothesis import given, settings
from schemathesis.core.result import Ok
from scripts.export_openapi import export_or_check

if TYPE_CHECKING:
    from fastapi import FastAPI


def test_openapi_client_zero_diff_gate(
    monkeypatch: pytest.MonkeyPatch,
    shared_readonly_fastapi_app: FastAPI,
) -> None:
    """Verify `packages/api-client/openapi.json` and `src/generated/schema.ts` have 0 diff."""
    monkeypatch.setattr("scripts.export_openapi.create_app", lambda: shared_readonly_fastapi_app)
    exit_code = export_or_check(check_only=True)
    assert exit_code == 0, (
        "OpenAPI 3.1 schema drift detected! Run `.venv/bin/python scripts/export_openapi.py`."
    )


def test_shared_readonly_fastapi_app_mutation_calls_stay_hermetic_against_dotenv_5433(
    shared_readonly_fastapi_app: FastAPI,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`shared_readonly_fastapi_app` stays DB/socket-hermetic even with leaky `.env`/env vars."""
    dot_env = tmp_path / ".env"
    dot_env.write_text(
        "POSTGRES_HOST=127.0.0.1\n"
        "POSTGRES_PORT=5433\n"
        "DATABASE_URL=postgresql+asyncpg://orcia:orcia_dev_secret"  # pragma: allowlist secret
        "@127.0.0.1:5433/orcia\n"
        "REDIS_URL=redis://127.0.0.1:6380/0\n"
        "MINIO_ENDPOINT_URL=http://127.0.0.1:9000\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("ORCIA_ENV_FILE", str(dot_env))
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+asyncpg://orcia:orcia_dev_secret"  # pragma: allowlist secret
        "@127.0.0.1:5433/orcia",
    )
    monkeypatch.setenv("POSTGRES_PORT", "5433")

    client = TestClient(shared_readonly_fastapi_app)
    reindex_resp = client.get("/api/v1/settings/ai-models/reindex-status")
    assert reindex_resp.status_code == 200
    assert getattr(shared_readonly_fastapi_app.state, "db_engine", None) is None

    put_resp = client.put(
        "/api/v1/bootstrap/platform-setup-state",
        params={"persona_key": "karim"},
        json={"workspaces": [{}, {"COM1": {}}, {"__proto__": {"x": 1}}]},
    )
    assert put_resp.status_code == 200
    assert getattr(shared_readonly_fastapi_app.state, "db_engine", None) is None


@pytest.mark.contract_fuzz
def test_schemathesis_openapi_contract_compliance(
    shared_readonly_fastapi_app: FastAPI,
    shared_openapi_schema: dict[str, Any],
) -> None:
    """Fuzz all registered OpenAPI 3.1 operations via Schemathesis ASGI runner."""
    app = shared_readonly_fastapi_app
    schema = schemathesis.openapi.from_dict(shared_openapi_schema)

    for op_result in schema.get_all_operations():
        assert isinstance(op_result, Ok)
        operation = op_result.ok()
        assert operation is not None

        @given(case=operation.as_strategy())
        @settings(max_examples=5, deadline=None)
        def _check_operation(case: schemathesis.Case[Any]) -> None:
            response = case.call(app=app)
            assert response.status_code < 500
            case.validate_response(
                response,
                excluded_checks=[schemathesis.checks.positive_data_acceptance],
            )
            if response.status_code >= 400:
                raw_ct = response.headers.get("content-type", "")
                ct_str = raw_ct[0] if isinstance(raw_ct, list) else str(raw_ct)
                assert ct_str.startswith("application/problem+json")
                payload = response.json()
                assert "error_code" in payload
                assert len(payload["trace_id"]) == 32

        _check_operation()
