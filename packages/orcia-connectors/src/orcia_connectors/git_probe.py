"""Live Git remote reachability prober (`git ls-remote`, `shell=False`, `INV-1`, `INV-2`)."""

from __future__ import annotations

import asyncio
import base64
import contextlib
import os
import re
import shlex
import tempfile
import time
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass
from typing import Literal

from orcia_core.permissions.enterprise_connectors_crypto import (
    normalize_and_validate_git_uri,
)

GitProbeStatusCode = Literal["OK", "AUTH_FAILED", "NOT_FOUND", "UNREACHABLE", "TIMEOUT"]
GitCommandRunner = Callable[[list[str], dict[str, str], float], Awaitable[tuple[int, str, str]]]

_PEM_BLOCK_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
    re.DOTALL,
)
_KNOWN_TOKEN_RE = re.compile(r"(?:ghp|gho|ghu|ghs|github_pat|glpat)[_-][A-Za-z0-9_-]{8,}")
_AUTH_HEADER_RE = re.compile(r"(?i)(authorization:\s*(?:bearer|basic)\s+)\S+")
_URL_CREDS_RE = re.compile(r"(https?://)[^:@/\s]+:[^@/\s]+@")
_LS_REMOTE_LINE_RE = re.compile(r"^([0-9a-fA-F]{40,64})\s+(\S+)$")


@dataclass(frozen=True, slots=True)
class GitProbeResult:
    """Structured result of a live Git remote reachability probe."""

    reachable: bool
    status_code: GitProbeStatusCode
    head_sha: str | None
    latency_ms: int
    remediation: str | None = None
    normalized_uri: str | None = None


def _scrub_secrets(text: str, secrets: Iterable[str]) -> str:
    cleaned = text or ""
    for secret in secrets:
        if secret:
            cleaned = cleaned.replace(secret, "[REDACTED]")
    cleaned = _PEM_BLOCK_RE.sub("[REDACTED_PRIVATE_KEY]", cleaned)
    cleaned = _KNOWN_TOKEN_RE.sub("[REDACTED_TOKEN]", cleaned)
    cleaned = _AUTH_HEADER_RE.sub(r"\1[REDACTED]", cleaned)
    return _URL_CREDS_RE.sub(r"\1[REDACTED]@", cleaned)


def _extract_head_sha(stdout: str, target_ref: str | None) -> str | None:
    refs: list[tuple[str, str]] = []
    for line in (stdout or "").splitlines():
        match = _LS_REMOTE_LINE_RE.match(line.strip())
        if match:
            refs.append((match.group(1), match.group(2)))
    if not refs:
        return None
    if target_ref and target_ref.strip():
        clean_ref = target_ref.strip()
        wanted = (
            clean_ref if clean_ref.startswith("refs/") else f"refs/heads/{clean_ref.lstrip('/')}"
        )
        for sha, ref_name in refs:
            if ref_name == wanted:
                return sha
    for preferred in ("refs/heads/main", "refs/heads/master"):
        for sha, ref_name in refs:
            if ref_name == preferred:
                return sha
    return refs[0][0]


def _classify_git_failure(scrubbed_stderr: str) -> tuple[GitProbeStatusCode, str]:
    low = scrubbed_stderr.lower()
    if any(
        tok in low
        for tok in (
            "authentication failed",
            "permission denied",
            "publickey",
            "could not read username",
            "invalid credentials",
            "access denied",
            " 401",
            " 403",
        )
    ):
        return (
            "AUTH_FAILED",
            "Authentication failed (401/403). Verify the PAT or add the Ed25519 deploy key.",
        )
    if any(tok in low for tok in ("does not exist", " 404", "not found")):
        return (
            "NOT_FOUND",
            "Repository not found (404). Verify the repository URI and access scope.",
        )
    snippet = " ".join(scrubbed_stderr.split())[:200]
    msg = (
        f"Git remote unreachable: {snippet}"
        if snippet
        else "Git remote unreachable. Verify hostname, port, and network firewall rules."
    )
    return ("UNREACHABLE", msg)


async def _default_git_runner(
    argv: list[str],
    env: dict[str, str],
    timeout_seconds: float,
) -> tuple[int, str, str]:
    proc = await asyncio.create_subprocess_exec(
        *argv,
        env=env,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=timeout_seconds)
    except TimeoutError:
        with contextlib.suppress(ProcessLookupError):
            proc.kill()
        with contextlib.suppress(Exception):
            await proc.wait()
        raise
    return (
        int(proc.returncode or 0),
        stdout_b.decode("utf-8", errors="replace"),
        stderr_b.decode("utf-8", errors="replace"),
    )


