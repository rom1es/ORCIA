"""L1a Unit Tests for Ed25519 Deploy Keys, Git Probe (`git_probe.py`) & API Routes."""

from __future__ import annotations

import base64
import hashlib
import os
import stat
from collections.abc import Awaitable
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock

import pytest
from cryptography.hazmat.primitives import serialization
from fastapi import Request

from orcia_api.routers._git_connector_probe_routes import (
    generate_connector_ssh_deploy_key,
    generate_datasource_ssh_deploy_key,
    probe_enterprise_connector_git,
    probe_workspace_datasource_git,
)
from orcia_api.routers.enterprise_connectors import create_enterprise_connector
from orcia_api.schemas.enterprise_connectors import (
    EnterpriseConnectorCreateRequest,
    GitProbeRequest,
    GitProbeResponse,
    SshDeployKeyResponse,
)
from orcia_connectors.git_probe import (
    GitCommandRunner,
    GitProbeResult,
    _classify_git_failure,
    _extract_head_sha,
    _scrub_secrets,
    probe_git_remote,
)
from orcia_core.permissions import build_default_auth_and_org_service
from orcia_core.permissions.enterprise_connectors_crypto import (
    extract_url_host,
    generate_ed25519_deploy_keypair,
)
from orcia_core.permissions.errors import (
    CodegraphWorkspaceLeadRequiredError,
    ObserverModeReadOnlyError,
    ResourceNotFoundError,
    UnsafeConnectorEndpointUrlError,
    ValidationDomainError,
)

CANARY_PAT = "ghp_CANARYSECRET1234567890abcdef"  # pragma: allowlist secret


def test_ed25519_keypair_and_scp_host_extraction() -> None:
    kp = generate_ed25519_deploy_keypair(comment="orcia-test")
    assert kp.public_key.startswith("ssh-ed25519 ") and kp.public_key.endswith(" orcia-test")
    assert kp.fingerprint.startswith("SHA256:") and not kp.fingerprint.endswith("=")
    openssh_hdr = "BEGIN OPENSSH " + "PRIVATE KEY"
    assert openssh_hdr in kp.private_key_pem
    assert "PRIVATE KEY" not in repr(kp)
    wire = base64.b64decode(kp.public_key.split()[1].encode("ascii"))
    exp_fp = base64.b64encode(hashlib.sha256(wire).digest()).decode("ascii").rstrip("=")
    assert kp.fingerprint == f"SHA256:{exp_fp}"
    loaded = serialization.load_ssh_private_key(kp.private_key_pem.encode("ascii"), password=None)
    pub_b = loaded.public_key().public_bytes(
        serialization.Encoding.OpenSSH, serialization.PublicFormat.OpenSSH
    )
    assert pub_b.decode("ascii") == " ".join(kp.public_key.split()[:2])
    assert generate_ed25519_deploy_keypair().public_key.endswith(" orcia-deploy-key")
    assert generate_ed25519_deploy_keypair(comment=" a\r\nb  ").public_key.endswith(" a b")
    assert len(generate_ed25519_deploy_keypair(comment="   ").public_key.split()) == 2
    host_cases = [
        ("git@github.com:org/repo.git", "github.com"),
        ("git@GitHub.COM:org/repo.git", "github.com"),
        ("git@[2001:DB8::1]:org/repo.git", "2001:db8::1"),
        ("ssh://git@gitlab.corp/r.git", "gitlab.corp"),
        ("  https://GitHub.COM/org/repo  ", "github.com"),
        ("", "default"),
        ("not-a-url", "default"),
    ]
    for raw_u, exp_h in host_cases:
        assert extract_url_host(raw_u) == exp_h


def _chk_fail(r: GitProbeResult, code: str, uri: str) -> None:
    assert (r.reachable, r.status_code, r.head_sha, r.normalized_uri) == (False, code, None, uri)


