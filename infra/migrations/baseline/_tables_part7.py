"""Baseline PostgreSQL table definitions (part 7/7)."""

from __future__ import annotations

TABLE_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE public.workspace_dna_mechanisms (
        id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        rule_id character varying(128) NOT NULL,
        directive_title character varying(255) NOT NULL,
        norm_title character varying(255) NOT NULL,
        script_name character varying(255) NOT NULL,
        starlark_code text NOT NULL,
        sha256 character varying(128) NOT NULL,
        passing_test_payload_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        failing_test_payload_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        explanation_fr text NOT NULL,
        self_corrected boolean DEFAULT false NOT NULL,
        compile_elapsed_ms double precision DEFAULT 0.0 NOT NULL,
        verified_badge_fr character varying(255) NOT NULL,
        causal_breadcrumb text NOT NULL,
        signed_and_active boolean DEFAULT true NOT NULL,
        signed_by_user_id uuid,
        signed_at timestamp with time zone,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.workspace_exception_waivers (
        waiver_id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        source_uri character varying(512) NOT NULL,
        source_sha256 character varying(64) NOT NULL,
        conflict_rule_id character varying(128) NOT NULL,
        norm_level character varying(32) DEFAULT '3_WORKSPACE'::character varying NOT NULL,
        dna_chain_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        approved_by_user_id uuid NOT NULL,
        approved_by_role character varying(64) NOT NULL,
        reason text NOT NULL,
        status character varying(32) DEFAULT 'ACTIVE'::character varying NOT NULL,
        expires_at timestamp with time zone NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT workspace_exception_waivers_norm_level_check CHECK ((norm_level IN
            ('1_ENTERPRISE', '2_DOMAIN', '3_TEAM', '3_WORKSPACE'))),
        CONSTRAINT workspace_exception_waivers_status_check CHECK ((status IN ('ACTIVE',
            'INVALIDATED_SHA_DRIFT', 'EXPIRED', 'REVOKED')))
    );
    """,
    """
    CREATE TABLE public.workspace_invitations (
        id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        email character varying(255) NOT NULL,
        assigned_role character varying(64) NOT NULL,
        assigned_archetype character varying(64) NOT NULL,
        token_sha256 character varying(64) NOT NULL,
        expires_at timestamp with time zone NOT NULL,
        accepted_at timestamp with time zone,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT chk_workspace_invitations_assigned_role CHECK ((assigned_role IN
            ('PLATFORM_ADMIN', 'SECOPS', 'BU_LEAD', 'BU_DIRECTOR', 'TEAM_LEAD',
            'ONTOLOGY_LEAD', 'CONTRIBUTOR', 'GATE_REVIEWER', 'ONTOLOGY_STEWARD_L3',
            'OBSERVER')))
    );
    """,
    """
    CREATE TABLE public.workspace_llm_tier_mappings (
        id uuid NOT NULL,
        scope_level character varying(32) DEFAULT 'WORKSPACE'::character varying NOT NULL,
        scope_id uuid NOT NULL,
        inference_tier character varying(32) NOT NULL,
        effort character varying(32) DEFAULT 'default'::character varying NOT NULL,
        provider_slug character varying(64) NOT NULL,
        model_family character varying(64) NOT NULL,
        model_name character varying(128) NOT NULL,
        secret_ref uuid,
        inference_params_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        max_tokens_budget integer DEFAULT 8192 NOT NULL,
        max_cost_usd numeric(12,6) DEFAULT 10.000000 NOT NULL,
        fallback_order integer DEFAULT 1 NOT NULL,
        is_active boolean DEFAULT true NOT NULL,
        draining boolean DEFAULT false NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        display_name character varying(160) DEFAULT ''::character varying NOT NULL,
        fallback_model_name character varying(128),
        endpoint_uri text DEFAULT ''::text NOT NULL,
        auth_mode character varying(32) DEFAULT 'api_key'::character varying NOT NULL,
        protocol_mode character varying(32) DEFAULT 'openai_compatible'::character varying
            NOT NULL,
        env_var_name character varying(128),
        encrypted_api_key text,
        secret_fingerprint character varying(64),
        secret_masked_hint character varying(32),
        secret_updated_at timestamp with time zone,
        secret_updated_by character varying(128),
        health_status character varying(32) DEFAULT 'UNTESTED'::character varying NOT NULL,
        last_tested_at timestamp with time zone,
        last_latency_ms integer,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        usage character varying(32) DEFAULT 'chat'::character varying NOT NULL,
        supports_tools boolean DEFAULT false NOT NULL,
        supports_tools_override boolean,
        CONSTRAINT workspace_llm_tier_mappings_auth_mode_check CHECK ((auth_mode IN
            ('api_key', 'env_var', 'none_local'))),
        CONSTRAINT workspace_llm_tier_mappings_effort_check CHECK ((effort IN ('default',
            'fast', 'balanced', 'deep'))),
        CONSTRAINT workspace_llm_tier_mappings_fallback_order_check CHECK ((fallback_order
            >= 1)),
        CONSTRAINT workspace_llm_tier_mappings_health_status_check CHECK ((health_status IN
            ('OPERATIONAL', 'DEGRADED', 'ERROR', 'UNTESTED'))),
        CONSTRAINT workspace_llm_tier_mappings_inference_tier_check CHECK ((inference_tier
            IN ('simple', 'medium', 'complex', 'auto'))),
        CONSTRAINT workspace_llm_tier_mappings_max_cost_usd_check CHECK ((max_cost_usd >=
            (0)::numeric)),
        CONSTRAINT workspace_llm_tier_mappings_max_tokens_budget_check CHECK
            ((max_tokens_budget > 0)),
        CONSTRAINT workspace_llm_tier_mappings_protocol_mode_check CHECK ((protocol_mode IN
            ('openai_compatible', 'gemini_native', 'anthropic_messages'))),
        CONSTRAINT workspace_llm_tier_mappings_scope_level_check CHECK ((scope_level IN
            ('GLOBAL', 'BU', 'TEAM', 'WORKSPACE'))),
        CONSTRAINT workspace_llm_tier_mappings_usage_check CHECK ((usage IN ('chat',
            'embedding')))
    );
    """,
    """
    CREATE TABLE public.workspace_memberships (
        id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        user_id uuid,
        invited_org_unit_id uuid,
        role character varying(64) NOT NULL,
        access_mode character varying(64) NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT chk_workspace_memberships_role CHECK ((role IN ('PLATFORM_ADMIN',
            'SECOPS', 'BU_LEAD', 'BU_DIRECTOR', 'TEAM_LEAD', 'ONTOLOGY_LEAD', 'CONTRIBUTOR',
            'GATE_REVIEWER', 'ONTOLOGY_STEWARD_L3', 'OBSERVER'))),
        CONSTRAINT workspace_memberships_access_mode_check CHECK ((access_mode IN
            ('CONTRIBUTOR_ACTION_REQUIRED', 'READ_ONLY_OBSERVER'))),
        CONSTRAINT workspace_memberships_check CHECK ((num_nonnulls(user_id,
            invited_org_unit_id) = 1))
    );
    """,
    """
    CREATE TABLE public.workspace_pack_activations (
        id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        pack_bundle_id uuid NOT NULL,
        pack_slug text NOT NULL,
        priority_order integer,
        is_active boolean DEFAULT true NOT NULL,
        activated_by text NOT NULL,
        activated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT chk_workspace_pack_activation_active_priority CHECK (((is_active AND
            (priority_order IS NOT NULL)) OR ((NOT is_active) AND (priority_order IS
            NULL)))),
        CONSTRAINT workspace_pack_activations_priority_order_check CHECK (((priority_order
            IS NULL) OR (priority_order >= 1)))
    );
    """,
    """
    CREATE TABLE public.workspace_pack_slot_bindings (
        id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        pack_bundle_id uuid NOT NULL,
        pack_slug text NOT NULL,
        slot_key text NOT NULL,
        target_kind text DEFAULT 'UNBOUND'::text NOT NULL,
        target_id text,
        bound_datasource_id uuid,
        bound_connector_id uuid,
        connector_scheme text,
        bound_by text NOT NULL,
        bound_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT workspace_pack_slot_bindings_target_kind_check CHECK ((target_kind = ANY
            (ARRAY['UNBOUND'::text, 'WORKSPACE_DATASOURCE'::text,
            'ENTERPRISE_CONNECTOR'::text, 'INTERNAL'::text])))
    );
    """,
    """
    CREATE TABLE public.workspaces (
        id uuid NOT NULL,
        slug character varying(128) NOT NULL,
        name character varying(255) NOT NULL,
        owner_org_unit_id uuid NOT NULL,
        visibility_mode character varying(32) DEFAULT 'STANDARD'::character varying NOT
            NULL,
        settings_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        finops_cost_usd numeric(12,4) DEFAULT 0.0000 NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT workspaces_visibility_mode_check CHECK ((visibility_mode IN ('STANDARD',
            'CONFIDENTIAL_RESTRICTED')))
    );
    """,
)
