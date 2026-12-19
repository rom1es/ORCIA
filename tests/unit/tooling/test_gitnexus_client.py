"""L1a socket-hermetic unit tests for `scripts/agent_check_lib/gitnexus_client.py`."""

from __future__ import annotations

import gc
import http.server
import json
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import warnings
from collections.abc import Callable
from pathlib import Path

import pytest
from scripts.agent_check_lib.gitnexus_client import (
    GITNEXUS_API_URL_ENV,
    BlastRadiusResult,
    format_blast_radius_section,
    query_blast_radius,
    write_phase0_impact_json,
)
from scripts.agent_check_lib.gitnexus_mcp_http import (
    _extract_mcp_content_edges,
    extract_impact_edges,
)


def _seed_py_graph(repo: Path) -> None:
    (repo / "src").mkdir(parents=True, exist_ok=True)
    (repo / "tests").mkdir(parents=True, exist_ok=True)
    (repo / "src" / "callee.py").write_text("def leaf() -> int:\n    return 1\n", encoding="utf-8")
    (repo / "src" / "seed.py").write_text(
        "from src.callee import leaf\n\ndef core() -> int:\n    return leaf()\n",
        encoding="utf-8",
    )
    (repo / "src" / "caller.py").write_text(
        "from src.seed import core\n\ndef entry() -> int:\n    return core()\n",
        encoding="utf-8",
    )
    (repo / "tests" / "test_ignored.py").write_text(
        "from src.seed import core\n\ndef test_core() -> None:\n    assert core() == 1\n",
        encoding="utf-8",
    )


def _start_stalled_tcp_server(stop_event: threading.Event) -> tuple[int, threading.Thread]:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(4)
    srv.settimeout(0.05)
    port = int(srv.getsockname()[1])
    accepted: list[socket.socket] = []

    def _serve() -> None:
        try:
            while not stop_event.is_set():
                try:
                    conn, _ = srv.accept()
                except TimeoutError:
                    continue
                except OSError:
                    break
                accepted.append(conn)
                stop_event.wait(2.0)
        finally:
            for c in accepted:
                c.close()
            srv.close()

    thread = threading.Thread(target=_serve, daemon=True)
    thread.start()
    return port, thread


def _start_stalled_unix_server(sock_path: Path, stop_event: threading.Event) -> threading.Thread:
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(str(sock_path))
    srv.listen(4)
    srv.settimeout(0.05)
    accepted: list[socket.socket] = []

    def _serve() -> None:
        try:
            while not stop_event.is_set():
                try:
                    conn, _ = srv.accept()
                except TimeoutError:
                    continue
                except OSError:
                    break
                accepted.append(conn)
                stop_event.wait(2.0)
        finally:
            for c in accepted:
                c.close()
            srv.close()

    thread = threading.Thread(target=_serve, daemon=True)
    thread.start()
    return thread


def _start_json_rpc_server(
    *, response_payload: dict[str, object], http_mode: bool = False
) -> tuple[int, threading.Event, threading.Thread]:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(4)
    srv.settimeout(0.05)
    port = int(srv.getsockname()[1])
    stop_event = threading.Event()
    body = json.dumps(response_payload).encode("utf-8")

    def _serve() -> None:
        try:
            while not stop_event.is_set():
                try:
                    conn, _ = srv.accept()
                except TimeoutError:
                    continue
                except OSError:
                    break
                with conn:
                    conn.settimeout(0.5)
                    _ = conn.recv(4096)
                    if http_mode:
                        hdr = (
                            "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                            f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n"
                        ).encode("ascii")
                        conn.sendall(hdr + body)
                    else:
                        conn.sendall(body + b"\n")
        finally:
            srv.close()

    thread = threading.Thread(target=_serve, daemon=True)
    thread.start()
    return port, stop_event, thread


