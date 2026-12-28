"""Hardened shallow Git transport (`clone`/`fetch --depth=1`, `shell=False`, `INV-1`, `INV-2`)."""

from __future__ import annotations

import base64
import contextlib
import os
import re
import shlex
import shutil
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from orcia_connectors.git_probe import (
    GitCommandRunner,
    GitProbeStatusCode,
    _classify_git_failure,
    _default_git_runner,
    _scrub_secrets,
)
from orcia_core.permissions.enterprise_connectors_crypto import (
    normalize_and_validate_git_uri,
)
from orcia_core.permissions.errors import ValidationDomainError

_VALID_HEX_SHA_RE = re.compile(r"^[0-9a-fA-F]{40}(?:[0-9a-fA-F]{24})?$")
_SAFE_TARGET_REF_RE = re.compile(r"^[A-Za-z0-9._/@][A-Za-z0-9._/@+\-]*$")


class GitTransportError(RuntimeError):
    """Sanitized Git clone/fetch transport failure (`INV-1`)."""

    def __init__(
        self,
        message: str,
        *,
        status_code: GitProbeStatusCode,
        remediation: str,
        normalized_uri: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.remediation = remediation
        self.normalized_uri = normalized_uri


class GitTransportAuthError(GitTransportError):
    """Deterministic Git authentication/authorization rejection (`401`/`403`/`publickey`)."""

    def __init__(
        self,
        message: str,
        *,
        remediation: str,
        normalized_uri: str | None = None,
    ) -> None:
        super().__init__(
            message,
            status_code="AUTH_FAILED",
            remediation=remediation,
            normalized_uri=normalized_uri,
        )


@dataclass(frozen=True, slots=True)
class GitShallowSyncResult:
    """Result of a hardened shallow `git clone` or `git fetch` synchronization."""

    head_sha: str
    operation: Literal["clone", "fetch"]
    normalized_uri: str
    target_dir: Path
    latency_ms: int


def _validate_target_ref(target_ref: str | None, *, instance: str | None = None) -> str | None:
    if target_ref is None:
        return None
    clean = target_ref.strip()
    if not clean:
        return None
    if (
        clean.startswith("-")
        or clean.startswith("/")
        or clean.endswith("/")
        or clean.endswith(".lock")
        or ".." in clean
        or "@{" in clean
        or any(ch.isspace() or ord(ch) < 32 for ch in clean)
        or _SAFE_TARGET_REF_RE.fullmatch(clean) is None
    ):
        raise ValidationDomainError(
            detail_override="Invalid Git target_ref: flag injection or unsafe ref syntax.",
            instance=instance,
        )
    return clean


def _build_git_env(
    *,
    scheme: str,
    pat_token: str | None,
    secrets: list[str],
) -> dict[str, str]:
    env: dict[str, str] = {
        k: v
        for k, v in os.environ.items()
        if k in ("PATH", "LANG", "LC_ALL", "SYSTEMROOT", "TMPDIR")
    }
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    env["GIT_CONFIG_GLOBAL"] = "/dev/null"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_ALLOW_PROTOCOL"] = "http:https:ssh"

    if pat_token and pat_token.strip():
        clean_pat = pat_token.strip()
        secrets.append(clean_pat)
        if scheme in ("http", "https"):
            b64_auth = base64.b64encode(f"x-access-token:{clean_pat}".encode()).decode("ascii")
            secrets.append(b64_auth)
            env["GIT_CONFIG_COUNT"] = "1"
            env["GIT_CONFIG_KEY_0"] = "http.extraHeader"
            env["GIT_CONFIG_VALUE_0"] = f"Authorization: Basic {b64_auth}"
    return env


def _build_sync_argv(
    *,
    normalized_uri: str,
    target_dir: Path,
    clean_ref: str | None,
) -> tuple[Literal["clone", "fetch"], list[str], list[str]]:
    if (target_dir / ".git").exists():
        sync_argv = [
            "git",
            "-c",
            "http.followRedirects=false",
            "-C",
            str(target_dir),
            "fetch",
            "--depth=1",
            "--",
            normalized_uri,
        ]
        if clean_ref is not None:
            sync_argv.append(clean_ref)
        return "fetch", sync_argv, ["git", "-C", str(target_dir), "rev-parse", "FETCH_HEAD"]

    if target_dir.exists() and any(target_dir.iterdir()):
        shutil.rmtree(target_dir)
    target_dir.parent.mkdir(parents=True, exist_ok=True)
    sync_argv = [
        "git",
        "-c",
        "http.followRedirects=false",
        "clone",
        "--depth=1",
        "--single-branch",
    ]
    if clean_ref is not None:
        branch_name = clean_ref
        if branch_name.startswith("refs/heads/"):
            branch_name = branch_name[len("refs/heads/") :]
        elif branch_name.startswith("refs/tags/"):
            branch_name = branch_name[len("refs/tags/") :]
        if not branch_name or branch_name.startswith("-"):
            raise ValidationDomainError(
                detail_override="Invalid Git target_ref: flag injection or empty branch name."
            )
        sync_argv.extend(["--branch", branch_name])
    sync_argv.extend(["--", normalized_uri, str(target_dir)])
    return "clone", sync_argv, ["git", "-C", str(target_dir), "rev-parse", "HEAD"]


def _parse_head_sha(stdout: str, *, normalized_uri: str) -> str:
    first_line = (stdout or "").strip().splitlines()[0].strip() if (stdout or "").strip() else ""
    if _VALID_HEX_SHA_RE.fullmatch(first_line) is None:
        raise GitTransportError(
            "Git rev-parse returned an invalid commit SHA.",
            status_code="UNREACHABLE",
            remediation="Verify the target branch or tag exists on the remote repository.",
            normalized_uri=normalized_uri,
        )
    return first_line.lower()


async def sync_git_repository_shallow(
    remote_uri: str,
    target_dir: Path,
    *,
    pat_token: str | None = None,
    ssh_private_key_pem: str | None = None,
    target_ref: str | None = None,
    timeout_seconds: float = 60.0,
    instance: str | None = None,
    runner: GitCommandRunner | None = None,
) -> GitShallowSyncResult:
    """Execute shallow `--depth=1` clone or fetch and return the verified `HEAD` commit SHA."""
    parsed = normalize_and_validate_git_uri(remote_uri, instance=instance)
    clean_ref = _validate_target_ref(target_ref, instance=instance)
    exec_runner = runner or _default_git_runner

    secrets: list[str] = []
    env = _build_git_env(scheme=parsed.scheme, pat_token=pat_token, secrets=secrets)
    operation, sync_argv, rev_parse_argv = _build_sync_argv(
        normalized_uri=parsed.normalized_uri,
        target_dir=target_dir,
        clean_ref=clean_ref,
    )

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

        rc, _stdout, stderr = await exec_runner(sync_argv, env, timeout_seconds)
        if rc != 0:
            scrubbed_err = _scrub_secrets(stderr, secrets)
            status_code, remediation = _classify_git_failure(scrubbed_err)
            if status_code == "AUTH_FAILED":
                raise GitTransportAuthError(
                    remediation,
                    remediation=remediation,
                    normalized_uri=parsed.normalized_uri,
                )
            raise GitTransportError(
                remediation,
                status_code=status_code,
                remediation=remediation,
                normalized_uri=parsed.normalized_uri,
            )

        if operation == "fetch":
            rst_rc, _rst_out, rst_err = await exec_runner(
                ["git", "-C", str(target_dir), "reset", "--hard", "FETCH_HEAD"],
                env,
                timeout_seconds,
            )
            if rst_rc != 0:
                status_code, remediation = _classify_git_failure(_scrub_secrets(rst_err, secrets))
                raise GitTransportError(
                    remediation,
                    status_code=status_code,
                    remediation=remediation,
                    normalized_uri=parsed.normalized_uri,
                )

        rev_rc, rev_stdout, rev_stderr = await exec_runner(rev_parse_argv, env, timeout_seconds)
        if rev_rc != 0:
            scrubbed_rev_err = _scrub_secrets(rev_stderr, secrets)
            status_code, remediation = _classify_git_failure(scrubbed_rev_err)
            raise GitTransportError(
                remediation,
                status_code=status_code,
                remediation=remediation,
                normalized_uri=parsed.normalized_uri,
            )

        head_sha = _parse_head_sha(rev_stdout, normalized_uri=parsed.normalized_uri)
        elapsed_ms = max(0, int((time.monotonic() - started) * 1000))
        return GitShallowSyncResult(
            head_sha=head_sha,
            operation=operation,
            normalized_uri=parsed.normalized_uri,
            target_dir=target_dir,
            latency_ms=elapsed_ms,
        )
    except TimeoutError as exc:
        raise GitTransportError(
            "Git transport timed out.",
            status_code="TIMEOUT",
            remediation="Git clone/fetch timed out. Verify connectivity and repository size.",
            normalized_uri=parsed.normalized_uri,
        ) from exc
    except OSError as exc:
        scrubbed_exc = _scrub_secrets(str(exc), secrets)
        raise GitTransportError(
            f"Git transport execution failed: {scrubbed_exc}",
            status_code="UNREACHABLE",
            remediation=f"Git transport execution failed: {scrubbed_exc}",
            normalized_uri=parsed.normalized_uri,
        ) from None
    finally:
        if key_path is not None:
            with contextlib.suppress(OSError):
                os.unlink(key_path)