@pytest.mark.asyncio
async def test_probe_git_remote_pat_header_and_secret_scrubbing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ORCIA_TEST_ENV_LEAK", "must-not-leak")
    seen: dict[str, object] = {}

    s_main, s_feat = "a" * 40, "b" * 40

    async def _ok_r(argv: list[str], env: dict[str, str], timeout: float) -> tuple[int, str, str]:
        seen["argv"] = argv
        seen["env"] = env
        seen["timeout"] = timeout
        return (0, f"{s_main}\trefs/heads/main\n{s_feat}\trefs/heads/feature\n", "")

    ok_res = await probe_git_remote(
        "https://github.com/org/repo/",
        pat_token=f"  {CANARY_PAT}  ",
        target_ref="feature",
        timeout_seconds=4.25,
        runner=_ok_r,
    )
    assert ok_res.reachable and ok_res.status_code == "OK" and ok_res.remediation is None
    assert ok_res.normalized_uri == "https://github.com/org/repo"
    assert ok_res.head_sha == s_feat
    assert ok_res.latency_ms >= 0 and seen["timeout"] == 4.25
    assert seen["argv"] == [
        "git",
        "-c",
        "http.followRedirects=false",
        "ls-remote",
        "--heads",
        "--",
        "https://github.com/org/repo",
    ]
    env = seen["env"]
    assert isinstance(env, dict) and "ORCIA_TEST_ENV_LEAK" not in env and "HOME" not in env
    assert env["GIT_CONFIG_GLOBAL"] == "/dev/null" and env["GIT_CONFIG_NOSYSTEM"] == "1"
    assert env["GIT_TERMINAL_PROMPT"] == "0" and env["GCM_INTERACTIVE"] == "never"
    assert env["GIT_CONFIG_COUNT"] == "1" and env["GIT_CONFIG_KEY_0"] == "http.extraHeader"
    expected_b64 = base64.b64encode(f"x-access-token:{CANARY_PAT}".encode()).decode("ascii")
    assert env["GIT_CONFIG_VALUE_0"] == f"Authorization: Basic {expected_b64}"

    await probe_git_remote("ssh://git@github.com/org/repo.git", pat_token=CANARY_PAT, runner=_ok_r)
    assert "GIT_CONFIG_COUNT" not in seen["env"] and seen["timeout"] == 10.0  # type: ignore[operator]
    await probe_git_remote("http://git.corp.local/org/repo.git", pat_token="   ", runner=_ok_r)
    assert "GIT_CONFIG_COUNT" not in seen["env"]  # type: ignore[operator]

    def _err_r(stderr_msg: str) -> GitCommandRunner:
        async def _r(_a: list[str], _e: dict[str, str], _t: float) -> tuple[int, str, str]:
            return (128, "", stderr_msg)

        return _r

    fail_res = await probe_git_remote(
        "https://github.com/org/repo.git",
        pat_token=CANARY_PAT,
        runner=_err_r(
            f"fatal: Authentication failed for https://x:{CANARY_PAT}@github.com/org/repo.git"
        ),
    )
    _chk_fail(fail_res, "AUTH_FAILED", "https://github.com/org/repo.git")
    assert fail_res.remediation is not None and CANARY_PAT not in fail_res.remediation
    unreach_res = await probe_git_remote(
        "http://git.corp.local/org/repo.git",
        pat_token=CANARY_PAT,
        runner=_err_r(f"connect error token={CANARY_PAT} b64={expected_b64}"),
    )
    _chk_fail(unreach_res, "UNREACHABLE", "http://git.corp.local/org/repo.git")
    assert (
        unreach_res.remediation
        == "Git remote unreachable: connect error token=[REDACTED] b64=[REDACTED]"
    )