@pytest.mark.allow_local_socket
@pytest.mark.parametrize("timeout_ms", [250, 2000])
def test_gitnexus_stalled_tcp_server_times_out_under_600ms_and_leaks_zero_sockets(
    tmp_path: Path, timeout_ms: int
) -> None:
    _seed_py_graph(tmp_path)
    stop_event = threading.Event()
    port, thread = _start_stalled_tcp_server(stop_event)
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            t0 = time.monotonic()
            blast = query_blast_radius(
                tmp_path,
                ["src/seed.py"],
                endpoint=f"tcp://127.0.0.1:{port}",
                timeout_ms=timeout_ms,
            )
            wall_s = time.monotonic() - t0
            gc.collect()
    finally:
        stop_event.set()
        thread.join(timeout=1.5)

    assert wall_s < 0.6
    assert blast.source == "ast_fallback"
    assert blast.fallback_reason is not None
    assert blast.callers == ("src/caller.py",)
    assert blast.callees == ("src/callee.py",)
    assert [w for w in caught if issubclass(w.category, ResourceWarning)] == []


def test_gitnexus_stalled_unix_socket_times_out_under_600ms_and_leaks_zero_sockets(
    tmp_path: Path,
) -> None:
    _seed_py_graph(tmp_path)
    sock_dir = Path(tempfile.mkdtemp(prefix="gnx_"))
    sock_path = sock_dir / "s.sock"
    stop_event = threading.Event()
    thread = _start_stalled_unix_server(sock_path, stop_event)
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            t0 = time.monotonic()
            blast = query_blast_radius(
                tmp_path,
                ["src/seed.py"],
                endpoint=f"unix://{sock_path}",
                timeout_ms=250,
            )
            wall_s = time.monotonic() - t0
            gc.collect()
    finally:
        stop_event.set()
        thread.join(timeout=1.5)
        shutil.rmtree(sock_dir, ignore_errors=True)

    assert wall_s < 0.6
    assert blast.source == "ast_fallback"
    assert blast.callers == ("src/caller.py",)
    assert blast.callees == ("src/callee.py",)
    assert [w for w in caught if issubclass(w.category, ResourceWarning)] == []


@pytest.mark.allow_local_socket
def test_gitnexus_online_tcp_and_http_with_dirty_ast_overlay(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "seed.py").write_text("VALUE = 1\n", encoding="utf-8")
    (repo / "src" / "remote_caller.py").write_text("X = 1\n", encoding="utf-8")
    (repo / "src" / "remote_callee.py").write_text("Y = 2\n", encoding="utf-8")
    for cmd in (
        ["git", "init"],
        ["git", "config", "user.email", "test@example.com"],
        ["git", "config", "user.name", "Test"],
        ["git", "add", "."],
        ["git", "commit", "-m", "init"],
    ):
        subprocess.run(cmd, cwd=repo, check=True, capture_output=True, text=True)

    rpc_resp: dict[str, object] = {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "callers": [{"file": "src/remote_caller.py"}, "tests/test_skip.py"],
            "callees": ["src/remote_callee.py"],
        },
    }
    tcp_port, tcp_stop, tcp_thread = _start_json_rpc_server(
        response_payload=rpc_resp, http_mode=False
    )
    try:
        clean_blast = query_blast_radius(
            repo, ["src/seed.py"], endpoint=f"tcp://127.0.0.1:{tcp_port}"
        )
    finally:
        tcp_stop.set()
        tcp_thread.join(timeout=1.0)

    assert clean_blast.source == "gitnexus"
    assert clean_blast.dirty_files == ()
    assert clean_blast.callers == ("src/remote_caller.py",)
    assert clean_blast.callees == ("src/remote_callee.py",)

    # Introduce uncommitted dirty Python + TSX changes -> REQ-12b overlay merges AST edges
    (repo / "src" / "dirty_callee.py").write_text("Z = 3\n", encoding="utf-8")
    (repo / "src" / "seed.py").write_text(
        "from src.dirty_callee import Z\nVALUE = Z\n", encoding="utf-8"
    )
    (repo / "src" / "dirty_caller.py").write_text(
        "from src.seed import VALUE\nOUT = VALUE\n", encoding="utf-8"
    )
    (repo / "src" / "seed_ui.ts").write_text("export const A = 1;\n", encoding="utf-8")
    (repo / "src" / "Panel.tsx").write_text(
        "import { A } from './seed_ui';\nexport const Panel = () => A;\n", encoding="utf-8"
    )

    http_port, http_stop, http_thread = _start_json_rpc_server(
        response_payload=rpc_resp, http_mode=True
    )
    try:
        dirty_blast = query_blast_radius(
            repo,
            ["src/seed.py", "src/seed_ui.ts"],
            endpoint=f"http://127.0.0.1:{http_port}/rpc",
        )
    finally:
        http_stop.set()
        http_thread.join(timeout=1.0)

    assert dirty_blast.source == "gitnexus+dirty_ast"
    assert set(dirty_blast.dirty_files) >= {
        "src/seed.py",
        "src/dirty_caller.py",
        "src/dirty_callee.py",
        "src/Panel.tsx",
    }
    assert set(dirty_blast.callers) == {
        "src/remote_caller.py",
        "src/dirty_caller.py",
        "src/Panel.tsx",
    }
    assert set(dirty_blast.callees) == {"src/remote_callee.py", "src/dirty_callee.py"}


