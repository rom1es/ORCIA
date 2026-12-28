"""Baseline PostgreSQL table definitions (part 5/7)."""

from __future__ import annotations

TABLE_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE public.resource_leases (
        id uuid NOT NULL,
        resource_uri character varying(512) NOT NULL,
        resource_class character varying(64) DEFAULT 'DEFAULT'::character varying NOT NULL,
        holder_run_id uuid NOT NULL,
        holder_root_run_id uuid NOT NULL,
        holder_parent_run_id uuid,
        holder_step_execution_id uuid NOT NULL,
        fencing_token bigint NOT NULL,
        acquired_at timestamp with time zone DEFAULT now() NOT NULL,
        expires_at timestamp with time zone NOT NULL,
        CONSTRAINT resource_leases_fencing_token_check CHECK ((fencing_token > 0))
    );
    """,
    """
    CREATE TABLE public.role_permission_grants (
        id uuid NOT NULL,
        subject_type character varying(32) NOT NULL,
        subject_id character varying(128) NOT NULL,
        scope_path character varying(512) NOT NULL,
        verb character varying(32) NOT NULL,
        effect character varying(32) DEFAULT 'ALLOW'::character varying NOT NULL,
        inheritance_block boolean DEFAULT false NOT NULL,
        conditions_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        hidden_when_unauthorized boolean DEFAULT false NOT NULL,
        granted_by_user_id uuid,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        resource_kind character varying(32) DEFAULT 'ALL'::character varying NOT NULL,
        CONSTRAINT role_permission_grants_effect_check CHECK ((effect IN ('ALLOW', 'DENY',
            'INHERITANCE_BLOCK'))),
        CONSTRAINT role_permission_grants_resource_kind_check CHECK ((resource_kind IN
            ('ALL', 'WORKFLOW', 'AGENT', 'DATASOURCE', 'CONNECTOR'))),
        CONSTRAINT role_permission_grants_subject_type_check CHECK ((subject_type IN
            ('USER', 'ROLE', 'SERVICE_PRINCIPAL'))),
        CONSTRAINT role_permission_grants_verb_check CHECK ((verb IN ('create', 'read',
            'update', 'delete', 'execute', 'grant')))
    );
    """,
    """
    CREATE TABLE public.run_lock_manifests (
        run_id uuid NOT NULL,
        manifest_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        overrides_sha256 character varying(64) NOT NULL,
        kb_snapshot_hash character varying(64) NOT NULL,
        manifest_sha256 character varying(64) NOT NULL,
        locked_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.step_executions (
        id uuid NOT NULL,
        step_execution_key character varying(160) NOT NULL,
        run_id uuid NOT NULL,
        step_key character varying(128) NOT NULL,
        step_index integer NOT NULL,
        step_type character varying(32) DEFAULT 'AGENT'::character varying NOT NULL,
        execution_mode character varying(32) DEFAULT 'INTERACTIVE_COACHING'::character
            varying NOT NULL,
        status character varying(48) DEFAULT 'PENDING'::character varying NOT NULL,
        attempt_count integer DEFAULT 0 NOT NULL,
        max_agent_retries integer DEFAULT 3 NOT NULL,
        draft_artifact_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        draft_cas_key character varying(255),
        step_memlog_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        hydrated_input_uris_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        child_run_id uuid,
        committed_snapshot_id uuid,
        cost_usd numeric(12,4) DEFAULT 0.0000 NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        claimed_by_user_id uuid,
        claimed_at timestamp with time zone,
        CONSTRAINT ck_step_executions_status CHECK ((status IN ('PENDING',
            'WAITING_FOR_HUMAN_ANCHOR', 'EXECUTING_AGENT', 'WAITING_FOR_HUMAN_ARBITRATION',
            'EVALUATING_GATES', 'WAITING_FOR_HUMAN_GATE', 'COMMITTED', 'CHALLENGED_REWIND',
            'PAUSED_BUDGET_EXCEEDED', 'PAUSED_MAX_RETRIES', 'FAILED'))),
        CONSTRAINT step_executions_attempt_count_check CHECK (((attempt_count >= 0) AND
            (attempt_count <= 10))),
        CONSTRAINT step_executions_execution_mode_check CHECK ((execution_mode IN
            ('INTERACTIVE_COACHING', 'BACKGROUND_FAST_PATH', 'AUTONOMOUS_CONTRACT'))),
        CONSTRAINT step_executions_max_agent_retries_check CHECK (((max_agent_retries >= 1)
            AND (max_agent_retries <= 10))),
        CONSTRAINT step_executions_step_index_check CHECK ((step_index >= 0)),
        CONSTRAINT step_executions_step_type_check CHECK ((step_type IN ('AGENT', 'SKILL',
            'SUB_WORKFLOW', 'POST_ACTION_VERIFICATION')))
    );
    """,
    """
    CREATE TABLE public.system_bootstrap_runs (
        id uuid NOT NULL,
        run_key character varying(128) NOT NULL,
        workflow_uri character varying(128) NOT NULL,
        scope_level character varying(32) NOT NULL,
        target_org_unit_id uuid,
        target_workspace_id uuid,
        triggered_by_user_id uuid NOT NULL,
        status character varying(32) NOT NULL,
        gate_passed boolean DEFAULT false NOT NULL,
        gate_report_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        execution_payload_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT system_bootstrap_runs_scope_level_check CHECK ((scope_level IN ('GLOBAL',
            'BU', 'TEAM', 'WORKSPACE'))),
        CONSTRAINT system_bootstrap_runs_status_check CHECK ((status IN ('COMPLETED',
            'BLOCKED_BY_GATE', 'FAILED'))),
        CONSTRAINT system_bootstrap_runs_workflow_uri_check CHECK (((workflow_uri)::text ~~
            'orcia://system/bootstrap/%'::text))
    );
    """,
    """
    CREATE TABLE public.task_notifications (
        id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        target_team_id uuid,
        target_user_id uuid,
        run_id uuid NOT NULL,
        step_execution_id uuid NOT NULL,
        step_key character varying(128) NOT NULL,
        notification_type character varying(64) NOT NULL,
        scope_kind character varying(32) DEFAULT 'TEAM'::character varying NOT NULL,
        title character varying(255) NOT NULL,
        summary text DEFAULT ''::text NOT NULL,
        status character varying(32) DEFAULT 'OPEN'::character varying NOT NULL,
        claimed_by_user_id uuid,
        claimed_by_display_name character varying(160),
        claimed_at timestamp with time zone,
        lock_expires_at timestamp with time zone,
        source_event_id uuid,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT task_notifications_notification_type_check CHECK ((notification_type IN
            ('HUMAN_GATE', 'HUMAN_ARBITRATION', 'HUMAN_ANCHOR', 'UPSTREAM_CHALLENGE',
            'PERMISSION_ALERT', 'STALE_WARNING', 'AUTONOMOUS_ESCALATION',
            'POST_HOC_AUDIT_SAMPLE'))),
        CONSTRAINT task_notifications_scope_kind_check CHECK ((scope_kind IN ('PERSONAL',
            'TEAM'))),
        CONSTRAINT task_notifications_status_check CHECK ((status IN ('OPEN', 'CLAIMED',
            'RESOLVED')))
    );
    """,
    """
    CREATE TABLE public.transverse_groups (
        id uuid NOT NULL,
        slug character varying(128) NOT NULL,
        name character varying(255) NOT NULL,
        description text DEFAULT ''::text NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.trigger_webhook_deliveries (
        id uuid NOT NULL,
        trigger_id uuid NOT NULL,
        delivery_key character varying(255) NOT NULL,
        received_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.tripartite_trace_edges (
        id uuid NOT NULL,
        edge_key character varying(128) NOT NULL,
        workspace_id uuid NOT NULL,
        source_uri text NOT NULL,
        source_node_type character varying(32) NOT NULL,
        target_uri text NOT NULL,
        target_node_type character varying(32) NOT NULL,
        relation_type character varying(32) NOT NULL,
        jira_issue_key character varying(64),
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT tripartite_trace_edges_relation_type_check CHECK ((relation_type IN
            ('DOCUMENTS', 'SPECIFIES', 'FIXES', 'BLOCKS', 'IMPLEMENTS_ISSUE',
            'AFFECTS_CONCEPT'))),
        CONSTRAINT tripartite_trace_edges_source_node_type_check CHECK ((source_node_type IN
            ('CONFLUENCE_PAGE', 'JIRA_ISSUE', 'GIT_SYMBOL', 'GIT_COMMIT',
            'ONTOLOGY_CONCEPT'))),
        CONSTRAINT tripartite_trace_edges_target_node_type_check CHECK ((target_node_type IN
            ('CONFLUENCE_PAGE', 'JIRA_ISSUE', 'GIT_SYMBOL', 'GIT_COMMIT',
            'ONTOLOGY_CONCEPT')))
    );
    """,
    """
    CREATE TABLE public.upstream_challenges (
        id uuid NOT NULL,
        challenge_key character varying(160) NOT NULL,
        workspace_id uuid NOT NULL,
        run_id uuid NOT NULL,
        challenger_step_key character varying(128) NOT NULL,
        target_upstream_step_key character varying(128) NOT NULL,
        challenged_section_key character varying(128) NOT NULL,
        challenge_reason text NOT NULL,
        target_profile_archetype character varying(48) DEFAULT 'PM_PO'::character varying
            NOT NULL,
        translated_summary text NOT NULL,
        invalidated_steps_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        invalidated_sections_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        invalidated_axioms_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        status character varying(48) DEFAULT 'OPEN'::character varying NOT NULL,
        created_by_user_id uuid NOT NULL,
        outbox_event_id uuid,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        resolved_at timestamp with time zone,
        CONSTRAINT upstream_challenges_challenge_reason_check CHECK
            ((char_length(btrim(challenge_reason)) >= 10)),
        CONSTRAINT upstream_challenges_status_check CHECK ((status IN ('OPEN',
            'RESOLVED_REVISED', 'REPLAYED')))
    );
    """,
    """
    CREATE TABLE public.user_connector_passthrough_tokens (
        id uuid NOT NULL,
        user_id character varying(128) NOT NULL,
        connector_id uuid NOT NULL,
        external_author_login character varying(160),
        encrypted_token text NOT NULL,
        secret_fingerprint character varying(32) NOT NULL,
        status character varying(32) DEFAULT 'ACTIVE'::character varying NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT user_connector_passthrough_tokens_status_check CHECK ((status IN
            ('ACTIVE', 'REVOKED')))
    );
    """,
    """
    CREATE TABLE public.user_mcp_tokens (
        id uuid NOT NULL,
        user_id character varying(128) NOT NULL,
        label character varying(128) NOT NULL,
        token_prefix character varying(24) NOT NULL,
        token_sha256 character varying(64) NOT NULL,
        scopes_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        expires_in_days integer DEFAULT 30 NOT NULL,
        rpm_limit integer DEFAULT 60 NOT NULL,
        target_kind character varying(16) DEFAULT 'SPACE'::character varying NOT NULL,
        target_slug character varying(128) DEFAULT 'default'::character varying NOT NULL,
        mcp_endpoint_uri character varying(256) DEFAULT
            '/api/v1/mcp/spaces/default'::character varying NOT NULL,
        ide_json_snippet text DEFAULT ''::text NOT NULL,
        expires_at timestamp with time zone,
        revoked_at timestamp with time zone,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT user_mcp_tokens_expires_in_days_check CHECK ((expires_in_days = ANY
            (ARRAY[30, 90]))),
        CONSTRAINT user_mcp_tokens_rpm_limit_check CHECK (((rpm_limit >= 1) AND (rpm_limit
            <= 600))),
        CONSTRAINT user_mcp_tokens_target_kind_check CHECK ((target_kind IN ('SPACE',
            'AGENT')))
    );
    """,
    """
    CREATE TABLE public.user_onboarding_states (
        id uuid NOT NULL,
        user_email character varying(255) NOT NULL,
        user_id uuid,
        invited_by_user_id uuid,
        org_unit_id uuid NOT NULL,
        human_profile_archetype character varying(64) NOT NULL,
        assigned_role character varying(64) NOT NULL,
        workspace_ids_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        init_user_completed boolean DEFAULT false NOT NULL,
        linked_connectors_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.user_passthrough_credentials (
        id uuid NOT NULL,
        user_id uuid NOT NULL,
        connector_scheme character varying(32) NOT NULL,
        target_host character varying(255) NOT NULL,
        ciphertext_b64 text NOT NULL,
        nonce_b64 text NOT NULL,
        key_version integer DEFAULT 1 NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.user_preferences (
        user_id character varying(128) NOT NULL,
        theme character varying(16) DEFAULT 'light'::character varying NOT NULL,
        locale character varying(8) DEFAULT 'fr'::character varying NOT NULL,
        default_assistant_hat character varying(64) DEFAULT 'ANALYST_PM_PO'::character
            varying NOT NULL,
        assistant_tone character varying(32) DEFAULT 'balanced'::character varying NOT NULL,
        personal_instructions text DEFAULT ''::text NOT NULL,
        auto_open_help boolean DEFAULT true NOT NULL,
        notifications_enabled boolean DEFAULT true NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT user_preferences_assistant_tone_check CHECK ((assistant_tone IN
            ('balanced', 'concise', 'detailed'))),
        CONSTRAINT user_preferences_locale_check CHECK ((locale IN ('fr', 'en'))),
        CONSTRAINT user_preferences_theme_check CHECK ((theme IN ('light', 'dark',
            'system')))
    );
    """,
)
