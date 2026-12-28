"""Baseline PostgreSQL indexes (B-tree, partial, unique, GIN, and HNSW) (part 3/3)."""

from __future__ import annotations

INDEX_STATEMENTS: tuple[str, ...] = (
    """
    CREATE UNIQUE INDEX uq_vsm_definitions_v2_pack_slug ON public.vsm_definitions_v2 USING
        btree (pack_bundle_id, slug) WHERE (pack_bundle_id IS NOT NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_vsm_definitions_v2_pack_vsm_id ON public.vsm_definitions_v2 USING
        btree (pack_bundle_id, vsm_id) WHERE (pack_bundle_id IS NOT NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_workflow_definitions_v2_nonpack_id_ver ON
        public.workflow_definitions_v2 USING btree (workflow_id, version) WHERE
        (pack_bundle_id IS NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_workflow_definitions_v2_pack_id_ver ON
        public.workflow_definitions_v2 USING btree (pack_bundle_id, workflow_id, version)
        WHERE (pack_bundle_id IS NOT NULL);
    """,
)