def test_gitnexus_offline_py_and_ts_ast_fallback_non_git_fail_open(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(GITNEXUS_API_URL_ENV, raising=False)
    (tmp_path / "packages" / "orcia-core" / "src" / "orcia_core").mkdir(parents=True)
    (tmp_path / "apps" / "web" / "src" / "lib").mkdir(parents=True)
    (tmp_path / "apps" / "web" / "src" / "components").mkdir(parents=True)
    (tmp_path / "tests" / "unit").mkdir(parents=True)

    (tmp_path / "packages" / "orcia-core" / "src" / "orcia_core" / "dep.py").write_text(
        "def dep() -> int:\n    return 1\n", encoding="utf-8"
    )
    (tmp_path / "packages" / "orcia-core" / "src" / "orcia_core" / "target.py").write_text(
        "from .dep import dep\n\ndef run() -> int:\n    return dep()\n", encoding="utf-8"
    )
    (tmp_path / "packages" / "orcia-core" / "src" / "orcia_core" / "consumer.py").write_text(
        "from orcia_core.target import run\n\nVAL = run()\n", encoding="utf-8"
    )
    (tmp_path / "apps" / "web" / "src" / "lib" / "api.ts").write_text(
        "export const fetchCost = () => 1;\n", encoding="utf-8"
    )
    (tmp_path / "apps" / "web" / "src" / "components" / "Card.tsx").write_text(
        "import { fetchCost } from '@/lib/api';\nexport const Card = () => fetchCost();\n",
        encoding="utf-8",
    )
    (tmp_path / "apps" / "web" / "src" / "components" / "Card.test.tsx").write_text(
        "import { fetchCost } from '@/lib/api';\n", encoding="utf-8"
    )
    (tmp_path / "tests" / "unit" / "test_target.py").write_text(
        "from orcia_core.target import run\n", encoding="utf-8"
    )

    blast = query_blast_radius(
        tmp_path,
        ["packages/orcia-core/src/orcia_core/target.py", "apps/web/src/lib/api.ts"],
    )
    assert blast.source == "ast_fallback"
    assert blast.fallback_reason == "endpoint_unset"
    assert blast.dirty_files == ()
    assert blast.callers == (
        "apps/web/src/components/Card.tsx",
        "packages/orcia-core/src/orcia_core/consumer.py",
    )
    assert blast.callees == ("packages/orcia-core/src/orcia_core/dep.py",)


def test_write_phase0_impact_json_and_format_blast_radius_section(tmp_path: Path) -> None:
    blast = BlastRadiusResult(
        seed_files=("packages/orcia-core/src/orcia_core/common/text.py",),
        callers=("apps/api/src/orcia_api/routers/_assistant_llm_stream.py",),
        callees=("packages/orcia-core/src/orcia_core/common/json_utils.py",),
        dirty_files=("packages/orcia-core/src/orcia_core/common/text.py",),
        source="ast_fallback",
        elapsed_ms=12.5,
        fallback_reason="endpoint_unset",
    )
    out = write_phase0_impact_json(tmp_path, story_id="s-gitnexus", blast=blast)
    assert out == tmp_path.resolve() / ".agent_check" / "tmp" / "impact-s-gitnexus.json"
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["story_id"] == "s-gitnexus"
    assert data["files"] == [
        "apps/api/src/orcia_api/routers/_assistant_llm_stream.py",
        "packages/orcia-core/src/orcia_core/common/json_utils.py",
        "packages/orcia-core/src/orcia_core/common/text.py",
    ]

    md = "\n".join(format_blast_radius_section(blast))
    assert "## 1b. Transitive Blast Radius (1-hop)" in md
    assert "**Tier-1 1-Hop Neighbors**" in md
    assert "**[TIER-1: llm_safety]**" in md

    empty_md = "\n".join(
        format_blast_radius_section(
            BlastRadiusResult(("a.py",), (), (), (), "ast_fallback", 1.0, "endpoint_unset")
        )
    )
    assert "no 1-hop source callers or callees detected" in empty_md


def _start_raw_response_server(raw_bytes: bytes) -> tuple[int, threading.Event, threading.Thread]:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(2)
    srv.settimeout(0.05)
    port = int(srv.getsockname()[1])
    stop_event = threading.Event()

    def _serve() -> None:
        try:
            while not stop_event.is_set():
                try:
                    conn, _ = srv.accept()
                except TimeoutError:
                    continue
                except OSError:
                    break
                with conn:
                    conn.settimeout(0.5)
                    _ = conn.recv(4096)
                    conn.sendall(raw_bytes)
        finally:
            srv.close()

    thread = threading.Thread(target=_serve, daemon=True)
    thread.start()
    return port, stop_event, thread


@pytest.mark.allow_local_socket
@pytest.mark.parametrize(
    ("scheme", "raw_bytes", "direct_url"),
    [
        ("http", b"HTTP/1.1 500 Internal Server Error\r\n\r\n{}", None),
        ("http", b"\r\n\r\n{}", None),
        ("tcp", b'{"jsonrpc":"2.0","id":1,"error":{"code":-32000,"message":"boom"}}\n', None),
        ("tcp", b"{not-valid-json\n", None),
        ("ftp", b"", "ftp://127.0.0.1:9999"),
        ("http", b"", "http://127.0.0.1:9999/caf\xe9"),
    ],
)
def test_gitnexus_non_timeout_errors_and_empty_http_header_fail_open(
    tmp_path: Path, scheme: str, raw_bytes: bytes, direct_url: str | None
) -> None:
    _seed_py_graph(tmp_path)
    srv_info = _start_raw_response_server(raw_bytes) if direct_url is None else None
    try:
        ep = direct_url or f"{scheme}://127.0.0.1:{srv_info[0]}"  # type: ignore[index]
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            blast = query_blast_radius(tmp_path, ["src/seed.py"], endpoint=ep)
            gc.collect()
    finally:
        if srv_info is not None:
            srv_info[1].set()
            srv_info[2].join(timeout=1.0)

    assert blast.source == "ast_fallback"
    assert blast.fallback_reason
    assert blast.callers == ("src/caller.py",)
    assert blast.callees == ("src/callee.py",)
    assert [w for w in caught if issubclass(w.category, ResourceWarning)] == []


@pytest.mark.allow_local_socket
def test_gitnexus_dirty_untracked_subdir_and_path_traversal_sanitization(tmp_path: Path) -> None:
    from scripts.preflight_story_scope import load_impact_json

    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "seed.py").write_text("VALUE = 1\n", encoding="utf-8")
    for cmd in (
        ["git", "init"],
        ["git", "config", "user.email", "test@example.com"],
        ["git", "config", "user.name", "Test"],
        ["git", "add", "."],
        ["git", "commit", "-m", "init"],
    ):
        subprocess.run(cmd, cwd=repo, check=True, capture_output=True, text=True)

    # New untracked subdirectory with a nested .py caller (-uall required)
    (repo / "src" / "new_pkg").mkdir()
    (repo / "src" / "new_pkg" / "sub_caller.py").write_text(
        "from src.seed import VALUE\nOUT = VALUE\n", encoding="utf-8"
    )
    rpc_resp: dict[str, object] = {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "callers": ["../../outside/secret.py", "x/../tests/test_skip.py", "src/seed.py"],
            "callees": ["src/../src/new_pkg/sub_caller.py"],
        },
    }
    port, stop, thread = _start_json_rpc_server(response_payload=rpc_resp, http_mode=False)
    try:
        blast = query_blast_radius(repo, ["src/seed.py"], endpoint=f"tcp://127.0.0.1:{port}")
    finally:
        stop.set()
        thread.join(timeout=1.0)

    assert blast.source == "gitnexus+dirty_ast"
    assert "src/new_pkg/sub_caller.py" in blast.dirty_files
    assert blast.callers == ("src/new_pkg/sub_caller.py",)
    assert "../../outside/secret.py" not in blast.callers
    assert "tests/test_skip.py" not in blast.callers

    impact = tmp_path / "impact.json"
    impact.write_text(
        json.dumps({"files": ["../../outside/secret.py", "x/../src/seed.py"]}), encoding="utf-8"
    )
    assert load_impact_json(impact) == {"src/seed.py"}