@pytest.mark.asyncio
async def test_probe_git_remote_ssh_0600_cleanup_timeout_and_unreachable() -> None:
    kp = generate_ed25519_deploy_keypair()
    observed_key_paths: list[str] = []

    async def _ssh_fail(_a: list[str], env: dict[str, str], _t: float) -> tuple[int, str, str]:
        ssh_cmd = env["GIT_SSH_COMMAND"]
        for opt in [
            "IdentitiesOnly=yes",
            "StrictHostKeyChecking=accept-new",
            "UserKnownHostsFile=/dev/null",
            "GlobalKnownHostsFile=/dev/null",
            "BatchMode=yes",
            "ConnectTimeout=10",
        ]:
            assert f"-o {opt}" in ssh_cmd
        key_file = ssh_cmd.split("-i ", 1)[1].split(" ", 1)[0]
        observed_key_paths.append(key_file)
        assert os.path.basename(key_file).startswith("orcia-ssh-") and key_file.endswith(".pem")
        assert os.path.exists(key_file) and stat.S_IMODE(os.stat(key_file).st_mode) == 0o600
        with open(key_file, encoding="utf-8") as fh:
            assert fh.read() == kp.private_key_pem.rstrip() + "\n"
        return (128, "", f"fatal: Could not resolve hostname. {kp.private_key_pem}")

    ssh_pem = kp.private_key_pem
    res = await probe_git_remote(
        "git@github.com:org/repo.git", ssh_private_key_pem=ssh_pem, runner=_ssh_fail
    )
    _chk_fail(res, "UNREACHABLE", "ssh://git@github.com/org/repo.git")
    assert (
        len(observed_key_paths) == 1
        and not os.path.exists(observed_key_paths[0])
        and ssh_pem not in (res.remediation or "")
    )

    async def _to_runner(_a: list[str], env: dict[str, str], _t: float) -> tuple[int, str, str]:
        observed_key_paths.append(env["GIT_SSH_COMMAND"].split("-i ", 1)[1].split(" ", 1)[0])
        raise TimeoutError("timed out")

    to_res = await probe_git_remote(
        "ssh://git@gitlab.corp/r.git", ssh_private_key_pem=ssh_pem, runner=_to_runner
    )
    _chk_fail(to_res, "TIMEOUT", "ssh://git@gitlab.corp/r.git")
    assert (
        to_res.remediation
        == "Git remote probe timed out. Verify network connectivity and firewall rules."
    )
    assert (
        to_res.latency_ms >= 0
        and len(observed_key_paths) == 2
        and not os.path.exists(observed_key_paths[1])
    )

    async def _os_runner(_a: list[str], env: dict[str, str], _t: float) -> tuple[int, str, str]:
        assert "GIT_SSH_COMMAND" not in env
        raise OSError(f"git exec error with {CANARY_PAT}")

    os_res = await probe_git_remote(
        "https://github.com/org/repo.git",
        pat_token=CANARY_PAT,
        ssh_private_key_pem="   ",
        runner=_os_runner,
    )
    _chk_fail(os_res, "UNREACHABLE", "https://github.com/org/repo.git")
    assert os_res.remediation == "Git probe execution failed: git exec error with [REDACTED]"

    async def _never(_a: list[str], _e: dict[str, str], _t: float) -> tuple[int, str, str]:
        raise AssertionError("must not execute runner")

    with pytest.raises(UnsafeConnectorEndpointUrlError) as blocked_exc:
        await probe_git_remote(
            "git@169.254.169.254:o/r.git",
            ssh_private_key_pem=ssh_pem,
            instance="/probe-check",
            runner=_never,
        )
    assert blocked_exc.value.instance == "/probe-check"


