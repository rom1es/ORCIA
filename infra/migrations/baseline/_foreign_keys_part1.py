"""Baseline PostgreSQL triggers and foreign key constraints (part 1/3)."""

from __future__ import annotations

FK_AND_TRIGGER_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TRIGGER prevent_audit_ledger_mutation BEFORE DELETE OR UPDATE ON
        public.audit_ledger FOR EACH ROW EXECUTE FUNCTION
        public.prevent_audit_ledger_mutation();
    """,
    """
    CREATE TRIGGER trg_blackboard_snapshots_append_only BEFORE DELETE OR UPDATE ON
        public.blackboard_snapshots FOR EACH ROW EXECUTE FUNCTION
        public.prevent_blackboard_snapshot_mutation();
    """,
    """
    CREATE TRIGGER trg_workspace_pack_activations_scope_guard BEFORE INSERT OR UPDATE ON
        public.workspace_pack_activations FOR EACH ROW EXECUTE FUNCTION
        public.fn_enforce_workspace_pack_activation_scope();
    """,
    """
    ALTER TABLE ONLY public.assistant_folder_shares
        ADD CONSTRAINT assistant_folder_shares_folder_id_fkey FOREIGN KEY (folder_id)
            REFERENCES public.assistant_folders(folder_id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.assistant_folder_shares
        ADD CONSTRAINT assistant_folder_shares_grantee_user_id_fkey FOREIGN KEY
            (grantee_user_id) REFERENCES public.users(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.assistant_folder_shares
        ADD CONSTRAINT assistant_folder_shares_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.assistant_folders
        ADD CONSTRAINT assistant_folders_owner_user_id_fkey FOREIGN KEY (owner_user_id)
            REFERENCES public.users(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.assistant_folders
        ADD CONSTRAINT assistant_folders_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.assistant_thread_messages
        ADD CONSTRAINT assistant_thread_messages_thread_id_fkey FOREIGN KEY (thread_id)
            REFERENCES public.assistant_threads(thread_id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.assistant_thread_messages
        ADD CONSTRAINT assistant_thread_messages_workspace_id_fkey FOREIGN KEY
            (workspace_id) REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.assistant_threads
        ADD CONSTRAINT assistant_threads_creator_user_id_fkey FOREIGN KEY (creator_user_id)
            REFERENCES public.users(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.assistant_threads
        ADD CONSTRAINT assistant_threads_folder_id_fkey FOREIGN KEY (folder_id) REFERENCES
            public.assistant_folders(folder_id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.assistant_threads
        ADD CONSTRAINT assistant_threads_last_author_user_id_fkey FOREIGN KEY
            (last_author_user_id) REFERENCES public.users(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.assistant_threads
        ADD CONSTRAINT assistant_threads_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.assistant_turn_feedback
        ADD CONSTRAINT assistant_turn_feedback_user_id_fkey FOREIGN KEY (user_id) REFERENCES
            public.users(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.assistant_turn_feedback
        ADD CONSTRAINT assistant_turn_feedback_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.auth_login_challenges
        ADD CONSTRAINT auth_login_challenges_user_id_fkey FOREIGN KEY (user_id) REFERENCES
            public.users(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.autonomous_post_hoc_audits
        ADD CONSTRAINT autonomous_post_hoc_audits_contract_id_fkey FOREIGN KEY (contract_id)
            REFERENCES public.autonomy_contracts(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.autonomous_post_hoc_audits
        ADD CONSTRAINT autonomous_post_hoc_audits_run_id_fkey FOREIGN KEY (run_id)
            REFERENCES public.workflow_runs(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.autonomy_contracts
        ADD CONSTRAINT autonomy_contracts_service_principal_id_fkey FOREIGN KEY
            (service_principal_id) REFERENCES public.iam_accounts(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.blackboard_snapshots
        ADD CONSTRAINT blackboard_snapshots_parent_snapshot_id_fkey FOREIGN KEY
            (parent_snapshot_id) REFERENCES public.blackboard_snapshots(id) ON DELETE
            RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.blackboard_snapshots
        ADD CONSTRAINT blackboard_snapshots_run_id_fkey FOREIGN KEY (run_id) REFERENCES
            public.workflow_runs(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.blackboard_snapshots
        ADD CONSTRAINT blackboard_snapshots_step_execution_id_fkey FOREIGN KEY
            (step_execution_id) REFERENCES public.step_executions(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.catalog_acl_entries
        ADD CONSTRAINT catalog_acl_entries_grantee_org_unit_id_fkey FOREIGN KEY
            (grantee_org_unit_id) REFERENCES public.org_units(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.catalog_acl_entries
        ADD CONSTRAINT catalog_acl_entries_grantee_workspace_id_fkey FOREIGN KEY
            (grantee_workspace_id) REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.catalog_acl_entries
        ADD CONSTRAINT catalog_acl_entries_owner_org_unit_id_fkey FOREIGN KEY
            (owner_org_unit_id) REFERENCES public.org_units(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.catalog_acl_entries
        ADD CONSTRAINT catalog_acl_entries_owner_workspace_id_fkey FOREIGN KEY
            (owner_workspace_id) REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.catalog_items
        ADD CONSTRAINT catalog_items_owner_org_unit_id_fkey FOREIGN KEY (owner_org_unit_id)
            REFERENCES public.org_units(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.catalog_items
        ADD CONSTRAINT catalog_items_owner_workspace_id_fkey FOREIGN KEY
            (owner_workspace_id) REFERENCES public.workspaces(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.catalog_items
        ADD CONSTRAINT catalog_items_pack_bundle_id_fkey FOREIGN KEY (pack_bundle_id)
            REFERENCES public.declarative_pack_bundles(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.chunk_approvals
        ADD CONSTRAINT chunk_approvals_gate_evaluation_id_fkey FOREIGN KEY
            (gate_evaluation_id) REFERENCES public.gate_evaluations(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.chunk_approvals
        ADD CONSTRAINT chunk_approvals_human_anchor_signature_id_fkey FOREIGN KEY
            (human_anchor_signature_id) REFERENCES public.human_anchor_signatures(id) ON
            DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.chunk_approvals
        ADD CONSTRAINT chunk_approvals_run_id_fkey FOREIGN KEY (run_id) REFERENCES
            public.workflow_runs(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.chunk_approvals
        ADD CONSTRAINT chunk_approvals_step_execution_id_fkey FOREIGN KEY
            (step_execution_id) REFERENCES public.step_executions(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.chunk_approvals
        ADD CONSTRAINT chunk_approvals_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.code_graph_edges
        ADD CONSTRAINT code_graph_edges_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.datasource_webhook_deliveries
        ADD CONSTRAINT datasource_webhook_deliveries_datasource_id_fkey FOREIGN KEY
            (datasource_id) REFERENCES public.workspace_datasources(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.datasource_webhook_deliveries
        ADD CONSTRAINT datasource_webhook_deliveries_workspace_id_fkey FOREIGN KEY
            (workspace_id) REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.domain_events_outbox
        ADD CONSTRAINT domain_events_outbox_run_id_fkey FOREIGN KEY (run_id) REFERENCES
            public.workflow_runs(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.domain_events_outbox
        ADD CONSTRAINT domain_events_outbox_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.finops_budget_overrides
        ADD CONSTRAINT finops_budget_overrides_approved_by_fkey FOREIGN KEY (approved_by)
            REFERENCES public.users(id);
    """,
    """
    ALTER TABLE ONLY public.finops_budget_overrides
        ADD CONSTRAINT finops_budget_overrides_requested_by_fkey FOREIGN KEY (requested_by)
            REFERENCES public.users(id);
    """,
    """
    ALTER TABLE ONLY public.finops_budget_overrides
        ADD CONSTRAINT finops_budget_overrides_run_id_fkey FOREIGN KEY (run_id) REFERENCES
            public.workflow_runs(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.finops_workflow_baselines
        ADD CONSTRAINT finops_workflow_baselines_scope_id_fkey FOREIGN KEY (scope_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.finops_workflow_baselines
        ADD CONSTRAINT finops_workflow_baselines_workflow_definition_id_fkey FOREIGN KEY
            (workflow_definition_id) REFERENCES public.workflow_definitions(id) ON DELETE
            CASCADE;
    """,
    """
    ALTER TABLE ONLY public.autonomy_contracts
        ADD CONSTRAINT fk_autonomy_contracts_workspace FOREIGN KEY (workspace_id) REFERENCES
            public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.permission_broker_policies
        ADD CONSTRAINT fk_permission_broker_policies_scheme FOREIGN KEY (connector_scheme)
            REFERENCES public.connector_schemes(scheme) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.permission_broker_tickets
        ADD CONSTRAINT fk_permission_broker_tickets_scheme FOREIGN KEY (connector_scheme)
            REFERENCES public.connector_schemes(scheme) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.user_passthrough_credentials
        ADD CONSTRAINT fk_user_passthrough_credentials_scheme FOREIGN KEY (connector_scheme)
            REFERENCES public.connector_schemes(scheme) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.workspace_datasources
        ADD CONSTRAINT fk_workspace_datasources_scheme FOREIGN KEY (scheme) REFERENCES
            public.connector_schemes(scheme) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.gate_evaluations
        ADD CONSTRAINT gate_evaluations_run_id_fkey FOREIGN KEY (run_id) REFERENCES
            public.workflow_runs(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.gate_evaluations
        ADD CONSTRAINT gate_evaluations_step_execution_id_fkey FOREIGN KEY
            (step_execution_id) REFERENCES public.step_executions(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.gate_evaluations
        ADD CONSTRAINT gate_evaluations_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.human_anchor_signatures
        ADD CONSTRAINT human_anchor_signatures_authored_by_user_id_fkey FOREIGN KEY
            (authored_by_user_id) REFERENCES public.users(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.human_anchor_signatures
        ADD CONSTRAINT human_anchor_signatures_run_id_fkey FOREIGN KEY (run_id) REFERENCES
            public.workflow_runs(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.human_anchor_signatures
        ADD CONSTRAINT human_anchor_signatures_step_execution_id_fkey FOREIGN KEY
            (step_execution_id) REFERENCES public.step_executions(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.human_anchor_signatures
        ADD CONSTRAINT human_anchor_signatures_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.human_arbitration_requests
        ADD CONSTRAINT human_arbitration_requests_resolved_by_user_id_fkey FOREIGN KEY
            (resolved_by_user_id) REFERENCES public.users(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.human_arbitration_requests
        ADD CONSTRAINT human_arbitration_requests_run_id_fkey FOREIGN KEY (run_id)
            REFERENCES public.workflow_runs(id) ON DELETE CASCADE;
    """,
)