def _start_mcp_http_server(
    handler_fn: Callable[
        [dict[str, str], dict[str, object]], tuple[int, str, dict[str, str], bytes]
    ],
) -> tuple[int, http.server.ThreadingHTTPServer, threading.Thread]:
    class _Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length)
            payload = json.loads(raw_body.decode("utf-8"))
            hdrs = {k.lower(): v for k, v in self.headers.items()}
            status, content_type, extra_hdrs, resp_body = handler_fn(hdrs, payload)
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(resp_body)))
            for k, v in extra_hdrs.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(resp_body)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    server.daemon_threads = True
    port = int(server.server_address[1])
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
    )
    thread.start()
    return port, server, thread


@pytest.mark.allow_local_socket
def test_gitnexus_mcp_streamable_http_json_handshake_and_session(tmp_path: Path) -> None:
    _seed_py_graph(tmp_path)
    (tmp_path / "src" / "mcp_caller.py").write_text("X = 1\n", encoding="utf-8")
    (tmp_path / "src" / "mcp_callee.py").write_text("Y = 2\n", encoding="utf-8")
    lock = threading.Lock()
    events: list[tuple[str, str | None, str | None]] = []

    def _handle(
        hdrs: dict[str, str], payload: dict[str, object]
    ) -> tuple[int, str, dict[str, str], bytes]:
        accept = hdrs.get("accept", "")
        assert "application/json" in accept
        assert "text/event-stream" in accept
        method = str(payload.get("method", ""))
        sid = hdrs.get("mcp-session-id")
        with lock:
            events.append((method, sid, accept))
        if method == "initialize":
            body = json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": payload.get("id"),
                    "result": {"protocolVersion": "2025-03-26"},
                }
            ).encode("utf-8")
            return 200, "application/json", {"Mcp-Session-Id": "sess-json-1"}, body
        assert method == "tools/call"
        assert sid == "sess-json-1"
        params = payload.get("params")
        assert isinstance(params, dict)
        assert params.get("name") == "impact"
        args = params.get("arguments")
        assert isinstance(args, dict)
        assert args.get("depth") == 1
        direction = args.get("direction")
        inner = (
            {"callers": ["src/mcp_caller.py"], "callees": []}
            if direction == "upstream"
            else {"callers": [], "callees": ["src/mcp_callee.py"]}
        )
        body = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": payload.get("id"),
                "result": {"content": [{"type": "text", "text": json.dumps(inner)}]},
            }
        ).encode("utf-8")
        return 200, "application/json", {}, body

    port, server, thread = _start_mcp_http_server(_handle)
    try:
        blast = query_blast_radius(
            tmp_path, ["src/seed.py"], endpoint=f"http://127.0.0.1:{port}/mcp"
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=1.5)

    assert blast.source == "gitnexus"
    assert blast.callers == ("src/mcp_caller.py",)
    assert blast.callees == ("src/mcp_callee.py",)
    assert events[0][0] == "initialize"
    assert events[0][1] is None
    assert sorted(m for m, _, _ in events[1:]) == ["tools/call", "tools/call"]


