"""Deterministic zero-token GitNexus CodeGraph client with AST fallback and dirty overlay."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import time
import urllib.parse
from collections.abc import Iterable
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

from scripts.agent_check_lib.gitnexus_ast import (
    compute_ast_edges,
    is_source_code_file,
    sanitize_repo_rel_path,
)
from scripts.agent_check_lib.guardrails_config import is_diff_excluded
from scripts.agent_check_lib.tier1_risk import match_tier1_domain

GITNEXUS_API_URL_ENV = "GITNEXUS_API_URL"
DEFAULT_TIMEOUT_MS = 500
MAX_TIMEOUT_MS = 500


@dataclass(frozen=True, slots=True)
class BlastRadiusResult:
    """1-hop source caller/callee blast radius from GitNexus or local AST fallback."""

    seed_files: tuple[str, ...]
    callers: tuple[str, ...]
    callees: tuple[str, ...]
    dirty_files: tuple[str, ...]
    source: str
    elapsed_ms: float
    fallback_reason: str | None = None


def _extract_edge_paths(raw: object) -> set[str]:
    if not isinstance(raw, list):
        return set()
    out: set[str] = set()
    for item in raw:
        val = (
            item
            if isinstance(item, str)
            else (item.get("file") or item.get("path") if isinstance(item, dict) else None)
        )
        if isinstance(val, str) and (norm := sanitize_repo_rel_path(val)):
            out.add(norm)
    return out


def _rem(deadline: float) -> float:
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError("gitnexus deadline exceeded")
    return left


def _query_endpoint(
    endpoint: str,
    *,
    repo_root: Path,
    seed_files: tuple[str, ...],
    timeout_ms: int,
    deadline: float | None = None,
) -> tuple[set[str], set[str]]:
    eff_deadline = deadline or (time.monotonic() + min(max(timeout_ms, 1), MAX_TIMEOUT_MS) / 1000.0)
    rpc = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "impact",
            "params": {"repo_root": str(repo_root), "files": list(seed_files), "depth": 1},
        }
    ).encode("utf-8")

    is_http = False
    if endpoint.startswith("unix:"):
        target: object = endpoint[7:] if endpoint.startswith("unix://") else endpoint[5:]
        if not target:
            raise ValueError("empty unix socket path")
        family = socket.AF_UNIX
        payload = rpc + b"\n"
    else:
        u = urllib.parse.urlparse(endpoint)
        scheme, host, port = u.scheme.lower(), u.hostname or "", u.port
        if scheme not in {"tcp", "http"} or not host or (port is None and scheme == "tcp"):
            raise ValueError(f"unsupported GitNexus endpoint: {endpoint}")
        eff_port = port or 80
        family = socket.AF_INET
        target = (host, eff_port)
        if scheme == "http":
            is_http = True
            q = f"?{u.query}" if u.query else ""
            hdr = (
                f"POST {u.path or '/'}{q} HTTP/1.1\r\nHost: {host}:{eff_port}\r\n"
                f"Content-Type: application/json\r\nContent-Length: {len(rpc)}\r\n"
                "Connection: close\r\n\r\n"
            ).encode("ascii")
            payload = hdr + rpc
        else:
            payload = rpc + b"\n"

    chunks: list[bytes] = []
    sock = socket.socket(family, socket.SOCK_STREAM)
    try:
        sock.settimeout(_rem(eff_deadline))
        sock.connect(target)  # type: ignore[arg-type]
        sock.settimeout(_rem(eff_deadline))
        sock.sendall(payload)
        if not is_http:
            with suppress(OSError):
                sock.shutdown(socket.SHUT_WR)
        while True:
            sock.settimeout(_rem(eff_deadline))
            chunk = sock.recv(65536)
            if not chunk:
                break
            chunks.append(chunk)
            if not is_http and b"\n" in chunk:
                break
    finally:
        sock.close()

    raw = b"".join(chunks)
    if is_http:
        sep = raw.find(b"\r\n\r\n")
        if sep < 0:
            raise ValueError("malformed HTTP response from GitNexus")
        hdr_lines = raw[:sep].decode("latin-1").splitlines()
        status = hdr_lines[0].split() if hdr_lines else []
        if len(status) < 2 or not status[1].isdigit() or int(status[1]) >= 400:
            raise ValueError(f"GitNexus HTTP error: {' '.join(status)}")
        body = raw[sep + 4 :]
    else:
        body = raw.split(b"\n", 1)[0]
    parsed = json.loads(body.decode("utf-8"))
    if not isinstance(parsed, dict) or parsed.get("error") is not None:
        raise ValueError(f"GitNexus RPC error: {parsed}")
    res = parsed.get("result", parsed)
    if not isinstance(res, dict):
        return set(), set()
    return _extract_edge_paths(res.get("callers")), _extract_edge_paths(res.get("callees"))


def _list_dirty_source_files(
    repo_root: Path, *, diff_excludes: tuple[str, ...], timeout_s: float = 0.25
) -> tuple[str, ...]:
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain", "-uall"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=max(0.05, min(timeout_s, 1.0)),
        )
    except (OSError, subprocess.SubprocessError):
        return ()
    if proc.returncode != 0:
        return ()
    dirty: set[str] = set()
    for line in proc.stdout.splitlines():
        if len(line) < 4:
            continue
        raw = line[3:].strip()
        tail = raw.split(" -> ", 1)[1].strip() if " -> " in raw else raw
        norm = sanitize_repo_rel_path(tail.strip('"'), repo_root=repo_root)
        if norm and is_source_code_file(norm, diff_excludes):
            with suppress(OSError):
                if (repo_root / norm).is_file():
                    dirty.add(norm)
    return tuple(sorted(dirty))


def query_blast_radius(
    repo_root: Path,
    seed_files: Iterable[str],
    *,
    endpoint: str | None = None,
    timeout_ms: int = DEFAULT_TIMEOUT_MS,
    diff_excludes: tuple[str, ...] = (),
) -> BlastRadiusResult:
    """Query GitNexus (<=500ms) with fail-open local AST fallback and dirty-file overlay."""
    t0 = time.monotonic()
    budget_s = min(max(timeout_ms, 1), MAX_TIMEOUT_MS) / 1000.0
    total_deadline = t0 + budget_s
    try:
        root = repo_root.resolve()
    except OSError:
        root = repo_root
    seeds = tuple(
        sorted(
            {
                n
                for r in seed_files
                if (n := sanitize_repo_rel_path(r, repo_root=root))
                and not is_diff_excluded(n, diff_excludes)
            }
        )
    )
    if not seeds:
        return BlastRadiusResult((), (), (), (), "ast_fallback", 0.0, "no_seeds")

    raw_ep = endpoint if endpoint is not None else os.environ.get(GITNEXUS_API_URL_ENV, "")
    active = raw_ep.strip()
    dirty = _list_dirty_source_files(
        root, diff_excludes=diff_excludes, timeout_s=min(0.25, budget_s * 0.5)
    )
    callers: set[str] = set()
    callees: set[str] = set()
    source = "ast_fallback"
    reason: str | None = None if active else "endpoint_unset"

    if active:
        try:
            rpc_deadline = max(time.monotonic() + 0.02, total_deadline - 0.06)
            callers, callees = _query_endpoint(
                active,
                repo_root=root,
                seed_files=seeds,
                timeout_ms=timeout_ms,
                deadline=rpc_deadline,
            )
            source = "gitnexus"
            if dirty:
                dc, dl = compute_ast_edges(
                    root,
                    seeds,
                    diff_excludes=diff_excludes,
                    dirty_only=dirty,
                    deadline=max(total_deadline, time.monotonic() + 0.04),
                )
                callers |= dc
                callees |= dl
                source = "gitnexus+dirty_ast"
        except (OSError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
            reason = f"{type(exc).__name__}:{exc}"[:120]

    if source == "ast_fallback":
        try:
            callers, callees = compute_ast_edges(
                root,
                seeds,
                diff_excludes=diff_excludes,
                deadline=max(total_deadline, time.monotonic() + 0.04),
            )
        except (OSError, ValueError, RuntimeError) as exc:
            reason = f"ast_error:{type(exc).__name__}"

    seed_set = set(seeds)
    clean_c = tuple(
        sorted(
            norm
            for p in callers
            if (norm := sanitize_repo_rel_path(p, repo_root=root))
            and norm not in seed_set
            and is_source_code_file(norm, diff_excludes)
        )
    )
    clean_l = tuple(
        sorted(
            norm
            for p in callees
            if (norm := sanitize_repo_rel_path(p, repo_root=root))
            and norm not in seed_set
            and is_source_code_file(norm, diff_excludes)
        )
    )
    ms = round((time.monotonic() - t0) * 1000.0, 2)
    return BlastRadiusResult(seeds, clean_c, clean_l, dirty, source, ms, reason)


def write_phase0_impact_json(repo_root: Path, *, story_id: str, blast: BlastRadiusResult) -> Path:
    """Write `.agent_check/tmp/impact-<story_id>.json` for `preflight_story_scope.py`."""
    out = repo_root.resolve() / ".agent_check" / "tmp" / f"impact-{story_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "story_id": story_id,
        "source": blast.source,
        "elapsed_ms": blast.elapsed_ms,
        "seed_files": list(blast.seed_files),
        "callers": list(blast.callers),
        "callees": list(blast.callees),
        "dirty_files": list(blast.dirty_files),
        "files": sorted(set(blast.seed_files) | set(blast.callers) | set(blast.callees)),
        "fallback_reason": blast.fallback_reason,
    }
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out


def format_blast_radius_section(
    blast: BlastRadiusResult,
    *,
    tier1_domain_specs: dict[str, tuple[str, ...]] | None = None,
    limit: int = 20,
) -> list[str]:
    """Render `## 1b. Transitive Blast Radius (1-hop)` Markdown lines with Tier-1 tags."""
    meta = [
        f"Source: `{blast.source}` (`{blast.elapsed_ms:.1f}ms`)",
        f"Callers: `{len(blast.callers)}`",
        f"Callees: `{len(blast.callees)}`",
    ]
    if blast.dirty_files:
        meta.append(f"Dirty Overlay: `{len(blast.dirty_files)}`")
    if blast.fallback_reason:
        meta.append(f"Fallback: `{blast.fallback_reason}`")
    lines = ["", "## 1b. Transitive Blast Radius (1-hop)", f"- {' | '.join(meta)}"]

    t1 = [
        f"`{p}` ({d})"
        for p in sorted(set(blast.callers) | set(blast.callees))
        if (d := match_tier1_domain(p, domain_specs=tier1_domain_specs))
    ]
    if t1:
        lines.append(f"- **Tier-1 1-Hop Neighbors**: {', '.join(t1[:limit])}")
    if not blast.callers and not blast.callees:
        return [*lines, "- *(no 1-hop source callers or callees detected)*"]

    for label, group in (("Callers", blast.callers), ("Callees", blast.callees)):
        if not group:
            continue
        lines.append(f"### {label} (`{len(group)}`)")
        for path in group[:limit]:
            d = match_tier1_domain(path, domain_specs=tier1_domain_specs)
            lines.append(f"- `{path}`{f' **[TIER-1: {d}]**' if d else ''}")
        if len(group) > limit:
            lines.append(f"- *(+{len(group) - limit} more)*")
    return lines