@pytest.mark.asyncio
async def test_connector_and_datasource_ssh_key_and_probe_routes_rbac(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    auth_svc = build_default_auth_and_org_service()

    async def _fake_r(_a: list[str], _e: dict[str, str], _t: float) -> tuple[int, str, str]:
        return (0, "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\trefs/heads/main\n", "")

    state = SimpleNamespace(
        auth_service=auth_svc, enterprise_connectors_service=None, git_probe_runner=_fake_r
    )

    def _req(path: str, persona: str = "karim", headers: dict[str, str] | None = None) -> Request:
        return cast(
            Request,
            SimpleNamespace(
                headers={"x-orcia-persona": persona, **(headers or {})},
                url=SimpleNamespace(path=path),
                state=SimpleNamespace(trace_id="0" * 32),
                app=SimpleNamespace(state=state),
            ),
        )

    async def _raises(exc_cls: type[Exception], coro: Awaitable[object]) -> None:
        with pytest.raises(exc_cls):
            await coro

    c_p, ds_p = "/api/v1/settings/connectors", "/api/v1/workspaces/ws-1/datasources/ds-1"
    created = await create_enterprise_connector(
        request=_req(c_p),
        payload=EnterpriseConnectorCreateRequest(
            connector_kind="GITHUB", name="GitHub Cloud", base_url="", auth_mode="SSH_DEPLOY_KEY"
        ),
    )
    assert created.connector_kind == "GITHUB" and created.base_url == "https://github.com"
    await _raises(
        ValidationDomainError,
        create_enterprise_connector(
            request=_req(c_p),
            payload=EnterpriseConnectorCreateRequest(
                connector_kind="GITHUB", name="Bad GitHub", base_url="", auth_mode="OIDC_FEDERATION"
            ),
        ),
    )

    async def _c_ssh(cid: str, h: dict[str, str] | None = None) -> SshDeployKeyResponse:
        return await generate_connector_ssh_deploy_key(
            request=_req(f"{c_p}/{cid}/ssh-key", headers=h), connector_id=cid
        )

    async def _c_probe(
        cid: str, uri: str | None = None, h: dict[str, str] | None = None
    ) -> GitProbeResponse:
        return await probe_enterprise_connector_git(
            request=_req(f"{c_p}/{cid}/probe", headers=h),
            connector_id=cid,
            payload=GitProbeRequest(repository_uri=uri) if uri else None,
        )

    async def _d_ssh(
        persona: str = "karim", h: dict[str, str] | None = None
    ) -> SshDeployKeyResponse:
        return await generate_datasource_ssh_deploy_key(
            request=_req(f"{ds_p}/ssh-key", persona, h), workspace_id="ws-1", datasource_id="ds-1"
        )

    async def _d_probe(uri: str | None = None, h: dict[str, str] | None = None) -> GitProbeResponse:
        return await probe_workspace_datasource_git(
            request=_req(f"{ds_p}/probe", headers=h),
            workspace_id="ws-1",
            datasource_id="ds-1",
            payload=GitProbeRequest(repository_uri=uri) if uri else None,
        )

    obs_hdr = {"x-orcia-access-mode": "READ_ONLY_OBSERVER"}
    await _raises(ObserverModeReadOnlyError, _c_ssh(created.id, obs_hdr))
    await _raises(ObserverModeReadOnlyError, _c_probe(created.id, h=obs_hdr))

    ssh_res = await _c_ssh(created.id)
    assert ssh_res.ssh_public_key.startswith("ssh-ed25519 ")
    assert ssh_res.ssh_key_fingerprint.startswith("SHA256:")
    assert "PRIVATE KEY" not in ssh_res.model_dump_json()

    await _raises(ResourceNotFoundError, _c_ssh("missing"))
    await _raises(ResourceNotFoundError, _c_probe("missing"))
    bad_uris = ["http://169.254.169.254/a", "https://attacker.example/r.git"] + [
        "http://github.com/org/repo.git"
    ]
    for bad_uri in bad_uris:
        await _raises(UnsafeConnectorEndpointUrlError, _c_probe(created.id, bad_uri))

    probe_res = await _c_probe(created.id, "git@github.com:org/repo.git")
    assert probe_res.reachable and probe_res.status_code == "OK" and probe_res.head_sha == "a" * 40

    mod = "orcia_api.routers._git_connector_probe_routes"
    monkeypatch.setattr(f"{mod}.enforce_personal_workspace_isolation", AsyncMock(return_value=None))
    await _raises(ObserverModeReadOnlyError, _d_ssh(h=obs_hdr))
    await _raises(ObserverModeReadOnlyError, _d_probe(h=obs_hdr))
    for hdrs in (None, {"x-orcia-role": "TEAM_LEAD"}):
        await _raises(CodegraphWorkspaceLeadRequiredError, _d_ssh("nadia", hdrs))
    await _raises(ResourceNotFoundError, _d_probe())
    monkeypatch.setattr(f"{mod}.is_pg_runtime_active", lambda: True)
    monkeypatch.setattr(f"{mod}.get_or_create_shared_db_engine", lambda _req: SimpleNamespace())
    for target_uri, override_uri in [
        ("http://169.254.169.254/a", None),
        ("https://github.com/org/repo.git", "https://attacker.example/r.git"),
        ("https://github.com/org/repo.git", "http://github.com/org/repo.git"),
    ]:
        cred = SimpleNamespace(
            target_uri=target_uri, pat_token=None, ssh_private_key_pem=None, target_ref=None
        )
        monkeypatch.setattr(
            f"{mod}.load_datasource_probe_credentials_on_postgres18", AsyncMock(return_value=cred)
        )
        await _raises(UnsafeConnectorEndpointUrlError, _d_probe(override_uri))


def test_git_probe_scrub_extract_sha_and_failure_classification_matrices() -> None:
    assert _scrub_secrets("", ["", "abc"]) == ""
    pem_hdr = "-----BEGIN RSA " + "PRIVATE KEY-----"
    pem_end = "-----END RSA " + "PRIVATE KEY-----"
    tok_sample = "glpat-abcdefghij12345"  # pragma: allowlist secret
    url_sample = "https://bob:pw@git.corp/r.git"  # pragma: allowlist secret
    raw_txt = (
        f"{pem_hdr}\nabc\n{pem_end} {tok_sample} Authorization: Bearer tok123 {url_sample} secret1"
    )
    scrubbed = _scrub_secrets(raw_txt, ["", "secret1"])
    assert scrubbed == (
        "[REDACTED_PRIVATE_KEY] [REDACTED_TOKEN] Authorization: Bearer [REDACTED] "
        "https://[REDACTED]@git.corp/r.git [REDACTED]"
    )
    assert _extract_head_sha("", "main") is None and _extract_head_sha("bad\n", None) is None
    sha64, sha40, sha_master = "a" * 64, "b" * 40, "c" * 40
    ls_out = (
        f"  {sha64}\trefs/tags/v1.0\n{sha40}\trefs/heads/feature\n{sha_master}\trefs/heads/master\n"
    )
    assert _extract_head_sha(ls_out, "refs/tags/v1.0") == sha64
    assert _extract_head_sha(ls_out, " /feature ") == sha40
    assert _extract_head_sha(ls_out, "missing") == sha_master == _extract_head_sha(ls_out, "   ")
    assert _extract_head_sha(f"{sha40}\trefs/heads/other\n", None) == sha40
    m1 = ("PERMISSION DENIED", "publickey denied", "could not read Username")
    m2 = ("invalid credentials", "access denied", "HTTP 401", "HTTP 403")
    for msg in (*m1, *m2):
        assert _classify_git_failure(msg)[0] == "AUTH_FAILED"
    for msg in ("Repository does not exist", "error 404", "Project NOT FOUND"):
        code, rem = _classify_git_failure(msg)
        assert code == "NOT_FOUND" and "404" in rem
    assert _classify_git_failure("   ")[0] == "UNREACHABLE"
    assert "Verify hostname" in _classify_git_failure("   ")[1]
    long_code, long_rem = _classify_git_failure("  err  " + ("x" * 250))
    assert long_code == "UNREACHABLE" and long_rem == f"Git remote unreachable: err {'x' * 196}"