@pytest.mark.allow_local_socket
def test_gitnexus_mcp_streamable_http_sse_bydepth_with_trailing_prose(tmp_path: Path) -> None:
    _seed_py_graph(tmp_path)
    (tmp_path / "src" / "sse_caller.py").write_text("X = 1\n", encoding="utf-8")
    (tmp_path / "src" / "sse_callee.py").write_text("Y = 2\n", encoding="utf-8")

    def _sse(obj: dict[str, object]) -> bytes:
        return f"event: message\ndata: {json.dumps(obj)}\n\n".encode()

    def _handle(
        hdrs: dict[str, str], payload: dict[str, object]
    ) -> tuple[int, str, dict[str, str], bytes]:
        method = str(payload.get("method", ""))
        if method == "initialize":
            return (
                200,
                "text/event-stream",
                {"Mcp-Session-Id": "sess-sse-1"},
                _sse(
                    {
                        "jsonrpc": "2.0",
                        "id": payload.get("id"),
                        "result": {"protocolVersion": "2025-03-26"},
                    }
                ),
            )
        assert hdrs.get("mcp-session-id") == "sess-sse-1"
        params = payload["params"]
        assert isinstance(params, dict)
        args = params["arguments"]
        assert isinstance(args, dict)
        direction = args["direction"]
        edge_file = "src/sse_caller.py" if direction == "upstream" else "src/sse_callee.py"
        impact_json = {
            "direction": direction,
            "byDepth": {
                "1": [
                    {"depth": 1, "filePath": edge_file, "relationType": "IMPORTS"},
                    {"depth": 1, "filePath": "tests/test_skip.py", "relationType": "IMPORTS"},
                ]
            },
        }
        text = json.dumps(impact_json) + "\n\n---\n**Next:** Review d=1 items first."
        return (
            200,
            "text/event-stream",
            {},
            _sse(
                {
                    "jsonrpc": "2.0",
                    "id": payload.get("id"),
                    "result": {"content": [{"type": "text", "text": text}]},
                }
            ),
        )

    port, server, thread = _start_mcp_http_server(_handle)
    try:
        blast = query_blast_radius(
            tmp_path, ["src/seed.py"], endpoint=f"http://127.0.0.1:{port}/mcp"
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=1.5)

    assert blast.source == "gitnexus"
    assert blast.callers == ("src/sse_caller.py",)
    assert blast.callees == ("src/sse_callee.py",)


