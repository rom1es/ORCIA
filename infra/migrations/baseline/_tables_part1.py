"""Baseline PostgreSQL table definitions (part 1/7)."""

from __future__ import annotations

TABLE_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE public.assistant_folder_shares (
        share_id uuid NOT NULL,
        folder_id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        grantee_user_id uuid NOT NULL,
        access_role character varying(32) DEFAULT 'READ_ONLY'::character varying NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT assistant_folder_shares_access_role_check CHECK ((access_role IN
            ('READ_ONLY', 'CO_CONTRIBUTOR')))
    );
    """,
    """
    CREATE TABLE public.assistant_folders (
        folder_id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        owner_user_id uuid NOT NULL,
        title character varying(255) NOT NULL,
        pinned_notes_markdown text DEFAULT ''::text NOT NULL,
        visibility_mode character varying(32) DEFAULT 'PRIVATE'::character varying NOT NULL,
        consolidated_summary text DEFAULT ''::text NOT NULL,
        has_restricted_sources boolean DEFAULT false NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        working_attachments_uris jsonb DEFAULT '[]'::jsonb NOT NULL,
        evidence_tags text[] DEFAULT '{}'::text[] NOT NULL,
        CONSTRAINT assistant_folders_visibility_mode_check CHECK ((visibility_mode IN
            ('PRIVATE', 'SHARED_SELECTED', 'WORKSPACE_OPEN')))
    );
    """,
    """
    CREATE TABLE public.assistant_thread_messages (
        id uuid NOT NULL,
        thread_id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        turn_id uuid NOT NULL,
        parent_turn_id uuid,
        role character varying(16) NOT NULL,
        content text NOT NULL,
        citation_map jsonb DEFAULT '{}'::jsonb NOT NULL,
        token_count integer DEFAULT 0 NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT assistant_thread_messages_role_check CHECK ((role IN ('user',
            'assistant')))
    );
    """,
    """
    CREATE TABLE public.assistant_threads (
        thread_id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        folder_id uuid,
        creator_user_id uuid NOT NULL,
        title character varying(255) NOT NULL,
        thread_summary text DEFAULT ''::text NOT NULL,
        turn_count integer DEFAULT 0 NOT NULL,
        last_author_user_id uuid,
        last_author_passthrough_identity character varying(255),
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.assistant_turn_feedback (
        id uuid NOT NULL,
        turn_id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        user_id uuid NOT NULL,
        rating character varying(8) NOT NULL,
        reason_code character varying(64),
        comment text,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT assistant_turn_feedback_rating_check CHECK ((rating IN ('up', 'down')))
    );
    """,
    """
    CREATE TABLE public.audit_ledger (
        id uuid NOT NULL,
        source_event_id uuid NOT NULL,
        workspace_id uuid,
        org_unit_id uuid,
        scope_path character varying(256) DEFAULT 'GLOBAL'::character varying NOT NULL,
        run_id uuid,
        root_run_id uuid,
        step_execution_id uuid,
        actor_type character varying(64) NOT NULL,
        actor_id character varying(128) NOT NULL,
        actor_display_name character varying(256),
        actor_email character varying(256),
        event_type character varying(64) NOT NULL,
        summary text NOT NULL,
        model_id character varying(128),
        inference_tier character varying(32),
        effort character varying(32),
        input_tokens integer DEFAULT 0 NOT NULL,
        output_tokens integer DEFAULT 0 NOT NULL,
        cost_usd numeric(12,6) DEFAULT 0.000000 NOT NULL,
        cost_source character varying(32) DEFAULT 'INTERNAL_VERIFIED'::character varying NOT
            NULL,
        native_metric_type character varying(64),
        native_metric_value numeric(16,6),
        native_currency character varying(8),
        reported_by_remote boolean DEFAULT false NOT NULL,
        latency_ms integer DEFAULT 0 NOT NULL,
        trace_id character varying(64) NOT NULL,
        run_lock_sha256 character varying(64),
        pre_prompt_sha256 character varying(64),
        workflow_contract_sha256 character varying(64),
        cas_references_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        metadata_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.auth_login_challenges (
        id uuid NOT NULL,
        user_id uuid NOT NULL,
        challenge_token_hash character(64) NOT NULL,
        challenge_kind character varying(16) NOT NULL,
        otp_code_hash character(64),
        pending_totp_secret_encrypted text,
        masked_destination character varying(255),
        attempts_count integer DEFAULT 0 NOT NULL,
        max_attempts integer DEFAULT 5 NOT NULL,
        expires_at timestamp with time zone NOT NULL,
        consumed_at timestamp with time zone,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT auth_login_challenges_attempts_count_check CHECK ((attempts_count >= 0)),
        CONSTRAINT auth_login_challenges_challenge_kind_check CHECK ((challenge_kind IN
            ('EMAIL_OTP', 'TOTP', 'TOTP_ENROLL'))),
        CONSTRAINT auth_login_challenges_max_attempts_check CHECK ((max_attempts > 0))
    );
    """,
    """
    CREATE TABLE public.autonomous_post_hoc_audits (
        id uuid NOT NULL,
        run_id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        contract_id uuid NOT NULL,
        review_status character varying(48) DEFAULT 'PENDING_SAMPLE'::character varying NOT
            NULL,
        reviewer_user_id uuid,
        review_comment text,
        sampled_at timestamp with time zone DEFAULT now() NOT NULL,
        reviewed_at timestamp with time zone,
        CONSTRAINT autonomous_post_hoc_audits_review_status_check CHECK ((review_status IN
            ('PENDING_SAMPLE', 'VALIDATED', 'INVALIDATED_ROLLED_BACK')))
    );
    """,
    """
    CREATE TABLE public.autonomy_contracts (
        id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        workflow_id character varying(160) NOT NULL,
        workflow_version character varying(64) NOT NULL,
        workflow_sha256 character varying(80) NOT NULL,
        criticality character varying(32) NOT NULL,
        service_principal_id uuid NOT NULL,
        allowed_read_sources_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        allowed_write_actions_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        max_cost_per_run_usd numeric(12,6) NOT NULL,
        tie_break_policy character varying(64) NOT NULL,
        post_hoc_sampling_rate numeric(5,4) DEFAULT 0.15 NOT NULL,
        status character varying(32) DEFAULT 'ACTIVE'::character varying NOT NULL,
        signed_by_user_id uuid NOT NULL,
        signed_by_role character varying(48) NOT NULL,
        signature_sha256 character varying(80) NOT NULL,
        signed_at timestamp with time zone DEFAULT now() NOT NULL,
        revoked_at timestamp with time zone,
        revoked_by_user_id uuid,
        CONSTRAINT autonomy_contracts_criticality_check CHECK ((criticality IN
            ('LOW_NON_CRITICAL', 'STANDARD'))),
        CONSTRAINT autonomy_contracts_max_cost_per_run_usd_check CHECK
            ((max_cost_per_run_usd > (0)::numeric)),
        CONSTRAINT autonomy_contracts_post_hoc_sampling_rate_check CHECK
            (((post_hoc_sampling_rate >= 0.10) AND (post_hoc_sampling_rate <= 0.20))),
        CONSTRAINT autonomy_contracts_signed_by_role_check CHECK ((signed_by_role IN
            ('TEAM_LEAD', 'BU_LEAD', 'PLATFORM_ADMIN'))),
        CONSTRAINT autonomy_contracts_status_check CHECK ((status IN ('ACTIVE', 'REVOKED',
            'SUPERSEDED'))),
        CONSTRAINT autonomy_contracts_tie_break_policy_check CHECK ((tie_break_policy IN
            ('ONTOLOGY_AXIOM_FIRST', 'DEFER_AND_CONTINUE_WITH_ASSUMPTION',
            'PAUSE_AND_ESCALATE')))
    );
    """,
    """
    CREATE TABLE public.blackboard_snapshots (
        id uuid NOT NULL,
        snapshot_key character varying(160) NOT NULL,
        run_id uuid NOT NULL,
        step_execution_id uuid NOT NULL,
        parent_snapshot_id uuid,
        step_key character varying(128) NOT NULL,
        branch_status character varying(32) DEFAULT 'ACTIVE'::character varying NOT NULL,
        artifact_payload_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        artifact_cas_key character varying(255) NOT NULL,
        artifact_sha256 character(64) NOT NULL,
        memlog_summary_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        superseded_snapshot_ids_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT blackboard_snapshots_branch_status_check CHECK ((branch_status IN
            ('ACTIVE', 'SUPERSEDED')))
    );
    """,
    """
    CREATE TABLE public.catalog_acl_entries (
        id uuid NOT NULL,
        resource_id character varying(128) NOT NULL,
        resource_uri text NOT NULL,
        title character varying(255) DEFAULT ''::character varying NOT NULL,
        visibility_scope character varying(32) NOT NULL,
        owner_org_unit_id uuid NOT NULL,
        owner_workspace_id uuid,
        grantee_org_unit_id uuid,
        grantee_workspace_id uuid,
        can_discover boolean DEFAULT true NOT NULL,
        can_execute boolean DEFAULT false NOT NULL,
        can_read_source boolean DEFAULT false NOT NULL,
        can_edit boolean DEFAULT false NOT NULL,
        can_admin boolean DEFAULT false NOT NULL,
        system_prompt_secret text,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT catalog_acl_entries_visibility_scope_check CHECK ((visibility_scope IN
            ('DRAFT', 'SHARED_WORKSPACE', 'SHARED_TEAM', 'SHARED_BU', 'PUBLISHED_ORG',
            'PENDING_APPROVAL')))
    );
    """,
    """
    CREATE TABLE public.catalog_items (
        id uuid NOT NULL,
        resource_id character varying(128) NOT NULL,
        uri text NOT NULL,
        title character varying(255) NOT NULL,
        description text DEFAULT ''::text NOT NULL,
        resource_type character varying(32) NOT NULL,
        source_format character varying(32) DEFAULT 'ORCIA'::character varying NOT NULL,
        version character varying(64) NOT NULL,
        sha256 character varying(64) NOT NULL,
        cas_key character varying(128) NOT NULL,
        visibility_scope character varying(32) NOT NULL,
        owner_org_unit_id uuid NOT NULL,
        owner_workspace_id uuid,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        item_type character varying(64) DEFAULT 'CATALOG_RESOURCE'::character varying NOT
            NULL,
        metadata_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        pack_bundle_id uuid,
        CONSTRAINT catalog_items_resource_type_check CHECK ((resource_type IN ('workflow',
            'agent', 'skill', 'template', 'datasource'))),
        CONSTRAINT catalog_items_source_format_check CHECK ((source_format IN ('ORCIA',
            'BMAD_PACK'))),
        CONSTRAINT catalog_items_visibility_scope_check CHECK ((visibility_scope IN
            ('DRAFT', 'SHARED_WORKSPACE', 'SHARED_TEAM', 'SHARED_BU', 'PENDING_APPROVAL',
            'PUBLISHED_ORG')))
    );
    """,
    """
    CREATE TABLE public.chunk_approvals (
        id uuid NOT NULL,
        gate_evaluation_id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        run_id uuid NOT NULL,
        step_execution_id uuid NOT NULL,
        chunk_key character varying(128) NOT NULL,
        section_title character varying(255) NOT NULL,
        section_index integer DEFAULT 0 NOT NULL,
        content_markdown text DEFAULT ''::text NOT NULL,
        word_count integer DEFAULT 0 NOT NULL,
        human_authored_required boolean DEFAULT false NOT NULL,
        status character varying(32) DEFAULT 'PENDING'::character varying NOT NULL,
        reviewer_user_id character varying(128),
        human_anchor_signature_id uuid,
        challenge_reason text,
        reviewed_at timestamp with time zone,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT chunk_approvals_section_index_check CHECK ((section_index >= 0)),
        CONSTRAINT chunk_approvals_status_check CHECK ((status IN ('PENDING', 'APPROVED',
            'CO_EDITED', 'CHALLENGED', 'HUMAN_AMENDED_EXTERNAL'))),
        CONSTRAINT chunk_approvals_word_count_check CHECK ((word_count >= 0))
    );
    """,
    """
    CREATE TABLE public.claim_check_artifacts (
        id uuid NOT NULL,
        run_id character varying(128) NOT NULL,
        step_id character varying(128) NOT NULL,
        iteration_index integer DEFAULT 0 NOT NULL,
        s3_uri text NOT NULL,
        sha256 character(64) NOT NULL,
        byte_size bigint NOT NULL,
        mime_type character varying(128) DEFAULT 'text/markdown'::character varying NOT
            NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT claim_check_artifacts_byte_size_check CHECK ((byte_size >= 0))
    );
    """,
)