async def probe_git_remote(
    remote_uri: str,
    *,
    pat_token: str | None = None,
    ssh_private_key_pem: str | None = None,
    target_ref: str | None = None,
    timeout_seconds: float = 10.0,
    instance: str | None = None,
    runner: GitCommandRunner | None = None,
) -> GitProbeResult:
    """Probe a Git remote via `git ls-remote --heads` (`shell=False`, scrubbed secrets)."""
    parsed = normalize_and_validate_git_uri(remote_uri, instance=instance)
    exec_runner = runner or _default_git_runner

    env: dict[str, str] = {
        k: v
        for k, v in os.environ.items()
        if k in ("PATH", "LANG", "LC_ALL", "SYSTEMROOT", "TMPDIR")
    }
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    env["GIT_CONFIG_GLOBAL"] = "/dev/null"
    env["GIT_CONFIG_NOSYSTEM"] = "1"

    secrets: list[str] = []
    if pat_token and pat_token.strip():
        clean_pat = pat_token.strip()
        secrets.append(clean_pat)
        if parsed.scheme in ("http", "https"):
            b64_auth = base64.b64encode(f"x-access-token:{clean_pat}".encode()).decode("ascii")
            secrets.append(b64_auth)
            env["GIT_CONFIG_COUNT"] = "1"
            env["GIT_CONFIG_KEY_0"] = "http.extraHeader"
            env["GIT_CONFIG_VALUE_0"] = f"Authorization: Basic {b64_auth}"

    key_path: str | None = None
    started = time.monotonic()
    try:
        if ssh_private_key_pem and ssh_private_key_pem.strip():
            secrets.append(ssh_private_key_pem.strip())
            fd, key_path = tempfile.mkstemp(prefix="orcia-ssh-", suffix=".pem")
            try:
                os.fchmod(fd, 0o600)
                os.write(fd, (ssh_private_key_pem.rstrip() + "\n").encode("utf-8"))
            finally:
                os.close(fd)
            env["GIT_SSH_COMMAND"] = (
                f"ssh -i {shlex.quote(key_path)} -o IdentitiesOnly=yes "
                "-o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=/dev/null "
                "-o GlobalKnownHostsFile=/dev/null -o BatchMode=yes -o ConnectTimeout=10"
            )

        argv = [
            "git",
            "-c",
            "http.followRedirects=false",
            "ls-remote",
            "--heads",
            "--",
            parsed.normalized_uri,
        ]
        returncode, stdout, stderr = await exec_runner(argv, env, timeout_seconds)
        elapsed_ms = max(0, int((time.monotonic() - started) * 1000))
        if returncode == 0:
            return GitProbeResult(
                reachable=True,
                status_code="OK",
                head_sha=_extract_head_sha(stdout, target_ref),
                latency_ms=elapsed_ms,
                remediation=None,
                normalized_uri=parsed.normalized_uri,
            )

        scrubbed_err = _scrub_secrets(stderr, secrets)
        status_code, remediation = _classify_git_failure(scrubbed_err)
        return GitProbeResult(
            reachable=False,
            status_code=status_code,
            head_sha=None,
            latency_ms=elapsed_ms,
            remediation=remediation,
            normalized_uri=parsed.normalized_uri,
        )
    except TimeoutError:
        elapsed_ms = max(0, int((time.monotonic() - started) * 1000))
        return GitProbeResult(
            reachable=False,
            status_code="TIMEOUT",
            head_sha=None,
            latency_ms=elapsed_ms,
            remediation=(
                "Git remote probe timed out. Verify network connectivity and firewall rules."
            ),
            normalized_uri=parsed.normalized_uri,
        )
    except OSError as exc:
        elapsed_ms = max(0, int((time.monotonic() - started) * 1000))
        scrubbed_exc = _scrub_secrets(str(exc), secrets)
        return GitProbeResult(
            reachable=False,
            status_code="UNREACHABLE",
            head_sha=None,
            latency_ms=elapsed_ms,
            remediation=f"Git probe execution failed: {scrubbed_exc}",
            normalized_uri=parsed.normalized_uri,
        )
    finally:
        if key_path is not None:
            with contextlib.suppress(OSError):
                os.unlink(key_path)