@pytest.mark.parametrize(
    ("payload_obj", "trailing", "is_error", "expected_msg"),
    [
        (
            {
                "error": "Target 'scripts/agent_check.py' not found",
                "target": {"name": "scripts/agent_check.py"},
                "direction": "upstream",
                "impactedCount": None,
                "risk": "UNKNOWN",
            },
            "\n\n---\n**Next:** Review d=1 items first.",
            None,
            "Target 'scripts/agent_check.py' not found",
        ),
        (
            {
                "error": "Target 'src/missing.py' not found",
                "risk": "UNKNOWN",
            },
            "",
            False,
            "Target 'src/missing.py' not found",
        ),
        (
            {
                "status": "ambiguous",
                "target": {"name": "foo"},
                "impactedCount": None,
                "risk": "UNKNOWN",
            },
            "",
            None,
            "impactedCount=null",
        ),
        (
            {
                "status": "ambiguous",
                "target": {"name": "foo"},
                "impactedCount": None,
                "risk": "UNKNOWN",
            },
            "",
            False,
            "impactedCount=null",
        ),
    ],
)
def test_extract_mcp_content_edges_raises_on_error_or_null_impacted_count(
    payload_obj: dict[str, object],
    trailing: str,
    is_error: bool | None,
    expected_msg: str,
) -> None:
    content: list[object] = [{"type": "text", "text": json.dumps(payload_obj) + trailing}]
    with pytest.raises(ValueError, match=expected_msg):
        _extract_mcp_content_edges(content, direction="upstream")

    result: dict[str, object] = {"content": content}
    if is_error is not None:
        result["isError"] = is_error
    parsed: dict[str, object] = {"jsonrpc": "2.0", "id": 1, "result": result}
    with pytest.raises(ValueError, match=expected_msg):
        extract_impact_edges(parsed, direction="upstream")


def test_extract_mcp_content_edges_allows_zero_impacted_count() -> None:
    content: list[object] = [
        {
            "type": "text",
            "text": json.dumps({"direction": "upstream", "impactedCount": 0, "byDepth": {}}),
        }
    ]
    assert _extract_mcp_content_edges(content, direction="upstream") == (set(), set())
    assert extract_impact_edges(
        {"jsonrpc": "2.0", "id": 1, "result": {"content": content}}, direction="upstream"
    ) == (set(), set())


