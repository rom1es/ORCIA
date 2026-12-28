"""Baseline PostgreSQL table definitions (part 6/7)."""

from __future__ import annotations

TABLE_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE public.user_transverse_groups (
        user_id uuid NOT NULL,
        group_id uuid NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.users (
        id uuid NOT NULL,
        email character varying(255) NOT NULL,
        display_name character varying(255) NOT NULL,
        auth_mode character varying(16) NOT NULL,
        oidc_subject character varying(255),
        password_hash_argon2id text,
        totp_secret_encrypted text,
        totp_enabled boolean DEFAULT false NOT NULL,
        human_profile_archetype character varying(64) NOT NULL,
        platform_role character varying(64) NOT NULL,
        primary_org_unit_id uuid NOT NULL,
        is_active boolean DEFAULT true NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        must_change_password boolean DEFAULT false NOT NULL,
        password_changed_at timestamp with time zone,
        CONSTRAINT chk_users_platform_role CHECK ((platform_role IN ('PLATFORM_ADMIN',
            'SECOPS', 'BU_LEAD', 'BU_DIRECTOR', 'TEAM_LEAD', 'ONTOLOGY_LEAD', 'CONTRIBUTOR',
            'GATE_REVIEWER', 'ONTOLOGY_STEWARD_L3', 'OBSERVER'))),
        CONSTRAINT users_auth_mode_check CHECK ((auth_mode IN ('OIDC', 'LOCAL', 'HYBRID')))
    );
    """,
    """
    CREATE TABLE public.vsm_definitions_v2 (
        id uuid NOT NULL,
        vsm_id character varying(128) NOT NULL,
        slug character varying(128) NOT NULL,
        pack_id character varying(128) NOT NULL,
        title character varying(255) NOT NULL,
        spec_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        pack_bundle_id uuid
    );
    """,
    """
    CREATE TABLE public.wizard_sessions (
        id uuid NOT NULL,
        wizard_type character varying(64) NOT NULL,
        user_id uuid NOT NULL,
        scope_id uuid NOT NULL,
        current_step_index integer DEFAULT 1 NOT NULL,
        state_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        dbos_workflow_id character varying(255) NOT NULL,
        status character varying(32) DEFAULT 'IN_PROGRESS'::character varying NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT wizard_sessions_current_step_index_check CHECK (((current_step_index >=
            1) AND (current_step_index <= 5))),
        CONSTRAINT wizard_sessions_status_check CHECK ((status IN ('IN_PROGRESS',
            'COMPLETED', 'ABANDONED'))),
        CONSTRAINT wizard_sessions_wizard_type_check CHECK ((wizard_type IN
            ('sdlc_tech_lead', 'ops_manager', 'secops_admin')))
    );
    """,
    """
    CREATE TABLE public.workflow_definitions (
        id uuid NOT NULL,
        workspace_id uuid,
        uri text NOT NULL,
        version character varying(64) NOT NULL,
        source_format character varying(32) DEFAULT 'ORCIA'::character varying NOT NULL,
        steps_schema_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        adaptive_gate_policy character varying(32) DEFAULT 'STANDARD'::character varying NOT
            NULL,
        sha256 character varying(64) NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        criticality character varying(32) DEFAULT 'STANDARD'::character varying NOT NULL,
        execution_regime character varying(32) DEFAULT 'INTERACTIVE_COACHING'::character
            varying NOT NULL,
        tie_break_policy character varying(48) DEFAULT 'PAUSE_AND_ESCALATE'::character
            varying NOT NULL,
        workflow_mode character varying(32) DEFAULT 'standard'::character varying NOT NULL,
        CONSTRAINT ck_workflow_definitions_adaptive_gate_policy CHECK ((adaptive_gate_policy
            IN ('STRICT', 'STANDARD', 'FAST_TRACK', 'RISK_OR_EXCEPTION_BASED',
            'SAMPLING_20_PCT', 'STRENGTHEN_ANCHORS'))),
        CONSTRAINT workflow_definitions_criticality_check CHECK ((criticality IN
            ('LOW_NON_CRITICAL', 'STANDARD', 'HIGH_CRITICAL'))),
        CONSTRAINT workflow_definitions_execution_regime_check CHECK ((execution_regime IN
            ('INTERACTIVE_COACHING', 'BACKGROUND_FAST_PATH', 'AUTONOMOUS_CONTRACT'))),
        CONSTRAINT workflow_definitions_source_format_check CHECK ((source_format IN
            ('ORCIA', 'BMAD_PACK'))),
        CONSTRAINT workflow_definitions_tie_break_policy_check CHECK ((tie_break_policy IN
            ('ONTOLOGY_AXIOM_FIRST', 'DEFER_AND_CONTINUE_WITH_ASSUMPTION',
            'PAUSE_AND_ESCALATE'))),
        CONSTRAINT workflow_definitions_workflow_mode_check CHECK ((workflow_mode IN
            ('standard', 'brownfield_bootstrap')))
    );
    """,
    """
    CREATE TABLE public.workflow_definitions_v2 (
        id uuid NOT NULL,
        workflow_id character varying(128) NOT NULL,
        slug character varying(128) NOT NULL,
        version character varying(64) NOT NULL,
        status character varying(32) DEFAULT 'draft'::character varying NOT NULL,
        pack_id character varying(128) NOT NULL,
        execution_mode character varying(32) DEFAULT 'native_orcia'::character varying NOT
            NULL,
        spec_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        pack_bundle_id uuid
    );
    """,
    """
    CREATE TABLE public.workflow_runs (
        id uuid NOT NULL,
        run_key character varying(128) NOT NULL,
        workspace_id uuid NOT NULL,
        workflow_def_id uuid NOT NULL,
        parent_run_id uuid,
        parent_step_execution_id uuid,
        root_run_id uuid NOT NULL,
        nesting_depth integer DEFAULT 0 NOT NULL,
        execution_regime character varying(32) DEFAULT 'INTERACTIVE_COACHING'::character
            varying NOT NULL,
        criticality character varying(32) DEFAULT 'STANDARD'::character varying NOT NULL,
        trigger_id uuid,
        trigger_idempotency_key character varying(255),
        status character varying(48) DEFAULT 'INITIALIZED'::character varying NOT NULL,
        initiated_by_user_id uuid,
        execution_identity_mode character varying(32) DEFAULT 'passthrough'::character
            varying NOT NULL,
        budget_max_usd numeric(12,6) DEFAULT 10.000000 NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT ck_workflow_runs_status CHECK ((status IN ('INITIALIZED', 'RUNNING',
            'WAITING_FOR_HUMAN_ARBITRATION', 'WAITING_FOR_HUMAN_GATE',
            'PAUSED_CIRCUIT_BREAKER', 'PAUSED_BUDGET_EXCEEDED', 'PAUSED_MAX_RETRIES',
            'PAUSED_AUTONOMOUS_ESCALATION', 'COMMITTED_AUTONOMOUS', 'KILL_SWITCH_STOPPED',
            'COMPLETED', 'FAILED', 'ROLLED_BACK'))),
        CONSTRAINT workflow_runs_budget_max_usd_check CHECK ((budget_max_usd >=
            (0)::numeric)),
        CONSTRAINT workflow_runs_criticality_check CHECK ((criticality IN
            ('LOW_NON_CRITICAL', 'STANDARD', 'HIGH_CRITICAL'))),
        CONSTRAINT workflow_runs_execution_identity_mode_check CHECK
            ((execution_identity_mode IN ('passthrough', 'service_principal'))),
        CONSTRAINT workflow_runs_execution_regime_check CHECK ((execution_regime IN
            ('INTERACTIVE_COACHING', 'BACKGROUND_FAST_PATH', 'AUTONOMOUS_CONTRACT'))),
        CONSTRAINT workflow_runs_nesting_depth_check CHECK (((nesting_depth >= 0) AND
            (nesting_depth <= 3)))
    );
    """,
    """
    CREATE TABLE public.workflow_triggers (
        id uuid NOT NULL,
        trigger_key character varying(128) NOT NULL,
        workspace_id uuid NOT NULL,
        workflow_def_id uuid NOT NULL,
        trigger_type character varying(32) NOT NULL,
        cron_expr character varying(128),
        webhook_secret_vault_ref character varying(255),
        event_filter_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        cooldown_window_seconds integer DEFAULT 300 NOT NULL,
        service_principal_id character varying(128),
        max_runs_per_hour integer DEFAULT 10 NOT NULL,
        max_daily_cost_usd numeric(12,6) DEFAULT 25.000000 NOT NULL,
        max_consecutive_failures integer DEFAULT 3 NOT NULL,
        post_hoc_sampling_rate numeric(5,4) DEFAULT 0.1000 NOT NULL,
        contract_signature_id uuid,
        status character varying(32) DEFAULT 'ACTIVE'::character varying NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        workflow_id character varying(160) DEFAULT ''::character varying NOT NULL,
        contract_id uuid,
        auto_help_on_publish boolean DEFAULT false NOT NULL,
        consecutive_failures integer DEFAULT 0 NOT NULL,
        last_fired_at timestamp with time zone,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        webhook_secret_encrypted text,
        webhook_secret_fingerprint character varying(80),
        webhook_secret_masked_hint character varying(64),
        webhook_secret_updated_at timestamp with time zone,
        webhook_secret_updated_by character varying(160),
        log_sink_service character varying(128),
        log_sink_query_text character varying(255),
        outbox_event_filter character varying(128),
        CONSTRAINT ck_workflow_triggers_type CHECK ((trigger_type IN ('WEBHOOK',
            'LOG_SINK_ALERT', 'CRON', 'OUTBOX_EVENT', 'MANUAL_AUTONOMOUS'))),
        CONSTRAINT workflow_triggers_consecutive_failures_check CHECK ((consecutive_failures
            >= 0)),
        CONSTRAINT workflow_triggers_cooldown_window_seconds_check CHECK
            ((cooldown_window_seconds >= 0)),
        CONSTRAINT workflow_triggers_max_consecutive_failures_check CHECK
            ((max_consecutive_failures > 0)),
        CONSTRAINT workflow_triggers_max_daily_cost_usd_check CHECK ((max_daily_cost_usd >=
            (0)::numeric)),
        CONSTRAINT workflow_triggers_max_runs_per_hour_check CHECK ((max_runs_per_hour >
            0)),
        CONSTRAINT workflow_triggers_post_hoc_sampling_rate_check CHECK
            (((post_hoc_sampling_rate >= (0)::numeric) AND (post_hoc_sampling_rate <=
            (1)::numeric))),
        CONSTRAINT workflow_triggers_status_check CHECK ((status IN ('ACTIVE', 'PAUSED',
            'CIRCUIT_OPEN')))
    );
    """,
    """
    CREATE TABLE public.workflow_v2_runs (
        id uuid NOT NULL,
        run_id character varying(128) NOT NULL,
        workspace_id uuid,
        workflow_id character varying(128) NOT NULL,
        workflow_slug character varying(128) NOT NULL,
        workflow_title character varying(255) DEFAULT ''::character varying NOT NULL,
        actor_slug character varying(128) DEFAULT ''::character varying NOT NULL,
        status character varying(48) DEFAULT 'RUNNING'::character varying NOT NULL,
        reflexive_execution_id character varying(128),
        state_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.workspace_customization_overrides (
        id uuid NOT NULL,
        override_key character varying(128) NOT NULL,
        org_unit_id uuid,
        workspace_id uuid,
        user_id uuid,
        target_uri text NOT NULL,
        override_layer character varying(32) NOT NULL,
        override_manifest_jsonb jsonb DEFAULT '{}'::jsonb CONSTRAINT
            workspace_customization_overri_override_manifest_jsonb_not_null NOT NULL,
        sha256 character varying(64) NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT workspace_customization_overrides_override_layer_check CHECK
            ((override_layer IN ('TEAM', 'WORKSPACE', 'USER')))
    );
    """,
    """
    CREATE TABLE public.workspace_datasources (
        id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        alias character varying(128) NOT NULL,
        scheme character varying(32) NOT NULL,
        uri text NOT NULL,
        role character varying(64) NOT NULL,
        execution_identity character varying(32) DEFAULT 'passthrough'::character varying
            NOT NULL,
        freshness_ttl_days integer DEFAULT 90 NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        connector_id uuid,
        sync_identity_mode character varying(32) DEFAULT 'SERVICE_ACCOUNT'::character
            varying NOT NULL,
        service_account_id character varying(128),
        referent_user_id character varying(128),
        source_nature character varying(32) DEFAULT 'DOCUMENT_KB'::character varying NOT
            NULL,
        sync_mode character varying(32) DEFAULT 'POLLING_24H'::character varying NOT NULL,
        target_scope character varying(255),
        target_ref character varying(128),
        last_sync_at timestamp with time zone,
        last_probe_at timestamp with time zone,
        fingerprint_hash character varying(64),
        freshness_status character varying(32) DEFAULT 'PENDING_INITIAL_SYNC'::character
            varying NOT NULL,
        codegraph_enabled boolean DEFAULT false NOT NULL,
        codegraph_auth_mode character varying(32) DEFAULT 'SERVICE_ACCOUNT'::character
            varying NOT NULL,
        codegraph_owner_user_id character varying(128),
        codegraph_status character varying(40) DEFAULT 'DISABLED'::character varying NOT
            NULL,
        codegraph_last_indexed_at timestamp with time zone,
        codegraph_head_sha character varying(64),
        encrypted_ssh_private_key text,
        ssh_public_key text,
        ssh_key_fingerprint character varying(64),
        ssh_key_updated_at timestamp with time zone,
        probe_locked_until timestamp with time zone,
        CONSTRAINT workspace_datasources_codegraph_auth_mode_check CHECK
            ((codegraph_auth_mode IN ('SERVICE_ACCOUNT', 'WORKSPACE_LEAD_TOKEN'))),
        CONSTRAINT workspace_datasources_codegraph_status_check CHECK ((codegraph_status IN
            ('DISABLED', 'INDEXING', 'READY', 'PAUSED_REFERENT_RENEWAL_REQUIRED',
            'ERROR'))),
        CONSTRAINT workspace_datasources_execution_identity_check CHECK ((execution_identity
            IN ('passthrough', 'service_principal'))),
        CONSTRAINT workspace_datasources_freshness_status_check CHECK ((freshness_status IN
            ('SYNCED', 'STALE', 'SYNC_ERROR', 'PENDING_INITIAL_SYNC',
            'AWAITING_EMBEDDING_MODEL'))),
        CONSTRAINT workspace_datasources_freshness_ttl_days_check CHECK ((freshness_ttl_days
            > 0)),
        CONSTRAINT workspace_datasources_source_nature_check CHECK ((source_nature IN
            ('DOCUMENT_KB', 'WORK_TRACKER', 'SOURCE_CODE', 'RELATIONAL_SCHEMA'))),
        CONSTRAINT workspace_datasources_sync_identity_mode_check CHECK ((sync_identity_mode
            IN ('SERVICE_ACCOUNT', 'TEAM_REFERENT_USER'))),
        CONSTRAINT workspace_datasources_sync_mode_check CHECK ((sync_mode IN
            ('WEBHOOK_PUSH', 'POLLING_24H')))
    );
    """,
)
