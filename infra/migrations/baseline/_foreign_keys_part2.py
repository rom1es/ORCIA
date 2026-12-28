"""Baseline PostgreSQL triggers and foreign key constraints (part 2/3)."""

from __future__ import annotations

FK_AND_TRIGGER_STATEMENTS: tuple[str, ...] = (
    """
    ALTER TABLE ONLY public.human_arbitration_requests
        ADD CONSTRAINT human_arbitration_requests_step_execution_id_fkey FOREIGN KEY
            (step_execution_id) REFERENCES public.step_executions(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.human_arbitration_requests
        ADD CONSTRAINT human_arbitration_requests_workspace_id_fkey FOREIGN KEY
            (workspace_id) REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.inference_attempts
        ADD CONSTRAINT inference_attempts_run_id_fkey FOREIGN KEY (run_id) REFERENCES
            public.workflow_runs(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.inference_attempts
        ADD CONSTRAINT inference_attempts_step_execution_id_fkey FOREIGN KEY
            (step_execution_id) REFERENCES public.step_executions(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.kb_chunks
        ADD CONSTRAINT kb_chunks_document_id_fkey FOREIGN KEY (document_id) REFERENCES
            public.kb_documents(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.kb_chunks
        ADD CONSTRAINT kb_chunks_embedding_model_id_fkey FOREIGN KEY (embedding_model_id)
            REFERENCES public.workspace_llm_tier_mappings(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.kb_chunks
        ADD CONSTRAINT kb_chunks_parent_chunk_id_fkey FOREIGN KEY (parent_chunk_id)
            REFERENCES public.kb_chunks(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.kb_chunks
        ADD CONSTRAINT kb_chunks_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES
            public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.kb_documents
        ADD CONSTRAINT kb_documents_datasource_id_fkey FOREIGN KEY (datasource_id)
            REFERENCES public.workspace_datasources(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.kb_documents
        ADD CONSTRAINT kb_documents_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES
            public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.kb_stale_alerts
        ADD CONSTRAINT kb_stale_alerts_document_id_fkey FOREIGN KEY (document_id) REFERENCES
            public.kb_documents(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.kb_stale_alerts
        ADD CONSTRAINT kb_stale_alerts_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.ontology_axioms
        ADD CONSTRAINT ontology_axioms_concept_id_fkey FOREIGN KEY (concept_id) REFERENCES
            public.ontology_concepts(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.ontology_axioms
        ADD CONSTRAINT ontology_axioms_pack_bundle_id_fkey FOREIGN KEY (pack_bundle_id)
            REFERENCES public.declarative_pack_bundles(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.ontology_concepts
        ADD CONSTRAINT ontology_concepts_pack_bundle_id_fkey FOREIGN KEY (pack_bundle_id)
            REFERENCES public.declarative_pack_bundles(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.ontology_concepts
        ADD CONSTRAINT ontology_concepts_parent_concept_id_fkey FOREIGN KEY
            (parent_concept_id) REFERENCES public.ontology_concepts(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.ontology_promotion_proposals
        ADD CONSTRAINT ontology_promotion_proposals_concept_id_fkey FOREIGN KEY (concept_id)
            REFERENCES public.ontology_concepts(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.ontology_promotion_proposals
        ADD CONSTRAINT ontology_promotion_proposals_proposed_by_user_id_fkey FOREIGN KEY
            (proposed_by_user_id) REFERENCES public.users(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.ontology_rejected_candidates
        ADD CONSTRAINT ontology_rejected_candidates_rejected_by_user_id_fkey FOREIGN KEY
            (rejected_by_user_id) REFERENCES public.users(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.ontology_rejected_candidates
        ADD CONSTRAINT ontology_rejected_candidates_workspace_id_fkey FOREIGN KEY
            (workspace_id) REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.ontology_relations
        ADD CONSTRAINT ontology_relations_pack_bundle_id_fkey FOREIGN KEY (pack_bundle_id)
            REFERENCES public.declarative_pack_bundles(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.ontology_relations
        ADD CONSTRAINT ontology_relations_source_concept_id_fkey FOREIGN KEY
            (source_concept_id) REFERENCES public.ontology_concepts(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.ontology_relations
        ADD CONSTRAINT ontology_relations_target_concept_id_fkey FOREIGN KEY
            (target_concept_id) REFERENCES public.ontology_concepts(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.org_units
        ADD CONSTRAINT org_units_parent_id_fkey FOREIGN KEY (parent_id) REFERENCES
            public.org_units(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.pack_dna_mechanisms
        ADD CONSTRAINT pack_dna_mechanisms_pack_bundle_id_fkey FOREIGN KEY (pack_bundle_id)
            REFERENCES public.declarative_pack_bundles(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.pack_draft_memberships
        ADD CONSTRAINT pack_draft_memberships_catalog_item_id_fkey FOREIGN KEY
            (catalog_item_id) REFERENCES public.catalog_items(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.pack_draft_memberships
        ADD CONSTRAINT pack_draft_memberships_dna_mechanism_id_fkey FOREIGN KEY
            (dna_mechanism_id) REFERENCES public.pack_dna_mechanisms(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.pack_draft_memberships
        ADD CONSTRAINT pack_draft_memberships_draft_bundle_id_fkey FOREIGN KEY
            (draft_bundle_id) REFERENCES public.declarative_pack_bundles(id) ON DELETE
            CASCADE;
    """,
    """
    ALTER TABLE ONLY public.pack_draft_memberships
        ADD CONSTRAINT pack_draft_memberships_ontology_axiom_id_fkey FOREIGN KEY
            (ontology_axiom_id) REFERENCES public.ontology_axioms(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.pack_draft_memberships
        ADD CONSTRAINT pack_draft_memberships_ontology_concept_id_fkey FOREIGN KEY
            (ontology_concept_id) REFERENCES public.ontology_concepts(id) ON DELETE
            RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.pack_draft_memberships
        ADD CONSTRAINT pack_draft_memberships_ontology_relation_id_fkey FOREIGN KEY
            (ontology_relation_id) REFERENCES public.ontology_relations(id) ON DELETE
            RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.pack_draft_memberships
        ADD CONSTRAINT pack_draft_memberships_policy_id_fkey FOREIGN KEY (policy_id)
            REFERENCES public.permission_broker_policies(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.pack_draft_memberships
        ADD CONSTRAINT pack_draft_memberships_vsm_v2_id_fkey FOREIGN KEY (vsm_v2_id)
            REFERENCES public.vsm_definitions_v2(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.pack_draft_memberships
        ADD CONSTRAINT pack_draft_memberships_workflow_v2_id_fkey FOREIGN KEY
            (workflow_v2_id) REFERENCES public.workflow_definitions_v2(id) ON DELETE
            RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.permission_broker_policies
        ADD CONSTRAINT permission_broker_policies_approved_by_admin_id_fkey FOREIGN KEY
            (approved_by_admin_id) REFERENCES public.users(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.permission_broker_policies
        ADD CONSTRAINT permission_broker_policies_human_anchor_author_id_fkey FOREIGN KEY
            (human_anchor_author_id) REFERENCES public.users(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.permission_broker_policies
        ADD CONSTRAINT permission_broker_policies_pack_bundle_id_fkey FOREIGN KEY
            (pack_bundle_id) REFERENCES public.declarative_pack_bundles(id) ON DELETE
            CASCADE;
    """,
    """
    ALTER TABLE ONLY public.permission_broker_tickets
        ADD CONSTRAINT permission_broker_tickets_policy_id_fkey FOREIGN KEY (policy_id)
            REFERENCES public.permission_broker_policies(id) ON DELETE RESTRICT;
    """,
    """
    ALTER TABLE ONLY public.permission_broker_tickets
        ADD CONSTRAINT permission_broker_tickets_requester_user_id_fkey FOREIGN KEY
            (requester_user_id) REFERENCES public.users(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.permission_broker_tickets
        ADD CONSTRAINT permission_broker_tickets_workspace_id_fkey FOREIGN KEY
            (workspace_id) REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.rag_reindexing_jobs
        ADD CONSTRAINT rag_reindexing_jobs_cancelled_by_job_id_fkey FOREIGN KEY
            (cancelled_by_job_id) REFERENCES public.rag_reindexing_jobs(id) ON DELETE SET
            NULL;
    """,
    """
    ALTER TABLE ONLY public.rag_reindexing_jobs
        ADD CONSTRAINT rag_reindexing_jobs_target_model_id_fkey FOREIGN KEY
            (target_model_id) REFERENCES public.workspace_llm_tier_mappings(id) ON DELETE
            CASCADE;
    """,
    """
    ALTER TABLE ONLY public.rag_reindexing_pending_ingestions
        ADD CONSTRAINT rag_reindexing_pending_ingestions_datasource_id_fkey FOREIGN KEY
            (datasource_id) REFERENCES public.workspace_datasources(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.rag_reindexing_pending_ingestions
        ADD CONSTRAINT rag_reindexing_pending_ingestions_job_id_fkey FOREIGN KEY (job_id)
            REFERENCES public.rag_reindexing_jobs(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.rag_reindexing_pending_ingestions
        ADD CONSTRAINT rag_reindexing_pending_ingestions_workspace_id_fkey FOREIGN KEY
            (workspace_id) REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.role_permission_grants
        ADD CONSTRAINT role_permission_grants_granted_by_user_id_fkey FOREIGN KEY
            (granted_by_user_id) REFERENCES public.users(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.run_lock_manifests
        ADD CONSTRAINT run_lock_manifests_run_id_fkey FOREIGN KEY (run_id) REFERENCES
            public.workflow_runs(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.step_executions
        ADD CONSTRAINT step_executions_child_run_id_fkey FOREIGN KEY (child_run_id)
            REFERENCES public.workflow_runs(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.step_executions
        ADD CONSTRAINT step_executions_run_id_fkey FOREIGN KEY (run_id) REFERENCES
            public.workflow_runs(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.system_bootstrap_runs
        ADD CONSTRAINT system_bootstrap_runs_target_org_unit_id_fkey FOREIGN KEY
            (target_org_unit_id) REFERENCES public.org_units(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.system_bootstrap_runs
        ADD CONSTRAINT system_bootstrap_runs_target_workspace_id_fkey FOREIGN KEY
            (target_workspace_id) REFERENCES public.workspaces(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.system_bootstrap_runs
        ADD CONSTRAINT system_bootstrap_runs_triggered_by_user_id_fkey FOREIGN KEY
            (triggered_by_user_id) REFERENCES public.users(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.task_notifications
        ADD CONSTRAINT task_notifications_claimed_by_user_id_fkey FOREIGN KEY
            (claimed_by_user_id) REFERENCES public.users(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.task_notifications
        ADD CONSTRAINT task_notifications_run_id_fkey FOREIGN KEY (run_id) REFERENCES
            public.workflow_runs(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.task_notifications
        ADD CONSTRAINT task_notifications_step_execution_id_fkey FOREIGN KEY
            (step_execution_id) REFERENCES public.step_executions(id) ON DELETE CASCADE;
    """,
    """
    ALTER TABLE ONLY public.task_notifications
        ADD CONSTRAINT task_notifications_target_team_id_fkey FOREIGN KEY (target_team_id)
            REFERENCES public.org_units(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.task_notifications
        ADD CONSTRAINT task_notifications_target_user_id_fkey FOREIGN KEY (target_user_id)
            REFERENCES public.users(id) ON DELETE SET NULL;
    """,
    """
    ALTER TABLE ONLY public.task_notifications
        ADD CONSTRAINT task_notifications_workspace_id_fkey FOREIGN KEY (workspace_id)
            REFERENCES public.workspaces(id) ON DELETE CASCADE;
    """,
)
