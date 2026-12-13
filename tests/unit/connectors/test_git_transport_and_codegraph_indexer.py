"""L1a Unit Tests for `git_transport.py`, credential resolution, and `codegraph_indexer.py`."""

from __future__ import annotations

import base64
import os
import stat
from pathlib import Path
from typing import Any

import pytest

from orcia_connectors.git_transport import (
    GitTransportAuthError,
    GitTransportError,
    sync_git_repository_shallow,
)
from orcia_core.bootstrap._internal.sql_datasource_freshness import DatasourceWebhookContext
from orcia_core.permissions.enterprise_connectors_crypto import generate_ed25519_deploy_keypair
from orcia_core.permissions.errors import (
    UnsafeConnectorEndpointUrlError,
    ValidationDomainError,
)
from orcia_worker import codegraph_indexer as idx_mod

SHA40 = "a1b2c3d4e5f60123456789abcdef0123456789ab"  # pragma: allowlist secret
SHA64 = (
    "a1b2c3d4e5f60123456789abcdef0123456789abcdef0123456789abcdef0123"  # pragma: allowlist secret
)
TEST_PAT = "ghp_story3_unit_pat_secret_123456"  # pragma: allowlist secret
TRACE_ID = "0123456789abcdef0123456789abcdef"  # pragma: allowlist secret


