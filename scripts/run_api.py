#!/usr/bin/env python3
"""Start the ORCIA FastAPI development server using host/port settings from root `.env`."""

from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__" and os.environ.get("ORCIA_SKIP_VENV_REEXEC") != "1":
    _venv_dir = (REPO_ROOT / ".venv").resolve()
    _pyvenv_cfg = _venv_dir / "pyvenv.cfg"
    _effective_venv = _pyvenv_cfg.resolve().parent if _pyvenv_cfg.is_symlink() else _venv_dir
    _venv_python = _venv_dir / "bin" / "python"
    if _venv_python.is_file() and Path(sys.prefix).resolve() not in {_venv_dir, _effective_venv}:
        os.execv(
            str(_venv_python),
            [str(_venv_python), str(Path(__file__).resolve()), *sys.argv[1:]],
        )

for rel_src in ("packages/orcia-core/src", "apps/api/src", "apps/worker/src"):
    candidate = str(REPO_ROOT / rel_src)
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

import uvicorn  # noqa: E402

from orcia_core.config import load_orcia_env, resolve_api_host_and_port  # noqa: E402
from orcia_core.observability.logging import configure_logging  # noqa: E402


def main() -> None:
    """Launch uvicorn with `ORCIA_API_HOST` and `ORCIA_API_PORT` from `.env`."""
    load_orcia_env()
    configure_logging(service="api")
    host, port = resolve_api_host_and_port()
    uvicorn.run("orcia_api.main:app", host=host, port=port, reload=True, log_config=None)


if __name__ == "__main__":  # pragma: no cover
    main()
