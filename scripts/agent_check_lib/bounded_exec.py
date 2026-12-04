"""Bounded-output subprocess execution, noise filtering, and raw log offloading."""

from __future__ import annotations

import contextlib
import os
import re
import signal
import subprocess
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

MAX_STDOUT_LINES = 80
MAX_STDOUT_COLS = 200
DEFAULT_KILL_GRACE_S = 10

_NOISE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"Warning:\s+An update to .* inside a test was not wrapped in act\("),
    re.compile(r"The current testing environment is not configured to support act\("),
    re.compile(r"When testing, code that causes React state updates should be wrapped into act\("),
    re.compile(
        r"This ensures that you're testing the behavior the user would see in the browser\."
    ),
    re.compile(r"Learn more at https://react\.dev/link/wrap-tests-with-act"),
    re.compile(r"Warning:\s*`--localstorage-file` was provided without a valid path"),
    re.compile(r"localStorage.*(?:not available|SecurityError|opaque origin)", re.IGNORECASE),
    re.compile(r"^=+\s*(?:test session starts|warnings summary)\s*=+$"),
    re.compile(r"^platform\s+\S+\s+--\s+Python\s+"),
    re.compile(r"^(?:rootdir|configfile|plugins|cachedir):\s+"),
    re.compile(r"^collecting\s+\.\.\.\s*$"),
    re.compile(r"^\s*RUN\s+v\d+\.\d+\.\d+"),
    re.compile(r"^\s*Scope:\s+all\s+\d+\s+workspace\s+projects\s*$"),
)


@dataclass(frozen=True, slots=True)
class BoundedExecResult:
    """Result from executing a subprocess with bounded output and full raw log offloading."""

    returncode: int
    stdout: str
    stderr: str
    excerpt: str
    log_path: Path
    timed_out: bool = False
    omitted_lines: int = 0


def _sanitize_label(label: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", label.strip()).strip("_")
    return cleaned[:64] or "cmd"


def _truncate_line(line: str, max_cols: int = MAX_STDOUT_COLS) -> str:
    if max_cols <= 0:
        return ""
    if len(line) <= max_cols:
        return line
    if max_cols <= 3:
        return line[:max_cols]
    return f"{line[: max_cols - 3]}..."


def filter_noise_lines(lines: Sequence[str] | str) -> list[str]:
    """Drop repetitive React `act(...)`, `localStorage`, and verbose runner banner lines."""
    raw_lines = lines.splitlines() if isinstance(lines, str) else list(lines)
    kept: list[str] = []
    for raw in raw_lines:
        stripped = raw.rstrip("\r\n")
        if any(pattern.search(stripped) for pattern in _NOISE_PATTERNS):
            continue
        kept.append(stripped)
    return kept


def bound_lines(
    lines: Sequence[str] | str,
    *,
    max_lines: int = MAX_STDOUT_LINES,
    max_cols: int = MAX_STDOUT_COLS,
    footer_lines: Sequence[str] = (),
) -> list[str]:
    """Bound lines to `<= max_lines` x `<= max_cols`, preserving head, tail/footer, and omission."""
    raw_lines = lines.splitlines() if isinstance(lines, str) else list(lines)
    capped_content = [_truncate_line(ln, max_cols) for ln in raw_lines]
    capped_footer = [_truncate_line(ln, max_cols) for ln in footer_lines]

    if max_lines <= 0:
        return []
    if len(capped_footer) >= max_lines:
        return capped_footer[-max_lines:]
    if len(capped_content) + len(capped_footer) <= max_lines:
        return [*capped_content, *capped_footer]

    budget = max_lines - len(capped_footer)
    if budget == 1:
        omitted = len(capped_content)
        marker = _truncate_line(f"... ({omitted} lines omitted)", max_cols)
        return [marker, *capped_footer]

    content_budget = budget - 1
    tail_count = min(10, content_budget // 4) if not capped_footer and content_budget >= 6 else 0
    head_count = content_budget - tail_count
    head = capped_content[:head_count]
    tail = capped_content[-tail_count:] if tail_count > 0 else []
    omitted = len(capped_content) - len(head) - len(tail)
    marker = _truncate_line(f"... ({omitted} lines omitted)", max_cols)
    return [*head, marker, *tail, *capped_footer]


def _write_raw_log(
    *,
    repo_root: Path,
    log_dir: Path | None,
    label: str,
    stdout: str,
    stderr: str,
) -> Path:
    target_dir = log_dir if log_dir is not None else (repo_root / ".agent_check" / "logs")
    target_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{ts}-{os.getpid()}-{uuid.uuid4().hex[:6]}"
    log_file = target_dir / f"{_sanitize_label(label)}-{run_id}.log"
    chunks = [part for part in (stdout.rstrip("\n"), stderr.rstrip("\n")) if part]
    payload = "\n--- STDERR ---\n".join(chunks) + ("\n" if chunks else "")
    log_file.write_text(payload, encoding="utf-8")
    try:
        return log_file.relative_to(repo_root)
    except ValueError:
        return log_file


def _terminate_process_group(
    proc: subprocess.Popen[str],
    *,
    kill_grace_s: float,
) -> tuple[str, str]:
    with contextlib.suppress(ProcessLookupError):
        os.killpg(proc.pid, signal.SIGTERM)
    try:
        return proc.communicate(timeout=kill_grace_s)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)
        return proc.communicate()


def run_bounded_command(
    cmd: Sequence[str],
    cwd: Path,
    env: Mapping[str, str] | None = None,
    *,
    label: str = "cmd",
    timeout_s: float = 300.0,
    kill_grace_s: float = DEFAULT_KILL_GRACE_S,
    log_dir: Path | None = None,
    repo_root: Path | None = None,
    max_lines: int = MAX_STDOUT_LINES,
    max_cols: int = MAX_STDOUT_COLS,
) -> BoundedExecResult:
    """Run subprocess in a new session with SIGTERM->SIGKILL grace, log offload & bounded stdout."""
    resolved_root = (repo_root or cwd).resolve()
    proc = subprocess.Popen(
        list(cmd),
        cwd=cwd,
        env=dict(env) if env is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace",
        start_new_session=True,
    )

    timed_out = False
    try:
        stdout, stderr = proc.communicate(timeout=timeout_s)
        returncode = proc.returncode if proc.returncode is not None else 0
    except subprocess.TimeoutExpired:
        timed_out = True
        stdout, stderr = _terminate_process_group(proc, kill_grace_s=kill_grace_s)
        returncode = 124

    log_path = _write_raw_log(
        repo_root=resolved_root, log_dir=log_dir, label=label, stdout=stdout, stderr=stderr
    )
    combined_lines = filter_noise_lines(
        [*(stdout.splitlines() if stdout else []), *(stderr.splitlines() if stderr else [])]
    )
    if timed_out:
        combined_lines.append(
            f"TIMEOUT: command exceeded {timeout_s:g}s "
            f"(SIGTERM + {kill_grace_s:g}s grace before SIGKILL)"
        )
    status = f"STATUS: exit={returncode} (timed_out)" if timed_out else f"STATUS: exit={returncode}"
    footer = [status, f"LOG: {log_path.as_posix()}"]
    bounded = bound_lines(
        combined_lines, max_lines=max_lines, max_cols=max_cols, footer_lines=footer
    )
    omitted_lines = max(0, len(combined_lines) + len(footer) - len(bounded))
    return BoundedExecResult(
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
        excerpt="\n".join(bounded),
        log_path=log_path,
        timed_out=timed_out,
        omitted_lines=omitted_lines,
    )