def _make_ctx(
    *,
    connector_id: str | None = "conn-1",
    connector_base_url: str | None = "https://github.com",
    datasource_uri: str | None = "https://github.com/org/repo.git",
    connector_auth_mode: str | None = None,
    codegraph_auth_mode: str = "SERVICE_ACCOUNT",
    target_ref: str | None = "main",
    has_datasource_ssh_key: bool = False,
    has_connector_ssh_key: bool = False,
) -> DatasourceWebhookContext:
    return DatasourceWebhookContext(
        datasource_id="ds-1",
        workspace_id="ws-1",
        alias="repo",
        source_nature="SOURCE_CODE",
        target_ref=target_ref,
        target_scope=None,
        fingerprint_hash=None,
        freshness_status="PENDING_INITIAL_SYNC",
        connector_id=connector_id,
        connector_base_url=connector_base_url,
        connector_scheme="GITHUB" if connector_id else "git",
        webhook_secret_encrypted=None,
        codegraph_enabled=True,
        codegraph_auth_mode=codegraph_auth_mode,
        codegraph_owner_user_id=None,
        codegraph_status="INDEXING",
        datasource_uri=datasource_uri,
        connector_auth_mode=connector_auth_mode,
        has_datasource_ssh_key=has_datasource_ssh_key,
        has_connector_ssh_key=has_connector_ssh_key,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("sha_out", [SHA40, SHA64])
async def test_shallow_clone_public_https_argv_env_and_sha(tmp_path: Path, sha_out: str) -> None:
    calls: list[tuple[list[str], dict[str, str]]] = []
    target_dir = tmp_path / "ws-1" / "ds-1"

    async def _runner(argv: list[str], env: dict[str, str], _t: float) -> tuple[int, str, str]:
        calls.append((argv, dict(env)))
        if argv[1] == "-c":
            return 0, "", ""
        return 0, f"{sha_out.upper()}\n", ""

    res = await sync_git_repository_shallow(
        "https://github.com/org/repo.git",
        target_dir,
        target_ref="refs/heads/main",
        runner=_runner,
    )
    assert res.operation == "clone"
    assert res.head_sha == sha_out.lower()
    clone_argv, clone_env = calls[0]
    assert clone_argv == [
        "git",
        "-c",
        "http.followRedirects=false",
        "clone",
        "--depth=1",
        "--single-branch",
        "--branch",
        "main",
        "--",
        "https://github.com/org/repo.git",
        str(target_dir),
    ]
    assert clone_env["GIT_TERMINAL_PROMPT"] == "0"
    assert clone_env["GCM_INTERACTIVE"] == "never"
    assert clone_env["GIT_CONFIG_GLOBAL"] == "/dev/null"
    assert clone_env["GIT_CONFIG_NOSYSTEM"] == "1"
    assert "GIT_CONFIG_COUNT" not in clone_env
    assert calls[1][0] == ["git", "-C", str(target_dir), "rev-parse", "HEAD"]


@pytest.mark.asyncio
async def test_shallow_fetch_existing_git_dir_with_pat_header(tmp_path: Path) -> None:
    target_dir = tmp_path / "ws-1" / "ds-1"
    (target_dir / ".git").mkdir(parents=True)
    calls: list[tuple[list[str], dict[str, str]]] = []

    async def _runner(argv: list[str], env: dict[str, str], _t: float) -> tuple[int, str, str]:
        calls.append((argv, dict(env)))
        return (0, "", "") if "fetch" in argv else (0, f"{SHA40}\n", "")

    res = await sync_git_repository_shallow(
        "https://github.com/org/private.git",
        target_dir,
        pat_token=TEST_PAT,
        target_ref="main",
        runner=_runner,
    )
    assert res.operation == "fetch"
    assert res.head_sha == SHA40
    fetch_argv, fetch_env = calls[0]
    assert fetch_argv == [
        "git",
        "-c",
        "http.followRedirects=false",
        "-C",
        str(target_dir),
        "fetch",
        "--depth=1",
        "--",
        "https://github.com/org/private.git",
        "main",
    ]
    expected_b64 = base64.b64encode(f"x-access-token:{TEST_PAT}".encode()).decode("ascii")
    assert fetch_env["GIT_ALLOW_PROTOCOL"] == "http:https:ssh"
    assert fetch_env["GIT_CONFIG_COUNT"] == "1"
    assert fetch_env["GIT_CONFIG_KEY_0"] == "http.extraHeader"
    assert fetch_env["GIT_CONFIG_VALUE_0"] == f"Authorization: Basic {expected_b64}"
    assert calls[1][0] == ["git", "-C", str(target_dir), "reset", "--hard", "FETCH_HEAD"]
    assert calls[2][0] == ["git", "-C", str(target_dir), "rev-parse", "FETCH_HEAD"]


@pytest.mark.asyncio
async def test_shallow_clone_ephemeral_0600_ssh_key_and_cleanup(tmp_path: Path) -> None:
    kp = generate_ed25519_deploy_keypair(comment="story3")
    target_dir = tmp_path / "ws-1" / "ds-ssh"
    seen_key_path: list[str] = []

    async def _runner(argv: list[str], env: dict[str, str], _t: float) -> tuple[int, str, str]:
        ssh_cmd = env["GIT_SSH_COMMAND"]
        assert "StrictHostKeyChecking=accept-new" in ssh_cmd
        assert "IdentitiesOnly=yes" in ssh_cmd
        key_path = ssh_cmd.split("-i ", 1)[1].split(" ", 1)[0].strip("'\"")
        seen_key_path.append(key_path)
        assert stat.S_IMODE(os.stat(key_path).st_mode) == 0o600
        assert Path(key_path).read_text(encoding="utf-8").strip() == kp.private_key_pem.strip()
        return (0, "", "") if "clone" in argv else (0, f"{SHA40}\n", "")

    res = await sync_git_repository_shallow(
        "git@github.com:org/private.git",
        target_dir,
        ssh_private_key_pem=kp.private_key_pem,
        runner=_runner,
    )
    assert res.normalized_uri == "ssh://git@github.com/org/private.git"
    assert seen_key_path and not Path(seen_key_path[0]).exists()


@pytest.mark.asyncio
async def test_shallow_sync_rejects_invalid_sha_and_classifies_failures(tmp_path: Path) -> None:
    target_dir = tmp_path / "ws-1" / "ds-bad"

    async def _bad_sha(argv: list[str], _env: dict[str, str], _t: float) -> tuple[int, str, str]:
        return (0, "", "") if "clone" in argv else (0, "not-a-sha\n", "")

    with pytest.raises(GitTransportError, match="invalid commit SHA"):
        await sync_git_repository_shallow(
            "https://github.com/org/repo.git", target_dir, runner=_bad_sha
        )

    async def _auth_fail(_argv: list[str], _env: dict[str, str], _t: float) -> tuple[int, str, str]:
        return 128, "", "fatal: Authentication failed for 'https://github.com/org/repo.git'"

    with pytest.raises(GitTransportAuthError) as exc_info:
        await sync_git_repository_shallow(
            "https://github.com/org/repo.git", target_dir, runner=_auth_fail
        )
    assert exc_info.value.status_code == "AUTH_FAILED"

    async def _rev_fail(argv: list[str], _env: dict[str, str], _t: float) -> tuple[int, str, str]:
        if "clone" in argv:
            return 0, "", ""
        return 128, "", f"fatal: bad revision {TEST_PAT}"

    with pytest.raises(GitTransportError) as rev_exc:
        await sync_git_repository_shallow(
            "https://github.com/org/repo.git",
            target_dir,
            pat_token=TEST_PAT,
            runner=_rev_fail,
        )
    assert TEST_PAT not in str(rev_exc.value)
    assert rev_exc.value.status_code == "UNREACHABLE"


@pytest.mark.asyncio
async def test_shallow_sync_default_runner_uses_subprocess_exec_and_cleans_stale_dir(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import asyncio

    target_dir = tmp_path / "ws-1" / "ds-exec"
    target_dir.mkdir(parents=True)
    (target_dir / "stale.txt").write_text("stale", encoding="utf-8")
    exec_calls: list[tuple[tuple[str, ...], dict[str, Any]]] = []

    class _FakeProc:
        def __init__(self, stdout_b: bytes) -> None:
            self.returncode = 0
            self._out = stdout_b

        async def communicate(self) -> tuple[bytes, bytes]:
            return self._out, b""

    async def _fake_exec(*argv: str, **kwargs: Any) -> _FakeProc:
        exec_calls.append((argv, kwargs))
        return _FakeProc(b"" if "clone" in argv else f"{SHA40}\n".encode())

    def _forbidden_shell(*_a: Any, **_kw: Any) -> Any:
        raise AssertionError("create_subprocess_shell must never be called")

    monkeypatch.setattr(asyncio, "create_subprocess_exec", _fake_exec)
    monkeypatch.setattr(asyncio, "create_subprocess_shell", _forbidden_shell)
    res = await sync_git_repository_shallow(
        "https://github.com/org/repo.git", target_dir, target_ref="refs/heads/main", runner=None
    )
    assert res.head_sha == SHA40
    assert not (target_dir / "stale.txt").exists()
    assert exec_calls[0][0][0] == "git" and "--depth=1" in exec_calls[0][0]
    assert exec_calls[0][1]["env"]["GIT_TERMINAL_PROMPT"] == "0"
    with pytest.raises(ValidationDomainError):
        await sync_git_repository_shallow(
            "https://github.com/org/repo.git", target_dir, target_ref="refs/heads/-evil"
        )


async def _run_job(
    monkeypatch: pytest.MonkeyPatch,
    ctx: DatasourceWebhookContext,
    tmp_path: Path,
    *,
    ws_id: str = "ws-1",
    ds_id: str = "ds-1",
    git_runner: Any = None,
) -> tuple[Any, list[dict[str, Any]]]:
    updates: list[dict[str, Any]] = []

    async def _rec(_engine: Any, **kw: Any) -> None:
        updates.append(kw)

    monkeypatch.setattr(idx_mod, "update_datasource_freshness_state", _rec)
    monkeypatch.setattr(
        idx_mod,
        "get_datasource_webhook_context_from_postgres18",
        lambda *_a, **_kw: _async_val(ctx),
    )

    async def _ok_sidecar() -> bool:
        return True

    res = await idx_mod.execute_codegraph_index_job_async(
        workspace_id=ws_id,
        datasource_id=ds_id,
        trace_id=TRACE_ID,
        storage_root=tmp_path,
        engine=object(),  # type: ignore[arg-type]
        git_runner=git_runner,
        sidecar_probe=_ok_sidecar,
    )
    return res, updates


@pytest.mark.asyncio
async def test_worker_public_https_and_failure_status_propagation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pub_ctx = _make_ctx(connector_id=None, connector_base_url=None)

    async def _ok_git(argv: list[str], _env: dict[str, str], _t: float) -> tuple[int, str, str]:
        return (0, "", "") if "clone" in argv else (0, f"{SHA40}\n", "")

    res_ok, updates = await _run_job(monkeypatch, pub_ctx, tmp_path, git_runner=_ok_git)
    assert res_ok.status == "READY" and res_ok.head_sha == SHA40
    assert (
        updates[-1]["freshness_status"] == "SYNCED" and updates[-1]["codegraph_status"] == "READY"
    )
    assert updates[-1]["codegraph_head_sha"] == SHA40 and updates[-1]["last_sync_at"] is not None

    ssh_ctx = _make_ctx(
        connector_id=None, connector_base_url=None, datasource_uri="git@github.com:org/private.git"
    )
    monkeypatch.setattr(
        idx_mod, "resolve_codegraph_ssh_private_key", lambda *_a, **_kw: _async_val(None)
    )
    res_missing, updates = await _run_job(monkeypatch, ssh_ctx, tmp_path)
    assert res_missing.status == "PAUSED_REFERENT_RENEWAL_REQUIRED"
    assert updates[-1]["freshness_status"] == "SYNC_ERROR"
    assert updates[-1]["codegraph_status"] == "PAUSED_REFERENT_RENEWAL_REQUIRED"

    async def _auth_git(_a: list[str], _e: dict[str, str], _t: float) -> tuple[int, str, str]:
        return 128, "", "Permission denied (publickey)."

    res_auth, updates = await _run_job(monkeypatch, pub_ctx, tmp_path, git_runner=_auth_git)
    assert res_auth.status == "PAUSED_REFERENT_RENEWAL_REQUIRED"
    assert updates[-1]["freshness_status"] == "SYNC_ERROR"
    assert updates[-1]["codegraph_status"] == "PAUSED_REFERENT_RENEWAL_REQUIRED"

    async def _net_git(_a: list[str], _e: dict[str, str], _t: float) -> tuple[int, str, str]:
        return 128, "", "fatal: Could not resolve host: github.com"

    with pytest.raises(GitTransportError):
        await _run_job(monkeypatch, pub_ctx, tmp_path, git_runner=_net_git)


@pytest.mark.asyncio
async def test_worker_security_guards_bound_uri_tenant_and_pat_precedence(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    cred_called = False

    async def _pat_tok(*_a: Any, **_kw: Any) -> tuple[str, str]:
        nonlocal cred_called
        cred_called = True
        return TEST_PAT, "SERVICE_ACCOUNT"

    async def _fail_ssh(*_a: Any, **_kw: Any) -> str:
        raise AssertionError("SSH key must not be used for PAT connector HTTPS repo")

    monkeypatch.setattr(idx_mod, "resolve_codegraph_indexer_token", _pat_tok)
    monkeypatch.setattr(idx_mod, "resolve_codegraph_ssh_private_key", _fail_ssh)

    for bad_uri, base_url, conn_id in (
        ("http://169.254.169.254/latest/meta-data", None, None),
        ("--upload-pack=evil", None, None),
        ("https://evil.example/org/repo.git", "https://github.com", "conn-1"),
        ("http://github.com/org/repo.git", "https://github.com", "conn-1"),
    ):
        cred_called = False
        bad_ctx = _make_ctx(
            connector_id=conn_id, connector_base_url=base_url, datasource_uri=bad_uri
        )
        with pytest.raises(UnsafeConnectorEndpointUrlError):
            await _run_job(monkeypatch, bad_ctx, tmp_path, ds_id="ds-guard")
        assert cred_called is False and not (tmp_path / "ws-1" / "ds-guard").exists()

    with pytest.raises(ValidationDomainError, match="workspace_id mismatch"):
        await _run_job(monkeypatch, _make_ctx(connector_id="conn-1"), tmp_path, ws_id="ws-other")

    pat_ctx = _make_ctx(
        connector_id="conn-1",
        connector_auth_mode="PERSONAL_ACCESS_TOKEN",
        has_connector_ssh_key=True,
        has_datasource_ssh_key=True,
    )

    async def _ok_pat(argv: list[str], env: dict[str, str], _t: float) -> tuple[int, str, str]:
        assert env.get("GIT_CONFIG_COUNT") == "1"
        return (0, "", "") if "clone" in argv else (0, f"{SHA40}\n", "")

    res_pat, _ = await _run_job(monkeypatch, pat_ctx, tmp_path, git_runner=_ok_pat)
    assert res_pat.status == "READY" and res_pat.head_sha == SHA40


async def _async_val(val: Any) -> Any:
    return val