@pytest.mark.allow_local_socket
@pytest.mark.parametrize(
    "mode",
    [
        "init_406",
        "init_500",
        "tool_error",
        "empty_sse",
        "content_not_found_error",
        "content_null_impacted_count",
    ],
)
def test_gitnexus_mcp_streamable_http_errors_fail_open(tmp_path: Path, mode: str) -> None:
    _seed_py_graph(tmp_path)

    def _handle(
        _hdrs: dict[str, str], payload: dict[str, object]
    ) -> tuple[int, str, dict[str, str], bytes]:
        method = str(payload.get("method", ""))
        if method == "initialize":
            if mode == "init_406":
                return 406, "application/json", {}, b'{"error":"not acceptable"}'
            if mode == "init_500":
                return 500, "application/json", {}, b'{"error":"boom"}'
            return (
                200,
                "application/json",
                {"Mcp-Session-Id": "sess-err"},
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": payload.get("id"),
                        "result": {"protocolVersion": "2025-03-26"},
                    }
                ).encode("utf-8"),
            )
        if mode == "tool_error":
            return (
                200,
                "application/json",
                {},
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": payload.get("id"),
                        "result": {"isError": True, "content": [{"type": "text", "text": "boom"}]},
                    }
                ).encode("utf-8"),
            )
        if mode == "content_not_found_error":
            text = (
                json.dumps(
                    {
                        "error": "Target 'src/seed.py' not found",
                        "target": {"name": "src/seed.py"},
                        "direction": "upstream",
                        "impactedCount": None,
                        "risk": "UNKNOWN",
                    }
                )
                + "\n\n---\n**Next:** Review d=1 items first."
            )
            return (
                200,
                "application/json",
                {},
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": payload.get("id"),
                        "result": {"content": [{"type": "text", "text": text}]},
                    }
                ).encode("utf-8"),
            )
        if mode == "content_null_impacted_count":
            text = json.dumps(
                {
                    "status": "ambiguous",
                    "target": {"name": "src/seed.py"},
                    "impactedCount": None,
                    "risk": "UNKNOWN",
                }
            )
            return (
                200,
                "application/json",
                {},
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": payload.get("id"),
                        "result": {
                            "isError": False,
                            "content": [{"type": "text", "text": text}],
                        },
                    }
                ).encode("utf-8"),
            )
        return 200, "text/event-stream", {}, b": keepalive comment only\n\n"

    port, server, thread = _start_mcp_http_server(_handle)
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            blast = query_blast_radius(
                tmp_path, ["src/seed.py"], endpoint=f"http://127.0.0.1:{port}/mcp"
            )
            gc.collect()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=1.5)

    assert blast.source == "ast_fallback"
    assert blast.fallback_reason
    if mode == "content_not_found_error":
        assert "not found" in blast.fallback_reason
    elif mode == "content_null_impacted_count":
        assert "impactedCount=null" in blast.fallback_reason
    assert blast.callers == ("src/caller.py",)
    assert blast.callees == ("src/callee.py",)
    assert [w for w in caught if issubclass(w.category, ResourceWarning)] == []


@pytest.mark.allow_local_socket
def test_gitnexus_mcp_streamable_http_stalled_times_out_under_600ms(tmp_path: Path) -> None:
    _seed_py_graph(tmp_path)
    stop_event = threading.Event()
    port, thread = _start_stalled_tcp_server(stop_event)
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            t0 = time.monotonic()
            blast = query_blast_radius(
                tmp_path,
                ["src/seed.py"],
                endpoint=f"http://127.0.0.1:{port}/mcp",
                timeout_ms=250,
            )
            wall_s = time.monotonic() - t0
            gc.collect()
    finally:
        stop_event.set()
        thread.join(timeout=1.5)

    assert wall_s < 0.6
    assert blast.source == "ast_fallback"
    assert blast.fallback_reason
    assert blast.callers == ("src/caller.py",)
    assert blast.callees == ("src/callee.py",)
    assert [w for w in caught if issubclass(w.category, ResourceWarning)] == []
