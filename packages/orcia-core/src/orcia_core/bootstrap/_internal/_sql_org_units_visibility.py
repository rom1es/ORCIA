"""Shared PostgreSQL 18 workspace visibility predicate for `org_units` projections (`WIP-UX-03d`).

Enforces `AD-16` (`PRIVATE_USER` owner-only isolation, strictly decoupled from
`workspace_memberships`) and `AD-14` (`CONFIDENTIAL_RESTRICTED` explicit membership).
Internal mutations and `409 ERR_ORG_UNIT_NOT_EMPTY` delete guards omit this filter by
passing `caller_user_id=None`.
"""

from __future__ import annotations


def build_visible_workspaces_where_sql(alias: str = "w") -> str:
    """Return SQL `WHERE` clause filtering `workspaces` rows visible to `:caller_user_id`."""
    return f"""
    WHERE (
        CASE
            WHEN UPPER(COALESCE({alias}.settings_jsonb->>'ui_visibility_mode', '')) = 'PRIVATE_USER'
              OR LOWER(
                  COALESCE({alias}.settings_jsonb->>'is_personal_workspace', 'false')
              ) = 'true'
              OR NULLIF(
                  TRIM(COALESCE({alias}.settings_jsonb->>'personal_owner_user_id', '')), ''
              ) IS NOT NULL
            THEN (
                :caller_user_id <> ''
                AND LOWER(TRIM(COALESCE({alias}.settings_jsonb->>'personal_owner_user_id', '')))
                    = LOWER(:caller_user_id)
            )
            WHEN UPPER(COALESCE({alias}.visibility_mode, 'STANDARD')) = 'CONFIDENTIAL_RESTRICTED'
              OR UPPER(
                  COALESCE({alias}.settings_jsonb->>'ui_visibility_mode', '')
              ) = 'CONFIDENTIAL_RESTRICTED'
            THEN (
                :caller_user_id <> ''
                AND EXISTS (
                    SELECT 1
                    FROM workspace_memberships wm
                    WHERE wm.workspace_id = {alias}.id
                      AND (
                          LOWER(wm.user_id::text) = LOWER(:caller_user_id)
                          OR (
                              :caller_primary_org_unit_id <> ''
                              AND LOWER(wm.invited_org_unit_id::text)
                                  = LOWER(:caller_primary_org_unit_id)
                          )
                      )
                )
            )
            ELSE TRUE
        END
    )
    """


def build_caller_visibility_params(
    caller_user_id: str | None,
    caller_primary_org_unit_id: str | None,
) -> dict[str, object]:
    """Normalize optional caller IDs into SQL bind parameters without UUID casts."""
    return {
        "caller_user_id": (caller_user_id or "").strip(),
        "caller_primary_org_unit_id": (caller_primary_org_unit_id or "").strip(),
    }


__all__ = [
    "build_caller_visibility_params",
    "build_visible_workspaces_where_sql",
]
