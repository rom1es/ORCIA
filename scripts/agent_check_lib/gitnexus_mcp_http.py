"""Stdlib HTTP and Streamable HTTP MCP transport/parsing for GitNexus."""

from __future__ import annotations

import concurrent.futures
import http.client
import json
import re
import time
from pathlib import Path

from scripts.agent_check_lib.gitnexus_ast import sanitize_repo_rel_path

MCP_PROTOCOL_VERSION = "2025-03-26"
MCP_ACCEPT_HEADER = "application/json, text/event-stream"
_SSE_SPLIT_RE = re.compile(r"\r?\n\r?\n")


def remaining_timeout(deadline: float) -> float:
    """Return remaining seconds until monotonic deadline, raising TimeoutError if expired."""
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError("gitnexus deadline exceeded")
    return left


def extract_edge_paths(raw: object) -> set[str]:
    """Normalize string or dict edge entries (`filePath`/`file`/`path`) to repo-relative paths."""
    if not isinstance(raw, list):
        return set()
    out: set[str] = set()
    for item in raw:
        val = (
            item
            if isinstance(item, str)
            else (
                item.get("filePath") or item.get("file") or item.get("path")
                if isinstance(item, dict)
                else None
            )
        )
        if isinstance(val, str) and (norm := sanitize_repo_rel_path(val)):
            out.add(norm)
    return out


def parse_mcp_response_body(content_type: str, raw: bytes) -> dict[str, object]:
    """Parse `application/json` or `text/event-stream` (`data: ...`) MCP JSON-RPC response body."""
    text = raw.decode("utf-8")
    stripped = text.lstrip()
    is_sse = "text/event-stream" in content_type.lower() or stripped.startswith(("event:", "data:"))
    if not is_sse:
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError("expected JSON object from GitNexus")
        return parsed

    last_rpc: dict[str, object] | None = None
    for block in _SSE_SPLIT_RE.split(text):
        data_lines: list[str] = []
        for line in block.splitlines():
            if line.startswith("data:"):
                val = line[5:]
                data_lines.append(val[1:] if val.startswith(" ") else val)
        if not data_lines:
            continue
        payload_text = "\n".join(data_lines).strip()
        if not payload_text:
            continue
        candidate = json.loads(payload_text)
        if isinstance(candidate, dict) and any(
            k in candidate for k in ("result", "error", "jsonrpc")
        ):
            last_rpc = candidate
    if last_rpc is None:
        raise ValueError("no JSON-RPC payload in SSE stream")
    return last_rpc


def _extract_mcp_content_edges(
    content: list[object], *, direction: str | None
) -> tuple[set[str], set[str]]:
    callers: set[str] = set()
    callees: set[str] = set()
    text: str | None = None
    for item in content:
        if isinstance(item, dict) and isinstance(item.get("text"), str):
            text = item["text"]
            break
    if text is None:
        return callers, callees
    stripped = text.lstrip()
    if not stripped.startswith("{"):
        raise ValueError("MCP content text does not start with JSON object")
    obj, _ = json.JSONDecoder().raw_decode(stripped)
    if not isinstance(obj, dict):
        return callers, callees
    if obj.get("error") is not None:
        raise ValueError(f"GitNexus MCP impact error: {obj['error']}")
    if "impactedCount" in obj and obj["impactedCount"] is None:
        raise ValueError(
            f"GitNexus MCP impact undetermined (impactedCount=null): {obj.get('target') or obj}"
        )

    callers |= extract_edge_paths(obj.get("callers"))
    callees |= extract_edge_paths(obj.get("callees"))
    by_depth = obj.get("byDepth")
    if isinstance(by_depth, dict):
        depth_one = by_depth.get("1")
        if depth_one is None:
            depth_one = by_depth.get(1)
        edges = extract_edge_paths(depth_one)
        raw_dir = obj.get("direction")
        eff_dir = raw_dir if isinstance(raw_dir, str) else direction
        if eff_dir == "upstream":
            callers |= edges
        elif eff_dir == "downstream":
            callees |= edges
    return callers, callees


