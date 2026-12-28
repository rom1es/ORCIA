"""Baseline primary key and unique constraints (part 1/2)."""

from __future__ import annotations

CONSTRAINT_STATEMENTS: tuple[str, ...] = (
    """
    ALTER TABLE ONLY public.assistant_folder_shares
        ADD CONSTRAINT assistant_folder_shares_pkey PRIMARY KEY (share_id);
    """,
    """
    ALTER TABLE ONLY public.assistant_folders
        ADD CONSTRAINT assistant_folders_pkey PRIMARY KEY (folder_id);
    """,
    """
    ALTER TABLE ONLY public.assistant_thread_messages
        ADD CONSTRAINT assistant_thread_messages_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.assistant_threads
        ADD CONSTRAINT assistant_threads_pkey PRIMARY KEY (thread_id);
    """,
    """
    ALTER TABLE ONLY public.assistant_turn_feedback
        ADD CONSTRAINT assistant_turn_feedback_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.audit_ledger
        ADD CONSTRAINT audit_ledger_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.audit_ledger
        ADD CONSTRAINT audit_ledger_source_event_id_key UNIQUE (source_event_id);
    """,
    """
    ALTER TABLE ONLY public.auth_login_challenges
        ADD CONSTRAINT auth_login_challenges_challenge_token_hash_key UNIQUE
            (challenge_token_hash);
    """,
    """
    ALTER TABLE ONLY public.auth_login_challenges
        ADD CONSTRAINT auth_login_challenges_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.autonomous_post_hoc_audits
        ADD CONSTRAINT autonomous_post_hoc_audits_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.autonomous_post_hoc_audits
        ADD CONSTRAINT autonomous_post_hoc_audits_run_id_key UNIQUE (run_id);
    """,
    """
    ALTER TABLE ONLY public.autonomy_contracts
        ADD CONSTRAINT autonomy_contracts_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.blackboard_snapshots
        ADD CONSTRAINT blackboard_snapshots_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.blackboard_snapshots
        ADD CONSTRAINT blackboard_snapshots_snapshot_key_key UNIQUE (snapshot_key);
    """,
    """
    ALTER TABLE ONLY public.catalog_acl_entries
        ADD CONSTRAINT catalog_acl_entries_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.catalog_items
        ADD CONSTRAINT catalog_items_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.chunk_approvals
        ADD CONSTRAINT chunk_approvals_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.claim_check_artifacts
        ADD CONSTRAINT claim_check_artifacts_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.claim_check_artifacts
        ADD CONSTRAINT claim_check_artifacts_s3_uri_key UNIQUE (s3_uri);
    """,
    """
    ALTER TABLE ONLY public.code_graph_edges
        ADD CONSTRAINT code_graph_edges_edge_key_key UNIQUE (edge_key);
    """,
    """
    ALTER TABLE ONLY public.code_graph_edges
        ADD CONSTRAINT code_graph_edges_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.connector_schemes
        ADD CONSTRAINT connector_schemes_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.connector_schemes
        ADD CONSTRAINT connector_schemes_scheme_key UNIQUE (scheme);
    """,
    """
    ALTER TABLE ONLY public.datasource_webhook_deliveries
        ADD CONSTRAINT datasource_webhook_deliveries_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.declarative_pack_bundles
        ADD CONSTRAINT declarative_pack_bundles_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.domain_events_outbox
        ADD CONSTRAINT domain_events_outbox_pkey PRIMARY KEY (event_id);
    """,
    """
    ALTER TABLE ONLY public.enterprise_connectors
        ADD CONSTRAINT enterprise_connectors_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.finops_budget_overrides
        ADD CONSTRAINT finops_budget_overrides_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.finops_connector_quotas
        ADD CONSTRAINT finops_connector_quotas_connector_key_key UNIQUE (connector_key);
    """,
    """
    ALTER TABLE ONLY public.finops_connector_quotas
        ADD CONSTRAINT finops_connector_quotas_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.finops_scope_budgets
        ADD CONSTRAINT finops_scope_budgets_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.finops_workflow_baselines
        ADD CONSTRAINT finops_workflow_baselines_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.gate_evaluations
        ADD CONSTRAINT gate_evaluations_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.human_anchor_signatures
        ADD CONSTRAINT human_anchor_signatures_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.human_anchor_signatures
        ADD CONSTRAINT human_anchor_signatures_signature_key_key UNIQUE (signature_key);
    """,
    """
    ALTER TABLE ONLY public.human_arbitration_requests
        ADD CONSTRAINT human_arbitration_requests_arbitration_key_key UNIQUE
            (arbitration_key);
    """,
    """
    ALTER TABLE ONLY public.human_arbitration_requests
        ADD CONSTRAINT human_arbitration_requests_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.iam_accounts
        ADD CONSTRAINT iam_accounts_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.iam_accounts
        ADD CONSTRAINT iam_accounts_principal_id_key UNIQUE (principal_id);
    """,
    """
    ALTER TABLE ONLY public.inference_attempts
        ADD CONSTRAINT inference_attempts_idempotency_key_key UNIQUE (idempotency_key);
    """,
    """
    ALTER TABLE ONLY public.inference_attempts
        ADD CONSTRAINT inference_attempts_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.jira_staged_actions
        ADD CONSTRAINT jira_staged_actions_idempotency_key_key UNIQUE (idempotency_key);
    """,
    """
    ALTER TABLE ONLY public.jira_staged_actions
        ADD CONSTRAINT jira_staged_actions_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.kb_chunks
        ADD CONSTRAINT kb_chunks_chunk_key_key UNIQUE (chunk_key);
    """,
    """
    ALTER TABLE ONLY public.kb_chunks
        ADD CONSTRAINT kb_chunks_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.kb_documents
        ADD CONSTRAINT kb_documents_doc_key_key UNIQUE (doc_key);
    """,
    """
    ALTER TABLE ONLY public.kb_documents
        ADD CONSTRAINT kb_documents_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.kb_stale_alerts
        ADD CONSTRAINT kb_stale_alerts_alert_key_key UNIQUE (alert_key);
    """,
    """
    ALTER TABLE ONLY public.kb_stale_alerts
        ADD CONSTRAINT kb_stale_alerts_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.llm_model_endpoints
        ADD CONSTRAINT llm_model_endpoints_endpoint_key_key UNIQUE (endpoint_key);
    """,
    """
    ALTER TABLE ONLY public.llm_model_endpoints
        ADD CONSTRAINT llm_model_endpoints_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.mcp_exposed_agents
        ADD CONSTRAINT mcp_exposed_agents_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.mcp_governed_pat_tokens
        ADD CONSTRAINT mcp_governed_pat_tokens_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.mcp_governed_pat_tokens
        ADD CONSTRAINT mcp_governed_pat_tokens_token_sha256_key UNIQUE (token_sha256);
    """,
    """
    ALTER TABLE ONLY public.mcp_governed_proposals
        ADD CONSTRAINT mcp_governed_proposals_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.ontology_axioms
        ADD CONSTRAINT ontology_axioms_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.ontology_concepts
        ADD CONSTRAINT ontology_concepts_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.ontology_promotion_proposals
        ADD CONSTRAINT ontology_promotion_proposals_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.ontology_promotion_proposals
        ADD CONSTRAINT ontology_promotion_proposals_proposal_key_key UNIQUE (proposal_key);
    """,
    """
    ALTER TABLE ONLY public.ontology_rejected_candidates
        ADD CONSTRAINT ontology_rejected_candidates_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.ontology_relations
        ADD CONSTRAINT ontology_relations_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.org_units
        ADD CONSTRAINT org_units_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.org_units
        ADD CONSTRAINT org_units_slug_key UNIQUE (slug);
    """,
    """
    ALTER TABLE ONLY public.pack_dna_mechanisms
        ADD CONSTRAINT pack_dna_mechanisms_pack_bundle_id_mechanism_slug_key UNIQUE
            (pack_bundle_id, mechanism_slug);
    """,
    """
    ALTER TABLE ONLY public.pack_dna_mechanisms
        ADD CONSTRAINT pack_dna_mechanisms_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.pack_draft_memberships
        ADD CONSTRAINT pack_draft_memberships_draft_bundle_id_entity_type_entity_i_key
            UNIQUE (draft_bundle_id, entity_type, entity_id);
    """,
    """
    ALTER TABLE ONLY public.pack_draft_memberships
        ADD CONSTRAINT pack_draft_memberships_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.permission_broker_policies
        ADD CONSTRAINT permission_broker_policies_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.permission_broker_tickets
        ADD CONSTRAINT permission_broker_tickets_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.permission_broker_tickets
        ADD CONSTRAINT permission_broker_tickets_ticket_key_key UNIQUE (ticket_key);
    """,
    """
    ALTER TABLE ONLY public.platform_auth_settings
        ADD CONSTRAINT platform_auth_settings_pkey PRIMARY KEY (singleton_key);
    """,
    """
    ALTER TABLE ONLY public.platform_settings
        ADD CONSTRAINT platform_settings_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.platform_settings
        ADD CONSTRAINT platform_settings_scope_level_scope_id_category_key_key UNIQUE
            (scope_level, scope_id, category, key);
    """,
    """
    ALTER TABLE ONLY public.rag_reindexing_jobs
        ADD CONSTRAINT rag_reindexing_jobs_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.rag_reindexing_pending_ingestions
        ADD CONSTRAINT rag_reindexing_pending_ingestions_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.reflexive_execution_sessions
        ADD CONSTRAINT reflexive_execution_sessions_execution_id_key UNIQUE (execution_id);
    """,
    """
    ALTER TABLE ONLY public.reflexive_execution_sessions
        ADD CONSTRAINT reflexive_execution_sessions_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.resource_leases
        ADD CONSTRAINT resource_leases_pkey PRIMARY KEY (id);
    """,
)
