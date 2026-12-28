"""Baseline PostgreSQL schema definitions and teardown helpers."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from ._constraints_part1 import CONSTRAINT_STATEMENTS as _CONSTRAINTS_1
from ._constraints_part2 import CONSTRAINT_STATEMENTS as _CONSTRAINTS_2
from ._extensions_and_functions import EXTENSIONS_AND_FUNCTIONS
from ._foreign_keys_part1 import FK_AND_TRIGGER_STATEMENTS as _FKS_TRGS_1
from ._foreign_keys_part2 import FK_AND_TRIGGER_STATEMENTS as _FKS_TRGS_2
from ._foreign_keys_part3 import FK_AND_TRIGGER_STATEMENTS as _FKS_TRGS_3
from ._indexes_part1 import HOT_FK_INDEX_NAMES
from ._indexes_part1 import INDEX_STATEMENTS as _INDEXES_1
from ._indexes_part2 import INDEX_STATEMENTS as _INDEXES_2
from ._indexes_part3 import INDEX_STATEMENTS as _INDEXES_3
from ._seeds import SEED_STATEMENTS
from ._tables_part1 import TABLE_STATEMENTS as _TABLES_1
from ._tables_part2 import TABLE_STATEMENTS as _TABLES_2
from ._tables_part3 import TABLE_STATEMENTS as _TABLES_3
from ._tables_part4 import TABLE_STATEMENTS as _TABLES_4
from ._tables_part5 import TABLE_STATEMENTS as _TABLES_5
from ._tables_part6 import TABLE_STATEMENTS as _TABLES_6
from ._tables_part7 import TABLE_STATEMENTS as _TABLES_7
from ._teardown import TEARDOWN_STATEMENTS

UPGRADE_STATEMENTS: tuple[str, ...] = (
    *EXTENSIONS_AND_FUNCTIONS,
    *_TABLES_1,
    *_TABLES_2,
    *_TABLES_3,
    *_TABLES_4,
    *_TABLES_5,
    *_TABLES_6,
    *_TABLES_7,
    *_CONSTRAINTS_1,
    *_CONSTRAINTS_2,
    *_INDEXES_1,
    *_INDEXES_2,
    *_INDEXES_3,
    *_FKS_TRGS_1,
    *_FKS_TRGS_2,
    *_FKS_TRGS_3,
    *SEED_STATEMENTS,
)


def apply_baseline_schema() -> None:
    """Create extensions, functions, tables, constraints, indexes, triggers, and seeds."""
    for statement in UPGRADE_STATEMENTS:
        op.execute(sa.text(statement))


def drop_baseline_schema() -> None:
    """Drop all baseline triggers, tables, functions, and extensions."""
    for statement in TEARDOWN_STATEMENTS:
        op.execute(sa.text(statement))


__all__ = [
    "HOT_FK_INDEX_NAMES",
    "SEED_STATEMENTS",
    "TEARDOWN_STATEMENTS",
    "UPGRADE_STATEMENTS",
    "apply_baseline_schema",
    "drop_baseline_schema",
]
