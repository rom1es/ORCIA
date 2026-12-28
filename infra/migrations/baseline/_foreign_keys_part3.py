"""Baseline PostgreSQL triggers and foreign key constraints (part 3/3)."""

from __future__ import annotations

FK_AND_TRIGGER_STATEMENTS: tuple[str, ...] = (
    """
    ALTER TABLE ONLY public.trigger_webhook_deliveries
        ADD CONSTRAINT trigger_webhook_deliveries_trigger_id_fkey FOREIGN KEY (trigger_id)
            REFERENCES public.workflow_triggers(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.tripartite_trace_edges
        ADD CONSTRAINT tripartite_trace_edges_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.upstream_challenges
        ADD CONSTRAINT upstream_challenges_created_by_user_id_fkey FOREIGN KEY
            (created_by_user_id) REFERENCES public.users(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.upstream_challenges
        ADD CONSTRAINT upstream_challenges_run_id_fkey FOREIGN KEY (run_id) REFERENCES
            public.workflow_runs(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.upstream_challenges
        ADD CONSTRAINT upstream_challenges_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.user_connector_passthrough_tokens
        ADD CONSTRAINT user_connector_passthrough_tokens_connector_id_fkey FOREIGN KEY
            (connector_id) REFERENCES public.enterprise_connectors(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.user_onboarding_states
        ADD CONSTRAINT user_onboarding_states_invited_by_user_id_fkey FOREIGN KEY
            (invited_by_user_id) REFERENCES public.users(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.user_onboarding_states
        ADD CONSTRAINT user_onboarding_states_org_unit_id_fkey FOREIGN KEY (org_unit_id)
            REFERENCES public.org_units(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.user_onboarding_states
        ADD CONSTRAINT user_onboarding_states_user_id_fkey FOREIGN KEY (user_id) REFERENCES
            public.users(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.user_passthrough_credentials
        ADD CONSTRAINT user_passthrough_credentials_user_id_fkey FOREIGN KEY (user_id)
            REFERENCES public.users(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.user_transverse_groups
        ADD CONSTRAINT user_transverse_groups_group_id_fkey FOREIGN KEY (group_id)
            REFERENCES public.transverse_groups(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.user_transverse_groups
        ADD CONSTRAINT user_transverse_groups_user_id_fkey FOREIGN KEY (user_id) REFERENCES
            public.users(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.users
        ADD CONSTRAINT users_primary_org_unit_id_fkey FOREIGN KEY (primary_org_unit_id)
            REFERENCES public.org_units(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.vsm_definitions_v2
        ADD CONSTRAINT vsm_definitions_v2_pack_bundle_id_fkey FOREIGN KEY (pack_bundle_id)
            REFERENCES public.declarative_pack_bundles(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.wizard_sessions
        ADD CONSTRAINT wizard_sessions_user_id_fkey FOREIGN KEY (user_id) REFERENCES
            public.users(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workflow_definitions_v2
        ADD CONSTRAINT workflow_definitions_v2_pack_bundle_id_fkey FOREIGN KEY
            (pack_bundle_id) REFERENCES public.declarative_pack_bundles(id) ON DELETE
            CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workflow_definitions
        ADD CONSTRAINT workflow_definitions_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workflow_runs
        ADD CONSTRAINT workflow_runs_initiated_by_user_id_fkey FOREIGN KEY
            (initiated_by_user_id) REFERENCES public.users(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.workflow_runs
        ADD CONSTRAINT workflow_runs_parent_run_id_fkey FOREIGN KEY (parent_run_id)
            REFERENCES public.workflow_runs(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workflow_runs
        ADD CONSTRAINT workflow_runs_root_run_id_fkey FOREIGN KEY (root_run_id) REFERENCES
            public.workflow_runs(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workflow_runs
        ADD CONSTRAINT workflow_runs_trigger_id_fkey FOREIGN KEY (trigger_id) REFERENCES
            public.workflow_triggers(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.workflow_runs
        ADD CONSTRAINT workflow_runs_workflow_def_id_fkey FOREIGN KEY (workflow_def_id)
            REFERENCES public.workflow_definitions(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.workflow_runs
        ADD CONSTRAINT workflow_runs_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES
            public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workflow_triggers
        ADD CONSTRAINT workflow_triggers_contract_id_fkey FOREIGN KEY (contract_id)
            REFERENCES public.autonomy_contracts(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.workflow_triggers
        ADD CONSTRAINT workflow_triggers_workflow_def_id_fkey FOREIGN KEY (workflow_def_id)
            REFERENCES public.workflow_definitions(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workflow_triggers
        ADD CONSTRAINT workflow_triggers_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workflow_v2_runs
        ADD CONSTRAINT workflow_v2_runs_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_customization_overrides
        ADD CONSTRAINT workspace_customization_overrides_org_unit_id_fkey FOREIGN KEY
            (org_unit_id) REFERENCES public.org_units(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_customization_overrides
        ADD CONSTRAINT workspace_customization_overrides_user_id_fkey FOREIGN KEY (user_id)
            REFERENCES public.users(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_customization_overrides
        ADD CONSTRAINT workspace_customization_overrides_workspace_id_fkey FOREIGN KEY
            (workspace_id) REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_datasources
        ADD CONSTRAINT workspace_datasources_connector_id_fkey FOREIGN KEY (connector_id)
            REFERENCES public.enterprise_connectors(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.workspace_datasources
        ADD CONSTRAINT workspace_datasources_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_dna_mechanisms
        ADD CONSTRAINT workspace_dna_mechanisms_signed_by_user_id_fkey FOREIGN KEY
            (signed_by_user_id) REFERENCES public.users(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.workspace_dna_mechanisms
        ADD CONSTRAINT workspace_dna_mechanisms_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_exception_waivers
        ADD CONSTRAINT workspace_exception_waivers_approved_by_user_id_fkey FOREIGN KEY
            (approved_by_user_id) REFERENCES public.users(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_exception_waivers
        ADD CONSTRAINT workspace_exception_waivers_workspace_id_fkey FOREIGN KEY
            (workspace_id) REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_invitations
        ADD CONSTRAINT workspace_invitations_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_memberships
        ADD CONSTRAINT workspace_memberships_invited_org_unit_id_fkey FOREIGN KEY
            (invited_org_unit_id) REFERENCES public.org_units(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_memberships
        ADD CONSTRAINT workspace_memberships_user_id_fkey FOREIGN KEY (user_id) REFERENCES
            public.users(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_memberships
        ADD CONSTRAINT workspace_memberships_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_pack_activations
        ADD CONSTRAINT workspace_pack_activations_pack_bundle_id_fkey FOREIGN KEY
            (pack_bundle_id) REFERENCES public.declarative_pack_bundles(id) ON DELETE
            RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.workspace_pack_activations
        ADD CONSTRAINT workspace_pack_activations_workspace_id_fkey FOREIGN KEY
            (workspace_id) REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_pack_slot_bindings
        ADD CONSTRAINT workspace_pack_slot_bindings_bound_connector_id_fkey FOREIGN KEY
            (bound_connector_id) REFERENCES public.enterprise_connectors(id) ON DELETE SET
            NULL;
    """,
    """
    ALTER TABLE ONLY public.workspace_pack_slot_bindings
        ADD CONSTRAINT workspace_pack_slot_bindings_bound_datasource_id_fkey FOREIGN KEY
            (bound_datasource_id) REFERENCES public.workspace_datasources(id) ON DELETE SET
            NULL;
    """,
    """
    ALTER TABLE ONLY public.workspace_pack_slot_bindings
        ADD CONSTRAINT workspace_pack_slot_bindings_connector_scheme_fkey FOREIGN KEY
            (connector_scheme) REFERENCES public.connector_schemes(scheme);
    """,
    """
    ALTER TABLE ONLY public.workspace_pack_slot_bindings
        ADD CONSTRAINT workspace_pack_slot_bindings_pack_bundle_id_fkey FOREIGN KEY
            (pack_bundle_id) REFERENCES public.declarative_pack_bundles(id) ON DELETE
            CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspace_pack_slot_bindings
        ADD CONSTRAINT workspace_pack_slot_bindings_workspace_id_fkey FOREIGN KEY
            (workspace_id) REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.workspaces
        ADD CONSTRAINT workspaces_owner_org_unit_id_fkey FOREIGN KEY (owner_org_unit_id)
            REFERENCES public.org_units(id) ON DELETE RESTRICT;
    """,
)
