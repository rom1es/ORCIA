"""Baseline primary key and unique constraints (part 2/2)."""

from __future__ import annotations

CONSTRAINT_STATEMENTS: tuple[str, ...] = (
    """
    ALTER TABLE ONLY public.resource_leases
        ADD CONSTRAINT resource_leases_resource_uri_key UNIQUE (resource_uri);
    """,
    """
    ALTER TABLE ONLY public.role_permission_grants
        ADD CONSTRAINT role_permission_grants_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.role_permission_grants
        ADD CONSTRAINT role_permission_grants_subject_type_subject_id_scope_path_v_key
            UNIQUE (subject_type, subject_id, scope_path, verb, effect);
    """,
    """
    ALTER TABLE ONLY public.run_lock_manifests
        ADD CONSTRAINT run_lock_manifests_pkey PRIMARY KEY (run_id);
    """,
    """
    ALTER TABLE ONLY public.step_executions
        ADD CONSTRAINT step_executions_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.step_executions
        ADD CONSTRAINT step_executions_step_execution_key_key UNIQUE (step_execution_key);
    """,
    """
    ALTER TABLE ONLY public.system_bootstrap_runs
        ADD CONSTRAINT system_bootstrap_runs_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.system_bootstrap_runs
        ADD CONSTRAINT system_bootstrap_runs_run_key_key UNIQUE (run_key);
    """,
    """
    ALTER TABLE ONLY public.task_notifications
        ADD CONSTRAINT task_notifications_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.task_notifications
        ADD CONSTRAINT task_notifications_source_event_id_key UNIQUE (source_event_id);
    """,
    """
    ALTER TABLE ONLY public.transverse_groups
        ADD CONSTRAINT transverse_groups_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.transverse_groups
        ADD CONSTRAINT transverse_groups_slug_key UNIQUE (slug);
    """,
    """
    ALTER TABLE ONLY public.trigger_webhook_deliveries
        ADD CONSTRAINT trigger_webhook_deliveries_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.tripartite_trace_edges
        ADD CONSTRAINT tripartite_trace_edges_edge_key_key UNIQUE (edge_key);
    """,
    """
    ALTER TABLE ONLY public.tripartite_trace_edges
        ADD CONSTRAINT tripartite_trace_edges_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.upstream_challenges
        ADD CONSTRAINT upstream_challenges_challenge_key_key UNIQUE (challenge_key);
    """,
    """
    ALTER TABLE ONLY public.upstream_challenges
        ADD CONSTRAINT upstream_challenges_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.assistant_folder_shares
        ADD CONSTRAINT uq_assistant_folder_share_grantee UNIQUE (folder_id,
            grantee_user_id);
    """,
    """
    ALTER TABLE ONLY public.assistant_thread_messages
        ADD CONSTRAINT uq_assistant_thread_messages_turn_role UNIQUE (turn_id, role);
    """,
    """
    ALTER TABLE ONLY public.assistant_turn_feedback
        ADD CONSTRAINT uq_assistant_turn_feedback_turn_user UNIQUE (turn_id, user_id);
    """,
    """
    ALTER TABLE ONLY public.chunk_approvals
        ADD CONSTRAINT uq_chunk_approvals_gate_chunk UNIQUE (gate_evaluation_id, chunk_key);
    """,
    """
    ALTER TABLE ONLY public.datasource_webhook_deliveries
        ADD CONSTRAINT uq_datasource_webhook_deliveries_ds_key UNIQUE (datasource_id,
            delivery_key);
    """,
    """
    ALTER TABLE ONLY public.mcp_exposed_agents
        ADD CONSTRAINT uq_mcp_exposed_agents_ws_agent UNIQUE (workspace_slug, agent_slug);
    """,
    """
    ALTER TABLE ONLY public.ontology_rejected_candidates
        ADD CONSTRAINT uq_ontology_rejected_candidate_fp UNIQUE (workspace_id,
            canonical_term_fingerprint);
    """,
    """
    ALTER TABLE ONLY public.declarative_pack_bundles
        ADD CONSTRAINT uq_pack_bundle_scope_slug_ver UNIQUE (scope_type, scope_id, slug,
            version);
    """,
    """
    ALTER TABLE ONLY public.trigger_webhook_deliveries
        ADD CONSTRAINT uq_trigger_webhook_delivery UNIQUE (trigger_id, delivery_key);
    """,
    """
    ALTER TABLE ONLY public.workflow_runs
        ADD CONSTRAINT uq_workflow_runs_trigger_idempotency UNIQUE (trigger_id,
            trigger_idempotency_key);
    """,
    """
    ALTER TABLE ONLY public.workspace_dna_mechanisms
        ADD CONSTRAINT uq_workspace_dna_mechanisms_ws_rule UNIQUE (workspace_id, rule_id);
    """,
    """
    ALTER TABLE ONLY public.workspace_exception_waivers
        ADD CONSTRAINT uq_workspace_exception_waiver_rule_sha UNIQUE (workspace_id,
            source_uri, source_sha256, conflict_rule_id);
    """,
    """
    ALTER TABLE ONLY public.workspace_pack_activations
        ADD CONSTRAINT uq_workspace_pack_priority UNIQUE (workspace_id, priority_order)
            DEFERRABLE INITIALLY DEFERRED;
    """,
    """
    ALTER TABLE ONLY public.user_connector_passthrough_tokens
        ADD CONSTRAINT user_connector_passthrough_tokens_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.user_connector_passthrough_tokens
        ADD CONSTRAINT user_connector_passthrough_tokens_user_id_connector_id_key UNIQUE
            (user_id, connector_id);
    """,
    """
    ALTER TABLE ONLY public.user_mcp_tokens
        ADD CONSTRAINT user_mcp_tokens_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.user_mcp_tokens
        ADD CONSTRAINT user_mcp_tokens_token_sha256_key UNIQUE (token_sha256);
    """,
    """
    ALTER TABLE ONLY public.user_onboarding_states
        ADD CONSTRAINT user_onboarding_states_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.user_onboarding_states
        ADD CONSTRAINT user_onboarding_states_user_email_key UNIQUE (user_email);
    """,
    """
    ALTER TABLE ONLY public.user_passthrough_credentials
        ADD CONSTRAINT user_passthrough_credentials_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.user_passthrough_credentials
        ADD CONSTRAINT user_passthrough_credentials_user_id_connector_scheme_targe_key
            UNIQUE (user_id, connector_scheme, target_host);
    """,
    """
    ALTER TABLE ONLY public.user_preferences
        ADD CONSTRAINT user_preferences_pkey PRIMARY KEY (user_id);
    """,
    """
    ALTER TABLE ONLY public.user_transverse_groups
        ADD CONSTRAINT user_transverse_groups_pkey PRIMARY KEY (user_id, group_id);
    """,
    """
    ALTER TABLE ONLY public.users
        ADD CONSTRAINT users_email_key UNIQUE (email);
    """,
    """
    ALTER TABLE ONLY public.users
        ADD CONSTRAINT users_oidc_subject_key UNIQUE (oidc_subject);
    """,
    """
    ALTER TABLE ONLY public.users
        ADD CONSTRAINT users_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.vsm_definitions_v2
        ADD CONSTRAINT vsm_definitions_v2_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.wizard_sessions
        ADD CONSTRAINT wizard_sessions_dbos_workflow_id_key UNIQUE (dbos_workflow_id);
    """,
    """
    ALTER TABLE ONLY public.wizard_sessions
        ADD CONSTRAINT wizard_sessions_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workflow_definitions
        ADD CONSTRAINT workflow_definitions_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workflow_definitions
        ADD CONSTRAINT workflow_definitions_uri_key UNIQUE (uri);
    """,
    """
    ALTER TABLE ONLY public.workflow_definitions_v2
        ADD CONSTRAINT workflow_definitions_v2_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workflow_runs
        ADD CONSTRAINT workflow_runs_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workflow_runs
        ADD CONSTRAINT workflow_runs_run_key_key UNIQUE (run_key);
    """,
    """
    ALTER TABLE ONLY public.workflow_triggers
        ADD CONSTRAINT workflow_triggers_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workflow_triggers
        ADD CONSTRAINT workflow_triggers_trigger_key_key UNIQUE (trigger_key);
    """,
    """
    ALTER TABLE ONLY public.workflow_v2_runs
        ADD CONSTRAINT workflow_v2_runs_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workflow_v2_runs
        ADD CONSTRAINT workflow_v2_runs_run_id_key UNIQUE (run_id);
    """,
    """
    ALTER TABLE ONLY public.workspace_customization_overrides
        ADD CONSTRAINT workspace_customization_overrides_override_key_key UNIQUE
            (override_key);
    """,
    """
    ALTER TABLE ONLY public.workspace_customization_overrides
        ADD CONSTRAINT workspace_customization_overrides_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workspace_datasources
        ADD CONSTRAINT workspace_datasources_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workspace_datasources
        ADD CONSTRAINT workspace_datasources_workspace_id_alias_key UNIQUE (workspace_id,
            alias);
    """,
    """
    ALTER TABLE ONLY public.workspace_dna_mechanisms
        ADD CONSTRAINT workspace_dna_mechanisms_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workspace_exception_waivers
        ADD CONSTRAINT workspace_exception_waivers_pkey PRIMARY KEY (waiver_id);
    """,
    """
    ALTER TABLE ONLY public.workspace_invitations
        ADD CONSTRAINT workspace_invitations_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workspace_invitations
        ADD CONSTRAINT workspace_invitations_token_sha256_key UNIQUE (token_sha256);
    """,
    """
    ALTER TABLE ONLY public.workspace_llm_tier_mappings
        ADD CONSTRAINT workspace_llm_tier_mappings_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workspace_llm_tier_mappings
        ADD CONSTRAINT workspace_llm_tier_mappings_scope_id_inference_tier_effort__key
            UNIQUE (scope_id, inference_tier, effort, fallback_order);
    """,
    """
    ALTER TABLE ONLY public.workspace_memberships
        ADD CONSTRAINT workspace_memberships_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workspace_pack_activations
        ADD CONSTRAINT workspace_pack_activations_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workspace_pack_activations
        ADD CONSTRAINT workspace_pack_activations_workspace_id_pack_slug_key UNIQUE
            (workspace_id, pack_slug);
    """,
    """
    ALTER TABLE ONLY public.workspace_pack_slot_bindings
        ADD CONSTRAINT workspace_pack_slot_bindings_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workspace_pack_slot_bindings
        ADD CONSTRAINT workspace_pack_slot_bindings_workspace_id_pack_slug_slot_ke_key
            UNIQUE (workspace_id, pack_slug, slot_key);
    """,
    """
    ALTER TABLE ONLY public.workspaces
        ADD CONSTRAINT workspaces_pkey PRIMARY KEY (id);
    """,
    """
    ALTER TABLE ONLY public.workspaces
        ADD CONSTRAINT workspaces_slug_key UNIQUE (slug);
    """,
)
