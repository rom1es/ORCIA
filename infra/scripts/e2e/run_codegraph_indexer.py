"""Isolated E2E CLI wrapper to execute `codegraph_indexer` against `orcia_e2e`.

Usage:
    .venv/bin/python infra/scripts/e2e/run_codegraph_indexer.py \
        --workspace-id <uuid> --datasource-id <uuid> [--trace-id e2e-codegraph-index]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
for _src in (
    REPO_ROOT / "packages" / "orcia-kernel" / "src",
    REPO_ROOT / "packages" / "orcia-core" / "src",
    REPO_ROOT / "packages" / "orcia-connectors" / "src",
    REPO_ROOT / "apps" / "api" / "src",
    REPO_ROOT / "apps" / "worker" / "src",
):
    _src_str = str(_src)
    if _src_str not in sys.path:
        sys.path.insert(0, _src_str)

from e2e_stack_config import (  # type: ignore[import-not-found]  # noqa: E402
    E2E_VAULT_KEY,
    is_isolated_e2e_database_url,
    read_state,
)


def _configure_e2e_indexer_env() -> None:
    os.environ.setdefault("CODEGRAPH_PROVIDER", "pg_ast")
    os.environ.setdefault("ORCIA_PASSTHROUGH_MASTER_KEY", E2E_VAULT_KEY)
    os.environ.setdefault("ORCIA_LLM_ALLOWED_PRIVATE_HOSTS", "127.0.0.1,localhost")


def _serialize_result(result: Any) -> dict[str, Any]:
    return {
        "workspace_id": result.workspace_id,
        "datasource_id": result.datasource_id,
        "status": result.status,
        "freshness_status": result.freshness_status,
        "head_sha": result.head_sha,
        "status_reason": result.status_reason,
        "purged": bool(result.purged),
    }


def run_indexer_cli(
    *,
    workspace_id: str,
    datasource_id: str,
    trace_id: str = "e2e-codegraph-index",
    state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate isolated E2E DB and execute `execute_codegraph_index_job_async`."""
    resolved_state = read_state() if state is None else state
    database_url = str(resolved_state.get("database_url") or "")
    if not is_isolated_e2e_database_url(database_url):
        raise ValueError("Refusing to run codegraph_indexer against non-isolated database URL.")
    _configure_e2e_indexer_env()
    from orcia_worker.codegraph_indexer import execute_codegraph_index_job_async

    with tempfile.TemporaryDirectory(prefix="orcia-e2e-cg-") as tmp_dir:
        result = asyncio.run(
            execute_codegraph_index_job_async(
                workspace_id=workspace_id,
                datasource_id=datasource_id,
                trace_id=trace_id,
                database_url=database_url,
                storage_root=tmp_dir,
            )
        )
    return _serialize_result(result)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run real codegraph_indexer job against isolated orcia_e2e stack."
    )
    parser.add_argument("--workspace-id", required=True)
    parser.add_argument("--datasource-id", required=True)
    parser.add_argument("--trace-id", default="e2e-codegraph-index")
    args = parser.parse_args(argv)
    payload = run_indexer_cli(
        workspace_id=args.workspace_id,
        datasource_id=args.datasource_id,
        trace_id=args.trace_id,
    )
    print(json.dumps(payload), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
