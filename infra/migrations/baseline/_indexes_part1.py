"""Baseline PostgreSQL indexes (B-tree, partial, unique, GIN, and HNSW) (part 1/3)."""

from __future__ import annotations

HOT_FK_INDEX_NAMES: tuple[str, ...] = (
    "idx_assistant_threads_workspace_created_at",
    "idx_domain_events_outbox_run_created_at",
    "idx_kb_chunks_workspace_document",
    "idx_kb_chunks_parent_chunk_id",
    "idx_workflow_runs_parent_run_id",
    "idx_workflow_runs_workflow_def_id",
    "idx_task_notifications_run_id",
    "idx_blackboard_snapshots_step_execution_id",
    "idx_rag_reindex_pending_ingestions_job_id",
)

INDEX_STATEMENTS: tuple[str, ...] = (
    """
    CREATE INDEX idx_assistant_folder_shares_workspace_grantee ON
        public.assistant_folder_shares USING btree (workspace_id, grantee_user_id);
    """,
    """
    CREATE INDEX idx_assistant_folders_workspace_id ON public.assistant_folders USING btree
        (workspace_id, updated_at DESC);
    """,
    """
    CREATE INDEX idx_assistant_thread_messages_thread_created ON
        public.assistant_thread_messages USING btree (thread_id, created_at);
    """,
    """
    CREATE INDEX idx_assistant_threads_folder_id ON public.assistant_threads USING btree
        (folder_id, updated_at DESC);
    """,
    """
    CREATE INDEX idx_assistant_threads_workspace_created_at ON public.assistant_threads
        USING btree (workspace_id, created_at);
    """,
    """
    CREATE INDEX idx_assistant_turn_feedback_turn_id ON public.assistant_turn_feedback USING
        btree (turn_id);
    """,
    """
    CREATE INDEX idx_assistant_turn_feedback_workspace_turn ON
        public.assistant_turn_feedback USING btree (workspace_id, turn_id);
    """,
    """
    CREATE INDEX idx_audit_ledger_actor ON public.audit_ledger USING btree (actor_type,
        actor_id);
    """,
    """
    CREATE INDEX idx_audit_ledger_created_at ON public.audit_ledger USING btree (created_at
        DESC);
    """,
    """
    CREATE INDEX idx_audit_ledger_event_type ON public.audit_ledger USING btree
        (event_type);
    """,
    """
    CREATE INDEX idx_audit_ledger_root_run_id ON public.audit_ledger USING btree
        (root_run_id) WHERE (root_run_id IS NOT NULL);
    """,
    """
    CREATE INDEX idx_audit_ledger_run_id ON public.audit_ledger USING btree (run_id) WHERE
        (run_id IS NOT NULL);
    """,
    """
    CREATE INDEX idx_audit_ledger_scope_path ON public.audit_ledger USING btree
        (scope_path);
    """,
    """
    CREATE INDEX idx_audit_ledger_trace_id ON public.audit_ledger USING btree (trace_id);
    """,
    """
    CREATE INDEX idx_audit_ledger_workspace_id ON public.audit_ledger USING btree
        (workspace_id) WHERE (workspace_id IS NOT NULL);
    """,
    """
    CREATE INDEX idx_auth_login_challenges_expires ON public.auth_login_challenges USING
        btree (expires_at);
    """,
    """
    CREATE INDEX idx_auth_login_challenges_user_expires ON public.auth_login_challenges
        USING btree (user_id, expires_at DESC);
    """,
    """
    CREATE INDEX idx_autonomy_contracts_sp ON public.autonomy_contracts USING btree
        (service_principal_id);
    """,
    """
    CREATE INDEX idx_blackboard_snapshots_run_branch ON public.blackboard_snapshots USING
        btree (run_id, branch_status, step_key);
    """,
    """
    CREATE INDEX idx_blackboard_snapshots_step_execution_id ON public.blackboard_snapshots
        USING btree (step_execution_id);
    """,
    """
    CREATE INDEX idx_catalog_acl_entries_resource_uri ON public.catalog_acl_entries USING
        btree (resource_uri);
    """,
    """
    CREATE INDEX idx_catalog_help_routes ON public.catalog_items USING gin (((metadata_jsonb
        -> 'bound_routes'::text))) WHERE ((item_type)::text = 'HELP_ARTICLE'::text);
    """,
    """
    CREATE INDEX idx_catalog_items_owner_org_unit_id ON public.catalog_items USING btree
        (owner_org_unit_id);
    """,
    "CREATE INDEX idx_catalog_items_sha256 ON public.catalog_items USING btree (sha256);",
    "CREATE INDEX idx_catalog_items_uri ON public.catalog_items USING btree (uri);",
    """
    CREATE INDEX idx_code_graph_edges_workspace_symbol ON public.code_graph_edges USING
        btree (workspace_id, source_symbol);
    """,
    """
    CREATE INDEX idx_declarative_pack_bundles_pack_id ON public.declarative_pack_bundles
        USING btree (pack_id);
    """,
    """
    CREATE INDEX idx_domain_events_outbox_pending ON public.domain_events_outbox USING btree
        (created_at, event_id) WHERE (status IN ('PENDING', 'FAILED', 'PROCESSING'));
    """,
    """
    CREATE INDEX idx_domain_events_outbox_run_created_at ON public.domain_events_outbox
        USING btree (run_id, created_at);
    """,
    """
    CREATE INDEX idx_enterprise_connectors_kind_enabled ON public.enterprise_connectors
        USING btree (connector_kind, enabled);
    """,
    """
    CREATE INDEX idx_finops_budget_overrides_run_created ON public.finops_budget_overrides
        USING btree (run_id, created_at DESC);
    """,
    """
    CREATE INDEX idx_finops_connector_quotas_circuit ON public.finops_connector_quotas USING
        btree (circuit_state);
    """,
    """
    CREATE INDEX idx_finops_connector_quotas_scope ON public.finops_connector_quotas USING
        btree (scope_type, scope_id);
    """,
    """
    CREATE INDEX idx_human_anchor_signatures_run_step ON public.human_anchor_signatures
        USING btree (run_id, step_key);
    """,
    """
    CREATE INDEX idx_human_anchor_signatures_step_section ON public.human_anchor_signatures
        USING btree (step_execution_id, section_key);
    """,
    """
    CREATE INDEX idx_human_arbitration_requests_run_status ON
        public.human_arbitration_requests USING btree (run_id, status, step_key);
    """,
    """
    CREATE INDEX idx_iam_accounts_kind_status ON public.iam_accounts USING btree
        (account_kind, status);
    """,
    """
    CREATE INDEX idx_inference_attempts_run_step ON public.inference_attempts USING btree
        (run_id, step_execution_id, attempt_index);
    """,
    """
    CREATE INDEX idx_kb_chunks_embedding_hnsw ON public.kb_chunks USING hnsw (embedding
        public.halfvec_cosine_ops);
    """,
    """
    CREATE INDEX idx_kb_chunks_embedding_model_id ON public.kb_chunks USING btree
        (embedding_model_id);
    """,
    """
    CREATE INDEX idx_kb_chunks_parent_chunk_id ON public.kb_chunks USING btree
        (parent_chunk_id);
    """,
    """
    CREATE INDEX idx_kb_chunks_search_tsv_gin ON public.kb_chunks USING gin (search_tsv);
    """,
    """
    CREATE INDEX idx_kb_chunks_workspace_document ON public.kb_chunks USING btree
        (workspace_id, document_id);
    """,
    """
    CREATE INDEX idx_kb_documents_workspace_datasource ON public.kb_documents USING btree
        (workspace_id, datasource_id);
    """,
    """
    CREATE INDEX idx_kb_stale_alerts_workspace_resolved ON public.kb_stale_alerts USING
        btree (workspace_id, resolved);
    """,
    """
    CREATE INDEX idx_llm_model_endpoints_family ON public.llm_model_endpoints USING btree
        (model_family);
    """,
    """
    CREATE INDEX idx_llm_tier_mappings_active_chat_lookup ON
        public.workspace_llm_tier_mappings USING btree (scope_level, scope_id,
        inference_tier, fallback_order, created_at) WHERE (((usage)::text = 'chat'::text)
        AND (is_active = true) AND (draining = false));
    """,
    """
    CREATE INDEX idx_llm_tier_mappings_scope_tier_active ON
        public.workspace_llm_tier_mappings USING btree (scope_level, inference_tier,
        is_active);
    """,
    """
    CREATE UNIQUE INDEX idx_llm_tier_mappings_single_active_global_embedding ON
        public.workspace_llm_tier_mappings USING btree (scope_level, usage) WHERE
        (((usage)::text = 'embedding'::text) AND (is_active = true) AND ((scope_level)::text
        = 'GLOBAL'::text));
    """,
    """
    CREATE INDEX idx_ontology_axioms_concept_level ON public.ontology_axioms USING btree
        (concept_id, level, scope_id);
    """,
    """
    CREATE INDEX idx_ontology_concepts_level_scope_term ON public.ontology_concepts USING
        btree (level, scope_id, canonical_term);
    """,
    """
    CREATE INDEX idx_ontology_promotion_proposals_status ON
        public.ontology_promotion_proposals USING btree (status, target_level);
    """,
    """
    CREATE INDEX idx_ontology_relations_source_target ON public.ontology_relations USING
        btree (source_concept_id, target_concept_id);
    """,
    "CREATE INDEX idx_org_units_parent_id ON public.org_units USING btree (parent_id);",
    """
    CREATE INDEX idx_permission_broker_policies_scheme ON public.permission_broker_policies
        USING btree (connector_scheme);
    """,
    """
    CREATE INDEX idx_permission_broker_tickets_status ON public.permission_broker_tickets
        USING btree (status);
    """,
    """
    CREATE INDEX idx_permission_broker_tickets_workspace_id ON
        public.permission_broker_tickets USING btree (workspace_id);
    """,
    """
    CREATE INDEX idx_post_hoc_audits_ws_status ON public.autonomous_post_hoc_audits USING
        btree (workspace_id, review_status);
    """,
    """
    CREATE INDEX idx_rag_reindex_pending_ingestions_job_id ON
        public.rag_reindexing_pending_ingestions USING btree (job_id);
    """,
    """
    CREATE INDEX idx_rag_reindex_pending_ingestions_status ON
        public.rag_reindexing_pending_ingestions USING btree (status, created_at);
    """,
    """
    CREATE UNIQUE INDEX idx_rag_reindex_single_active ON public.rag_reindexing_jobs USING
        btree ((true)) WHERE (status IN ('PENDING', 'IN_PROGRESS'));
    """,
    """
    CREATE INDEX idx_rag_reindexing_jobs_created_at ON public.rag_reindexing_jobs USING
        btree (created_at DESC);
    """,
    """
    CREATE INDEX idx_resource_leases_holder_run ON public.resource_leases USING btree
        (holder_run_id, holder_root_run_id);
    """,
    """
    CREATE INDEX idx_role_permission_grants_lookup ON public.role_permission_grants USING
        btree (subject_type, subject_id, scope_path, verb);
    """,
    """
    CREATE INDEX idx_run_lock_manifests_sha256 ON public.run_lock_manifests USING btree
        (manifest_sha256);
    """,
    """
    CREATE INDEX idx_step_executions_run_step ON public.step_executions USING btree (run_id,
        step_index, status);
    """,
    """
    CREATE INDEX idx_system_bootstrap_runs_workflow_uri ON public.system_bootstrap_runs
        USING btree (workflow_uri);
    """,
    """
    CREATE INDEX idx_task_notifications_run_id ON public.task_notifications USING btree
        (run_id);
    """,
    """
    CREATE INDEX idx_task_notifications_step_exec ON public.task_notifications USING btree
        (step_execution_id);
    """,
    """
    CREATE INDEX idx_task_notifications_ws_status ON public.task_notifications USING btree
        (workspace_id, status, scope_kind, created_at DESC);
    """,
    """
    CREATE INDEX idx_trigger_webhook_deliveries_trigger ON public.trigger_webhook_deliveries
        USING btree (trigger_id, received_at DESC);
    """,
    """
    CREATE INDEX idx_tripartite_trace_edges_workspace_jira ON public.tripartite_trace_edges
        USING btree (workspace_id, jira_issue_key);
    """,
    """
    CREATE INDEX idx_upstream_challenges_run_target ON public.upstream_challenges USING
        btree (run_id, target_upstream_step_key, status);
    """,
    """
    CREATE INDEX idx_user_connector_passthrough_user ON
        public.user_connector_passthrough_tokens USING btree (user_id, status);
    """,
    """
    CREATE INDEX idx_user_onboarding_states_org_unit ON public.user_onboarding_states USING
        btree (org_unit_id);
    """,
    """
    CREATE INDEX idx_users_primary_org_unit_id ON public.users USING btree
        (primary_org_unit_id);
    """,
)
