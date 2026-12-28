"""API Dependency Helpers for Governed CodeGraph Assistant Tools (`REQ-15`, `REQ-16`)."""

from __future__ import annotations

from typing import Any

from fastapi import Request

from orcia_api.dependencies._assistant_guards import (
    _is_observer_request,
    filter_allowed_source_uris_with_evaluator,
)
from orcia_api.dependencies._core_providers import get_auth_service, get_configured_db_engine
from orcia_connectors.adapters.codegraph_mcp import CodegraphMcpConnector
from orcia_connectors.codegraph.models import validate_read_span_params
from orcia_connectors.codegraph.providers import build_codegraph_provider
from orcia_core.agents import CodegraphToolRunnerCallback
from orcia_core.bootstrap import list_workspace_datasources_from_postgres18
from orcia_core.observability.logging import get_logger
from orcia_core.permissions.models import UserIdentity
from orcia_core.ports.assistant_tool_executor_port import (
    AssistantToolExecutionRequest,
    AuthorizedToolDescriptor,
)

logger = get_logger("orcia.api.dependencies.assistant_tools.codegraph")


async def resolve_ready_codegraph_repo_aliases(
    request: Request,
    *,
    workspace_id: str,
) -> tuple[str, ...]:
    """Return `READY` `SOURCE_CODE` repository aliases for `workspace_id` (fail-closed `()`)."""
    engine = get_configured_db_engine(request)
    if engine is None:
        return ()
    try:
        datasources = await list_workspace_datasources_from_postgres18(
            engine, workspace_id=workspace_id
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "assistant_tool_ready_codegraph_aliases_failed",
            workspace_id=workspace_id,
            error_type=type(exc).__name__,
        )
        return ()

    aliases: list[str] = []
    seen: set[str] = set()
    for ds in datasources:
        nature = getattr(ds, "source_nature", None)
        enabled = bool(getattr(ds, "codegraph_enabled", False))
        status = str(getattr(ds, "codegraph_status", "") or "").strip().upper()
        alias = str(getattr(ds, "alias", "") or "").strip()
        if (
            nature == "SOURCE_CODE"
            and enabled
            and status == "READY"
            and alias
            and alias not in seen
        ):
            seen.add(alias)
            aliases.append(alias)
    return tuple(aliases)


def build_codegraph_tool_runner(request: Request) -> CodegraphToolRunnerCallback:
    """Build the governed `codegraph_*` runner enforcing server `workspace_id` and `READY`."""

    async def _run_codegraph_tool(
        descriptor: AuthorizedToolDescriptor,
        exec_request: AssistantToolExecutionRequest,
    ) -> dict[str, Any]:
        auth_svc = get_auth_service(request)
        ws = auth_svc.evaluator.get_workspace(exec_request.workspace_id)
        ws_uuid = ws.id if ws is not None else exec_request.workspace_id

        safe_args = dict(exec_request.arguments or {})
        for ignored_key in (
            "workspace_id",
            "target_uri",
            "resource_uri",
            "uri",
            "target_resource_uri",
        ):
            safe_args.pop(ignored_key, None)

        repo_alias = str(safe_args.get("repo_alias") or "").strip()
        if not repo_alias:
            raise ValueError("repo_alias is required")

        if descriptor.tool_name == "codegraph_read_span":
            fp = str(safe_args.get("file_path") or "").strip()
            start_raw = safe_args.get("start_line", 1)
            end_raw = safe_args.get("end_line", 1)
            if isinstance(start_raw, bool) or isinstance(end_raw, bool):
                raise ValueError("start_line and end_line must be integers")
            validate_read_span_params(fp, int(start_raw), int(end_raw))

        engine = get_configured_db_engine(request)
        http_client = getattr(request.app.state, "http_client", None)
        datasources = (
            list(await list_workspace_datasources_from_postgres18(engine, workspace_id=ws_uuid))
            if engine is not None
            else []
        )

        probe_provider = build_codegraph_provider(
            http_client=http_client,
            engine=engine,
            workspace_id=ws_uuid,
        )
        verifier = CodegraphMcpConnector(
            provider=probe_provider,
            workspace_id=ws_uuid,
            datasources_resolver=lambda _ws: datasources,
        )
        matched = await verifier.verify_repo_access(ws_uuid, repo_alias)
        cg_status = str(
            getattr(matched, "codegraph_status", None)
            or (matched.get("codegraph_status") if isinstance(matched, dict) else None)
            or ""
        ).upper()
        if cg_status != "READY":
            status_lbl = cg_status or "UNKNOWN"
            raise PermissionError(
                f"Codegraph is not READY for repository {repo_alias!r} (status={status_lbl})"
            )

        matched_uri = str(
            getattr(matched, "uri", None)
            or (matched.get("uri") if isinstance(matched, dict) else None)
            or ""
        ).strip()
        if matched_uri:
            user_obj = (
                exec_request.user_identity
                if isinstance(exec_request.user_identity, UserIdentity)
                else UserIdentity(
                    id=exec_request.user_id,
                    email=exec_request.user_email or f"{exec_request.user_id}@orcia.local",
                    display_name=exec_request.user_display_name or exec_request.user_id,
                    auth_mode="LOCAL",
                    human_profile_archetype=exec_request.active_hat or "ARCHITECT",
                    platform_role=exec_request.user_role or "OBSERVER",  # type: ignore[arg-type]
                    primary_org_unit_id="",
                    roles=tuple(exec_request.user_roles),
                )
            )
            broker = getattr(request.app.state, "permission_broker_service", None)
            allowed_uris = filter_allowed_source_uris_with_evaluator(
                auth_svc.evaluator,
                broker,
                user_obj,
                workspace_id=ws_uuid,
                candidate_uris=(matched_uri,),
                workspace_datasource_uris=(matched_uri,),
                is_observer=_is_observer_request(request, user_obj),
            )
            if matched_uri not in allowed_uris:
                raise PermissionError(f"READ_SOURCE denied for repository {repo_alias!r}")

        matched_id = getattr(matched, "id", None) or (
            matched.get("id") if isinstance(matched, dict) else None
        )
        scoped_provider = build_codegraph_provider(
            http_client=http_client,
            engine=engine,
            workspace_id=ws_uuid,
            datasource_id=str(matched_id) if matched_id else None,
        )
        connector = CodegraphMcpConnector(
            provider=scoped_provider,
            workspace_id=ws_uuid,
            datasources_resolver=lambda _ws: [matched],
        )
        return await connector.invoke_tool(
            descriptor.tool_name,
            safe_args,
            workspace_id=ws_uuid,
        )

    return _run_codegraph_tool


__all__ = [
    "build_codegraph_tool_runner",
    "resolve_ready_codegraph_repo_aliases",
]
