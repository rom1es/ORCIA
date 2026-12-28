"""PostgreSQL extensions and trigger functions for the initial schema baseline."""

from __future__ import annotations

EXTENSIONS_AND_FUNCTIONS: tuple[str, ...] = (
    "CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public;",
    """
    COMMENT ON EXTENSION vector IS 'vector data type and ivfflat and hnsw access methods';
    """,
    """
CREATE FUNCTION public.fn_enforce_workspace_pack_activation_scope() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    DECLARE v_scope_type TEXT; v_scope_id TEXT;
    BEGIN
        SELECT scope_type, scope_id INTO v_scope_type, v_scope_id
          FROM declarative_pack_bundles WHERE id = NEW.pack_bundle_id;
        IF v_scope_type = 'WORKSPACE' AND v_scope_id <> NEW.workspace_id::text THEN
            RAISE EXCEPTION 'Cross-workspace pack activation forbidden (% <> %)',
                v_scope_id, NEW.workspace_id;
        END IF;
        RETURN NEW;
    END;
    $$;
""",
    """
CREATE FUNCTION public.orcia_prevent_append_only_mutation() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    RAISE EXCEPTION
        'ERR_APPEND_ONLY_VIOLATION: table % is strictly append-only (operation % forbidden)',
        TG_TABLE_NAME, TG_OP
        USING ERRCODE = 'integrity_constraint_violation';
END;
$$;
""",
    """
CREATE FUNCTION public.prevent_audit_ledger_mutation() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
            BEGIN
                RAISE EXCEPTION 'ERR_AUDIT_LEDGER_IMMUTABLE: audit_ledger is strictly append-only';
            END;
            $$;
""",
    """
CREATE FUNCTION public.prevent_blackboard_snapshot_mutation() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
            BEGIN
                RAISE EXCEPTION
                    'ERR_BLACKBOARD_APPEND_ONLY_VIOLATION: '
                    'blackboard_snapshots is strictly append-only (% forbidden on snapshot id=%)',
                    TG_OP, OLD.id;
            END;
            $$;
""",
)
