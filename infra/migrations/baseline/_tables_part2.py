"""Baseline PostgreSQL table definitions (part 2/7)."""

from __future__ import annotations

TABLE_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE public.code_graph_edges (
        id uuid NOT NULL,
        edge_key character varying(128) NOT NULL,
        workspace_id uuid NOT NULL,
        source_repo_uri text NOT NULL,
        source_symbol character varying(255) NOT NULL,
        target_repo_uri text NOT NULL,
        target_symbol character varying(255) NOT NULL,
        edge_type character varying(32) NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT code_graph_edges_edge_type_check CHECK ((edge_type IN ('DEFINES',
            'CALLS', 'IMPORTS', 'IMPLEMENTS_CONCEPT', 'TESTED_BY')))
    );
    """,
    """
    CREATE TABLE public.connector_schemes (
        id uuid NOT NULL,
        scheme character varying(32) NOT NULL,
        display_name character varying(128) NOT NULL,
        pack_name character varying(128) DEFAULT 'orcia-core'::character varying NOT NULL,
        is_active boolean DEFAULT true NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.datasource_webhook_deliveries (
        id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        datasource_id uuid NOT NULL,
        delivery_key character varying(128) NOT NULL,
        provider_event character varying(64) NOT NULL,
        remote_fingerprint_sha256 character varying(64) CONSTRAINT
            datasource_webhook_deliverie_remote_fingerprint_sha256_not_null NOT NULL,
        reconcile_outcome character varying(32) NOT NULL,
        received_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.declarative_pack_bundles (
        id uuid NOT NULL,
        pack_id character varying(128) NOT NULL,
        slug character varying(128) NOT NULL,
        name character varying(255) NOT NULL,
        version character varying(64) NOT NULL,
        rbac_namespace character varying(64) NOT NULL,
        bundle_sha256 character(64) NOT NULL,
        manifest_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        loaded_at timestamp with time zone DEFAULT now() NOT NULL,
        bundle_kind text DEFAULT 'SYSTEM'::text NOT NULL,
        scope_type text DEFAULT 'GLOBAL'::text NOT NULL,
        scope_id text DEFAULT 'global'::text NOT NULL,
        archive_sha256 character(64) NOT NULL,
        cas_object_key text,
        manifest_yaml text,
        status text DEFAULT 'PUBLISHED'::text NOT NULL,
        source_origin text DEFAULT 'LOCAL_SYSTEM'::text NOT NULL,
        declared_slots_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        author text,
        description text,
        published_at timestamp with time zone,
        created_by_user_id uuid,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT ck_declarative_pack_bundles_bundle_kind CHECK ((bundle_kind = ANY
            (ARRAY['SYSTEM'::text, 'ORG'::text, 'IMPORTED'::text, 'CUSTOM'::text]))),
        CONSTRAINT ck_declarative_pack_bundles_scope_type CHECK ((scope_type = ANY
            (ARRAY['GLOBAL'::text, 'BU'::text, 'TEAM'::text, 'WORKSPACE'::text]))),
        CONSTRAINT ck_declarative_pack_bundles_source_origin CHECK ((source_origin = ANY
            (ARRAY['LOCAL_SYSTEM'::text, 'APM_ZIP'::text, 'APM_GIT'::text,
            'ORCIA_COMPOSER'::text]))),
        CONSTRAINT ck_declarative_pack_bundles_status CHECK ((status = ANY
            (ARRAY['DRAFT'::text, 'PUBLISHED'::text, 'DEPRECATED'::text])))
    );
    """,
    """
    CREATE TABLE public.domain_events_outbox (
        event_id uuid NOT NULL,
        event_type character varying(96) NOT NULL,
        aggregate_type character varying(96) NOT NULL,
        aggregate_id character varying(128) NOT NULL,
        run_id uuid,
        workspace_id uuid,
        payload_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        trace_id character varying(64) NOT NULL,
        status character varying(32) DEFAULT 'PENDING'::character varying NOT NULL,
        attempts integer DEFAULT 0 NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        published_at timestamp with time zone,
        locked_at timestamp with time zone,
        lease_until timestamp with time zone,
        next_attempt_at timestamp with time zone DEFAULT now() NOT NULL,
        last_error text,
        CONSTRAINT domain_events_outbox_attempts_check CHECK ((attempts >= 0)),
        CONSTRAINT domain_events_outbox_event_type_check CHECK ((event_type IN
            ('StepCompleted', 'ArtifactProduced', 'GateEvaluated', 'RunTerminated',
            'HumanArbitrationRequested', 'PermissionGranted', 'PermissionRevoked',
            'AccessRequested', 'SettingsChanged', 'DatasourceSyncRequested',
            'DatasourceFreshnessEvaluated', 'EmbeddingReindexStarted',
            'EmbeddingReindexCompleted', 'EmbeddingReindexFailed', 'AdminConnectionTested',
            'BudgetCircuitTripped', 'BudgetOverrideApproved', 'RemoteUsageAnomalyCapped',
            'ConnectorCircuitTripped', 'AutonomousContractSigned',
            'AutonomousContractRevoked', 'AutonomousEscalated', 'TriggerFired',
            'SelfTriggerBlocked', 'TriggerCircuitOpened', 'WorkflowPublished',
            'PostHocSampleSelected', 'KillSwitchActivated', 'AutonomousArtifactRolledBack',
            'ADMIN_CONNECTION_TEST', 'AssistantTurnStarted', 'AssistantTurnCompleted',
            'AssistantTurnStopped', 'AssistantTurnFailed'))),
        CONSTRAINT domain_events_outbox_status_check CHECK ((status IN ('PENDING',
            'PROCESSING', 'PUBLISHED', 'FAILED', 'DEAD_LETTER')))
    );
    """,
    """
    CREATE TABLE public.enterprise_connectors (
        id uuid NOT NULL,
        connector_kind character varying(32) NOT NULL,
        name character varying(160) NOT NULL,
        base_url character varying(512) NOT NULL,
        auth_mode character varying(32) NOT NULL,
        encrypted_admin_secret text,
        admin_secret_fingerprint character varying(32),
        admin_secret_updated_at timestamp with time zone,
        enabled boolean DEFAULT true NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        webhook_secret_encrypted text,
        webhook_secret_fingerprint character varying(32),
        encrypted_ssh_private_key text,
        ssh_public_key text,
        ssh_key_fingerprint character varying(64),
        ssh_key_updated_at timestamp with time zone,
        CONSTRAINT enterprise_connectors_auth_mode_check CHECK ((auth_mode IN
            ('OAUTH2_PASSTHROUGH', 'PERSONAL_ACCESS_TOKEN', 'OIDC_FEDERATION',
            'SERVICE_SECRET', 'SSH_DEPLOY_KEY'))),
        CONSTRAINT enterprise_connectors_connector_kind_check CHECK ((connector_kind IN
            ('GITHUB', 'GITLAB', 'JIRA', 'CONFLUENCE', 'OIDC_SSO', 'S3_OBJECT_STORE',
            'SMTP_MAIL')))
    );
    """,
    """
    CREATE TABLE public.finops_budget_overrides (
        id uuid NOT NULL,
        run_id uuid NOT NULL,
        requested_by uuid NOT NULL,
        approved_by uuid NOT NULL,
        override_amount_usd numeric(12,6) NOT NULL,
        reason text NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT finops_budget_overrides_override_amount_usd_check CHECK
            ((override_amount_usd > (0)::numeric))
    );
    """,
    """
    CREATE TABLE public.finops_connector_quotas (
        id uuid NOT NULL,
        connector_key character varying(128) NOT NULL,
        display_name character varying(160) DEFAULT ''::character varying NOT NULL,
        service_kind character varying(32) DEFAULT 'MCP_SERVER'::character varying NOT NULL,
        scope_type character varying(32) DEFAULT 'GLOBAL'::character varying NOT NULL,
        scope_id uuid,
        valuation_mode character varying(32) DEFAULT 'NATIVE_TELEMETRY'::character varying
            NOT NULL,
        max_reported_cost_per_call_eur numeric(12,6) DEFAULT 5.000000 NOT NULL,
        fixed_cost_per_call_eur numeric(12,6) DEFAULT 0.000000 NOT NULL,
        unit_tariff_eur numeric(12,6) DEFAULT 0.000000 NOT NULL,
        default_unit_name character varying(64),
        max_daily_calls integer,
        max_monthly_cost_eur numeric(12,6),
        daily_calls_count integer DEFAULT 0 NOT NULL,
        daily_calls_window_date date DEFAULT CURRENT_DATE NOT NULL,
        monthly_cost_usd numeric(12,6) DEFAULT 0.000000 NOT NULL,
        total_remote_tokens bigint DEFAULT 0 NOT NULL,
        total_business_units numeric(18,6) DEFAULT 0.000000 NOT NULL,
        circuit_state character varying(32) DEFAULT 'CLOSED'::character varying NOT NULL,
        anomaly_count integer DEFAULT 0 NOT NULL,
        consecutive_anomalies integer DEFAULT 0 NOT NULL,
        last_latency_ms integer DEFAULT 0 NOT NULL,
        last_tripped_reason text,
        last_tripped_at timestamp with time zone,
        last_invoked_at timestamp with time zone,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT finops_connector_quotas_anomaly_count_check CHECK ((anomaly_count >= 0)),
        CONSTRAINT finops_connector_quotas_circuit_state_check CHECK ((circuit_state IN
            ('CLOSED', 'CIRCUIT_OPEN', 'HALF_OPEN'))),
        CONSTRAINT finops_connector_quotas_consecutive_anomalies_check CHECK
            ((consecutive_anomalies >= 0)),
        CONSTRAINT finops_connector_quotas_daily_calls_count_check CHECK ((daily_calls_count
            >= 0)),
        CONSTRAINT finops_connector_quotas_fixed_cost_per_call_eur_check CHECK
            ((fixed_cost_per_call_eur >= (0)::numeric)),
        CONSTRAINT finops_connector_quotas_last_latency_ms_check CHECK ((last_latency_ms >=
            0)),
        CONSTRAINT finops_connector_quotas_max_daily_calls_check CHECK (((max_daily_calls IS
            NULL) OR (max_daily_calls >= 0))),
        CONSTRAINT finops_connector_quotas_max_monthly_cost_eur_check CHECK
            (((max_monthly_cost_eur IS NULL) OR (max_monthly_cost_eur >= (0)::numeric))),
        CONSTRAINT finops_connector_quotas_max_reported_cost_per_call_eur_check CHECK
            ((max_reported_cost_per_call_eur >= (0)::numeric)),
        CONSTRAINT finops_connector_quotas_monthly_cost_usd_check CHECK ((monthly_cost_usd
            >= (0)::numeric)),
        CONSTRAINT finops_connector_quotas_scope_type_check CHECK ((scope_type IN ('GLOBAL',
            'BU', 'TEAM', 'WORKSPACE'))),
        CONSTRAINT finops_connector_quotas_total_business_units_check CHECK
            ((total_business_units >= (0)::numeric)),
        CONSTRAINT finops_connector_quotas_total_remote_tokens_check CHECK
            ((total_remote_tokens >= 0)),
        CONSTRAINT finops_connector_quotas_unit_tariff_eur_check CHECK ((unit_tariff_eur >=
            (0)::numeric)),
        CONSTRAINT finops_connector_quotas_valuation_mode_check CHECK ((valuation_mode IN
            ('NATIVE_TELEMETRY', 'FIXED_SCALE', 'VOLUMETRIC_ONLY')))
    );
    """,
    """
    CREATE TABLE public.finops_scope_budgets (
        id uuid NOT NULL,
        scope_type character varying(32) NOT NULL,
        scope_id uuid,
        monthly_budget_usd numeric(12,6) NOT NULL,
        warning_threshold_pct integer DEFAULT 80 NOT NULL,
        hard_stop_pct integer DEFAULT 100 NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT finops_scope_budgets_check CHECK (((hard_stop_pct >=
            warning_threshold_pct) AND (hard_stop_pct <= 200))),
        CONSTRAINT finops_scope_budgets_monthly_budget_usd_check CHECK ((monthly_budget_usd
            >= (0)::numeric)),
        CONSTRAINT finops_scope_budgets_scope_type_check CHECK ((scope_type IN ('GLOBAL',
            'BU', 'TEAM', 'WORKSPACE'))),
        CONSTRAINT finops_scope_budgets_warning_threshold_pct_check CHECK
            (((warning_threshold_pct >= 1) AND (warning_threshold_pct <= 100)))
    );
    """,
    """
    CREATE TABLE public.finops_workflow_baselines (
        id uuid NOT NULL,
        workflow_definition_id uuid NOT NULL,
        scope_id uuid,
        manual_time_minutes integer NOT NULL,
        manual_cost_usd numeric(12,6) NOT NULL,
        target_ttm_reduction_pct integer DEFAULT 25 NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT finops_workflow_baselines_manual_cost_usd_check CHECK ((manual_cost_usd
            >= (0)::numeric)),
        CONSTRAINT finops_workflow_baselines_manual_time_minutes_check CHECK
            ((manual_time_minutes >= 0)),
        CONSTRAINT finops_workflow_baselines_target_ttm_reduction_pct_check CHECK
            (((target_ttm_reduction_pct >= 0) AND (target_ttm_reduction_pct <= 100)))
    );
    """,
    """
    CREATE TABLE public.gate_evaluations (
        id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        run_id uuid NOT NULL,
        step_execution_id uuid NOT NULL,
        step_key character varying(128) NOT NULL,
        gate_type character varying(32) NOT NULL,
        sandbox_tier character varying(32) DEFAULT 'TIER_1_WASM'::character varying NOT
            NULL,
        status character varying(32) NOT NULL,
        score double precision DEFAULT 1.0 NOT NULL,
        schema_validation_passed boolean DEFAULT true NOT NULL,
        ontology_axioms_passed boolean DEFAULT true NOT NULL,
        pattern_drift_passed boolean DEFAULT true NOT NULL,
        pattern_drift_findings_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        lens_findings_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        briefing_4blocks_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        evaluator_model_id character varying(128),
        duration_ms integer DEFAULT 0 NOT NULL,
        review_duration_ms integer DEFAULT 0 NOT NULL,
        fast_approval_warning boolean DEFAULT false NOT NULL,
        outbox_event_id uuid,
        evaluated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT gate_evaluations_duration_ms_check CHECK ((duration_ms >= 0)),
        CONSTRAINT gate_evaluations_gate_type_check CHECK ((gate_type IN ('DETERMINISTIC',
            'AGENTIC', 'HUMAN'))),
        CONSTRAINT gate_evaluations_review_duration_ms_check CHECK ((review_duration_ms >=
            0)),
        CONSTRAINT gate_evaluations_sandbox_tier_check CHECK ((sandbox_tier IN
            ('TIER_1_WASM', 'TIER_2_CONTAINER', 'NONE'))),
        CONSTRAINT gate_evaluations_score_check CHECK (((score >= (0.0)::double precision)
            AND (score <= (1.0)::double precision))),
        CONSTRAINT gate_evaluations_status_check CHECK ((status IN ('PASS', 'FAIL', 'ERROR',
            'PENDING_HUMAN_REVIEW')))
    );
    """,
)