def extract_impact_edges(
    parsed: dict[str, object], *, direction: str | None = None
) -> tuple[set[str], set[str]]:
    """Extract `(callers, callees)` from direct JSON-RPC or MCP `result.content[0].text`."""
    if parsed.get("error") is not None:
        raise ValueError(f"GitNexus RPC error: {parsed}")
    res = parsed.get("result", parsed)
    if not isinstance(res, dict):
        return set(), set()
    if res.get("isError") is True:
        raise ValueError(f"GitNexus MCP tool error: {res}")

    callers = extract_edge_paths(res.get("callers"))
    callees = extract_edge_paths(res.get("callees"))
    content = res.get("content")
    if isinstance(content, list):
        mc, ml = _extract_mcp_content_edges(content, direction=direction)
        callers |= mc
        callees |= ml
    return callers, callees


def post_http_jsonrpc(
    host: str,
    port: int,
    path: str,
    payload: dict[str, object],
    *,
    deadline: float,
    session_id: str | None = None,
) -> tuple[dict[str, object], str | None]:
    """POST a JSON-RPC payload over HTTP with keep-alive-safe framing and strict deadline."""
    body = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": MCP_ACCEPT_HEADER,
    }
    if session_id:
        headers["Mcp-Session-Id"] = session_id

    conn = http.client.HTTPConnection(host, port, timeout=remaining_timeout(deadline))
    try:
        conn.request("POST", path, body=body, headers=headers)
        if conn.sock is not None:
            conn.sock.settimeout(remaining_timeout(deadline))
        resp = conn.getresponse()
        if resp.status >= 400:
            raise ValueError(f"GitNexus HTTP error: {resp.status} {resp.reason}")
        if conn.sock is not None:
            conn.sock.settimeout(remaining_timeout(deadline))
        raw = resp.read()
        ct = resp.getheader("Content-Type", "")
        new_sid = resp.getheader("Mcp-Session-Id")
    finally:
        conn.close()
    return parse_mcp_response_body(ct, raw), new_sid


def query_http_endpoint(
    host: str,
    port: int,
    path: str,
    *,
    repo_root: Path,
    seed_files: tuple[str, ...],
    deadline: float,
) -> tuple[set[str], set[str]]:
    """Query either direct JSON-RPC HTTP (e.g. `/rpc`) or Streamable HTTP MCP (`/mcp`)."""
    is_mcp = path.split("?", 1)[0].rstrip("/").endswith("/mcp")
    if not is_mcp:
        rpc_payload: dict[str, object] = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "impact",
            "params": {"repo_root": str(repo_root), "files": list(seed_files), "depth": 1},
        }
        parsed, _ = post_http_jsonrpc(host, port, path, rpc_payload, deadline=deadline)
        return extract_impact_edges(parsed)

    init_payload: dict[str, object] = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": MCP_PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "orcia-agent-check", "version": "1.0"},
        },
    }
    init_parsed, session_id = post_http_jsonrpc(host, port, path, init_payload, deadline=deadline)
    if init_parsed.get("error") is not None:
        raise ValueError(f"GitNexus MCP initialize error: {init_parsed}")

    tasks = [
        (idx, seed, direction)
        for idx, (seed, direction) in enumerate(
            ((s, d) for s in seed_files for d in ("upstream", "downstream")),
            start=2,
        )
    ]
    callers: set[str] = set()
    callees: set[str] = set()

    def _run_call(req_id: int, seed: str, direction: str) -> tuple[set[str], set[str]]:
        call_payload: dict[str, object] = {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": "tools/call",
            "params": {
                "name": "impact",
                "arguments": {"target": seed, "direction": direction, "depth": 1},
            },
        }
        res_parsed, _ = post_http_jsonrpc(
            host, port, path, call_payload, deadline=deadline, session_id=session_id
        )
        return extract_impact_edges(res_parsed, direction=direction)

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(tasks), 6)) as executor:
        futures = [
            executor.submit(_run_call, idx, seed, direction) for idx, seed, direction in tasks
        ]
        for fut in futures:
            fc, fl = fut.result()
            callers |= fc
            callees |= fl
    return callers, callees
