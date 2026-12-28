"""Initial PostgreSQL 18 schema baseline.

Revision ID: 0001_initial_schema
Revises: None
Create Date: 2026-12-27

Creates the complete initial database schema, trigger functions, indexes,
and idempotent reference seed rows using modular SQL helpers under
``infra/migrations/baseline/``.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path

_MIGRATIONS_ROOT = str(Path(__file__).resolve().parents[1])
if _MIGRATIONS_ROOT not in sys.path:
    sys.path.insert(0, _MIGRATIONS_ROOT)

from baseline import apply_baseline_schema, drop_baseline_schema  # noqa: E402

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply the complete initial PostgreSQL schema and reference seeds."""
    apply_baseline_schema()


def downgrade() -> None:
    """Tear down the complete initial PostgreSQL schema in reverse order."""
    drop_baseline_schema()
