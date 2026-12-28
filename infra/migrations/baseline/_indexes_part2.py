"""Baseline PostgreSQL indexes (B-tree, partial, unique, GIN, and HNSW) (part 2/3)."""

from __future__ import annotations

INDEX_STATEMENTS: tuple[str, ...] = (
    """
    CREATE INDEX idx_webhook_deliveries_ds_received ON public.datasource_webhook_deliveries
        USING btree (datasource_id, received_at DESC);
    """,
    """
    CREATE INDEX idx_workflow_definitions_sha256 ON public.workflow_definitions USING btree
        (sha256);
    """,
    """
    CREATE INDEX idx_workflow_definitions_workspace_id ON public.workflow_definitions USING
        btree (workspace_id);
    """,
    """
    CREATE INDEX idx_workflow_runs_parent_run_id ON public.workflow_runs USING btree
        (parent_run_id);
    """,
    """
    CREATE INDEX idx_workflow_runs_root_run_id ON public.workflow_runs USING btree
        (root_run_id);
    """,
    """
    CREATE INDEX idx_workflow_runs_workflow_def_id ON public.workflow_runs USING btree
        (workflow_def_id);
    """,
    """
    CREATE INDEX idx_workflow_runs_workspace_status ON public.workflow_runs USING btree
        (workspace_id, status);
    """,
    """
    CREATE INDEX idx_workflow_triggers_workspace_status ON public.workflow_triggers USING
        btree (workspace_id, status);
    """,
    """
    CREATE INDEX idx_workflow_triggers_workspace_wf ON public.workflow_triggers USING btree
        (workspace_id, workflow_id, status);
    """,
    """
    CREATE INDEX idx_workspace_customization_overrides_target_uri ON
        public.workspace_customization_overrides USING btree (target_uri);
    """,
    """
    CREATE INDEX idx_workspace_customization_overrides_workspace_id ON
        public.workspace_customization_overrides USING btree (workspace_id);
    """,
    """
    CREATE INDEX idx_workspace_datasources_connector_id ON public.workspace_datasources
        USING btree (connector_id);
    """,
    """
    CREATE INDEX idx_workspace_datasources_freshness ON public.workspace_datasources USING
        btree (freshness_status, last_probe_at);
    """,
    """
    CREATE INDEX idx_workspace_datasources_workspace_id ON public.workspace_datasources
        USING btree (workspace_id);
    """,
    """
    CREATE INDEX idx_workspace_datasources_ws_nature ON public.workspace_datasources USING
        btree (workspace_id, source_nature);
    """,
    """
    CREATE INDEX idx_workspace_exception_waivers_lookup ON
        public.workspace_exception_waivers USING btree (workspace_id, source_uri,
        conflict_rule_id, status);
    """,
    """
    CREATE INDEX idx_workspace_memberships_invited_org_unit_id ON
        public.workspace_memberships USING btree (invited_org_unit_id);
    """,
    """
    CREATE INDEX idx_workspace_memberships_user_id ON public.workspace_memberships USING
        btree (user_id);
    """,
    """
    CREATE INDEX idx_workspace_memberships_workspace_id ON public.workspace_memberships
        USING btree (workspace_id);
    """,
    """
    CREATE INDEX idx_workspaces_owner_org_unit_id ON public.workspaces USING btree
        (owner_org_unit_id);
    """,
    """
    CREATE INDEX ix_audit_ledger_org_unit_created_at ON public.audit_ledger USING btree
        (org_unit_id, created_at DESC) WHERE (org_unit_id IS NOT NULL);
    """,
    """
    CREATE INDEX ix_catalog_items_pack_bundle_id ON public.catalog_items USING btree
        (pack_bundle_id);
    """,
    """
    CREATE INDEX ix_chunk_approvals_gate_status ON public.chunk_approvals USING btree
        (gate_evaluation_id, status);
    """,
    """
    CREATE INDEX ix_chunk_approvals_run_step ON public.chunk_approvals USING btree (run_id,
        step_execution_id);
    """,
    """
    CREATE INDEX ix_claim_check_artifacts_run_step_iter ON public.claim_check_artifacts
        USING btree (run_id, step_id, iteration_index);
    """,
    """
    CREATE INDEX ix_gate_evaluations_run_step ON public.gate_evaluations USING btree
        (run_id, step_execution_id, gate_type);
    """,
    """
    CREATE INDEX ix_gate_evaluations_workspace_type ON public.gate_evaluations USING btree
        (workspace_id, gate_type, status);
    """,
    """
    CREATE INDEX ix_jira_staged_actions_run_step ON public.jira_staged_actions USING btree
        (run_id, step_execution_id, created_at);
    """,
    """
    CREATE INDEX ix_jira_staged_actions_status ON public.jira_staged_actions USING btree
        (status);
    """,
    """
    CREATE INDEX ix_jira_staged_actions_ws_created ON public.jira_staged_actions USING btree
        (workspace_id, created_at, id);
    """,
    """
    CREATE INDEX ix_mcp_exposed_agents_ws_updated ON public.mcp_exposed_agents USING btree
        (workspace_slug, updated_at DESC, id DESC);
    """,
    """
    CREATE INDEX ix_mcp_governed_proposals_ws_run ON public.mcp_governed_proposals USING
        btree (workspace_id, run_id, created_at DESC, id DESC);
    """,
    """
    CREATE INDEX ix_ontology_axioms_pack_bundle_id ON public.ontology_axioms USING btree
        (pack_bundle_id);
    """,
    """
    CREATE INDEX ix_ontology_concepts_pack_bundle_id ON public.ontology_concepts USING btree
        (pack_bundle_id);
    """,
    """
    CREATE INDEX ix_ontology_promotions_status_target ON public.ontology_promotion_proposals
        USING btree (status, target_level, target_scope_id);
    """,
    """
    CREATE INDEX ix_ontology_relations_pack_bundle_id ON public.ontology_relations USING
        btree (pack_bundle_id);
    """,
    """
    CREATE INDEX ix_pack_dna_mechanisms_bundle ON public.pack_dna_mechanisms USING btree
        (pack_bundle_id);
    """,
    """
    CREATE INDEX ix_pack_draft_memberships_draft ON public.pack_draft_memberships USING
        btree (draft_bundle_id);
    """,
    """
    CREATE INDEX ix_permission_broker_policies_pack_bundle_id ON
        public.permission_broker_policies USING btree (pack_bundle_id);
    """,
    """
    CREATE INDEX ix_reflexive_exec_sessions_expires_at ON
        public.reflexive_execution_sessions USING btree (expires_at);
    """,
    """
    CREATE INDEX ix_reflexive_exec_sessions_profile_ws ON
        public.reflexive_execution_sessions USING btree (execution_profile, workspace_id,
        updated_at DESC);
    """,
    """
    CREATE INDEX ix_reflexive_exec_sessions_ws_status_updated ON
        public.reflexive_execution_sessions USING btree (workspace_id, status, updated_at
        DESC);
    """,
    """
    CREATE INDEX ix_user_mcp_tokens_user_id ON public.user_mcp_tokens USING btree (user_id,
        created_at DESC);
    """,
    """
    CREATE INDEX ix_vsm_definitions_v2_pack_bundle_id ON public.vsm_definitions_v2 USING
        btree (pack_bundle_id);
    """,
    """
    CREATE INDEX ix_vsm_definitions_v2_pack_id ON public.vsm_definitions_v2 USING btree
        (pack_id, updated_at);
    """,
    """
    CREATE INDEX ix_workflow_definitions_v2_pack_bundle_id ON public.workflow_definitions_v2
        USING btree (pack_bundle_id);
    """,
    """
    CREATE INDEX ix_workflow_v2_runs_ws_status_updated ON public.workflow_v2_runs USING
        btree (workspace_id, status, updated_at DESC);
    """,
    """
    CREATE INDEX ix_workspace_dna_mechanisms_ws_updated ON public.workspace_dna_mechanisms
        USING btree (workspace_id, updated_at DESC, id DESC);
    """,
    """
    CREATE INDEX ix_workspace_pack_activations_bundle ON public.workspace_pack_activations
        USING btree (pack_bundle_id);
    """,
    """
    CREATE INDEX ix_workspace_pack_activations_ws ON public.workspace_pack_activations USING
        btree (workspace_id);
    """,
    """
    CREATE INDEX ix_workspace_pack_slot_bindings_ws ON public.workspace_pack_slot_bindings
        USING btree (workspace_id);
    """,
    """
    CREATE UNIQUE INDEX uq_autonomy_contracts_active_wf ON public.autonomy_contracts USING
        btree (workspace_id, workflow_id) WHERE ((status)::text = 'ACTIVE'::text);
    """,
    """
    CREATE UNIQUE INDEX uq_catalog_items_nonpack_resource_id ON public.catalog_items USING
        btree (resource_id) WHERE (pack_bundle_id IS NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_catalog_items_pack_resource_id ON public.catalog_items USING
        btree (pack_bundle_id, resource_id) WHERE (pack_bundle_id IS NOT NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_finops_scope_budgets_null_safe ON public.finops_scope_budgets
        USING btree (scope_type, COALESCE(scope_id,
        '00000000-0000-0000-0000-000000000000'::uuid));
    """,
    """
    CREATE UNIQUE INDEX uq_finops_workflow_baselines_null_safe ON
        public.finops_workflow_baselines USING btree (workflow_definition_id,
        COALESCE(scope_id, '00000000-0000-0000-0000-000000000000'::uuid));
    """,
    """
    CREATE UNIQUE INDEX uq_ontology_axioms_nonpack_key ON public.ontology_axioms USING btree
        (axiom_key) WHERE (pack_bundle_id IS NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_ontology_axioms_pack_key ON public.ontology_axioms USING btree
        (pack_bundle_id, axiom_key) WHERE (pack_bundle_id IS NOT NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_ontology_concepts_nonpack_key ON public.ontology_concepts USING
        btree (concept_key) WHERE (pack_bundle_id IS NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_ontology_concepts_nonpack_scope_term ON public.ontology_concepts
        USING btree (level, scope_id, canonical_term) WHERE (pack_bundle_id IS NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_ontology_concepts_pack_key ON public.ontology_concepts USING
        btree (pack_bundle_id, concept_key) WHERE (pack_bundle_id IS NOT NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_ontology_concepts_pack_scope_term ON public.ontology_concepts
        USING btree (pack_bundle_id, level, scope_id, canonical_term) WHERE (pack_bundle_id
        IS NOT NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_ontology_relations_nonpack_key ON public.ontology_relations USING
        btree (relation_key) WHERE (pack_bundle_id IS NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_ontology_relations_pack_key ON public.ontology_relations USING
        btree (pack_bundle_id, relation_key) WHERE (pack_bundle_id IS NOT NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_permission_broker_policies_nonpack_key ON
        public.permission_broker_policies USING btree (policy_key) WHERE (pack_bundle_id IS
        NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_permission_broker_policies_nonpack_uri ON
        public.permission_broker_policies USING btree (uri_pattern) WHERE (pack_bundle_id IS
        NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_permission_broker_policies_pack_key ON
        public.permission_broker_policies USING btree (pack_bundle_id, policy_key) WHERE
        (pack_bundle_id IS NOT NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_permission_broker_policies_pack_uri ON
        public.permission_broker_policies USING btree (pack_bundle_id, uri_pattern) WHERE
        (pack_bundle_id IS NOT NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_role_permission_grants_resource_scope ON
        public.role_permission_grants USING btree (subject_type, subject_id, scope_path,
        resource_kind, verb, effect);
    """,
    """
    CREATE UNIQUE INDEX uq_vsm_definitions_v2_nonpack_slug ON public.vsm_definitions_v2
        USING btree (slug) WHERE (pack_bundle_id IS NULL);
    """,
    """
    CREATE UNIQUE INDEX uq_vsm_definitions_v2_nonpack_vsm_id ON public.vsm_definitions_v2
        USING btree (vsm_id) WHERE (pack_bundle_id IS NULL);
    """,
)
