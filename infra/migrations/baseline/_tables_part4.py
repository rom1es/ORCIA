"""Baseline PostgreSQL table definitions (part 4/7)."""

from __future__ import annotations

TABLE_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE public.ontology_promotion_proposals (
        id uuid NOT NULL,
        proposal_key character varying(128) NOT NULL,
        concept_id uuid NOT NULL,
        source_level character varying(32) NOT NULL,
        target_level character varying(32) NOT NULL,
        target_scope_id character varying(128) NOT NULL,
        proposed_by_user_id uuid,
        status character varying(32) NOT NULL,
        impact_report_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        source_concept_id uuid,
        term character varying(255) DEFAULT ''::character varying NOT NULL,
        definition text DEFAULT ''::text NOT NULL,
        source_scope_id character varying(128),
        reviewed_by_user_id character varying(128),
        review_comment text,
        reviewed_at timestamp with time zone,
        CONSTRAINT chk_ontology_promotions_source_level CHECK ((source_level IN
            ('4_RUN_EPHEMERAL', '4_WORKSPACE', '3_WORKSPACE', '3_TEAM', '2_DOMAIN'))),
        CONSTRAINT chk_ontology_promotions_target_level CHECK ((target_level IN
            ('4_WORKSPACE', '3_WORKSPACE', '3_TEAM', '2_DOMAIN', '1_ENTERPRISE'))),
        CONSTRAINT ontology_promotion_proposals_status_check CHECK ((status IN
            ('PENDING_REVIEW', 'APPROVED', 'REJECTED')))
    );
    """,
    """
    CREATE TABLE public.ontology_rejected_candidates (
        id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        canonical_term_fingerprint character varying(64) CONSTRAINT
            ontology_rejected_candidate_canonical_term_fingerprint_not_null NOT NULL,
        canonical_term character varying(255) NOT NULL,
        rejected_by_user_id uuid,
        reason text DEFAULT 'REJECTED_CANDIDATE'::text NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.ontology_relations (
        id uuid NOT NULL,
        relation_key character varying(128) NOT NULL,
        source_concept_id uuid NOT NULL,
        target_concept_id uuid NOT NULL,
        relation_type character varying(64) NOT NULL,
        cardinality character varying(32) DEFAULT '1..N'::character varying NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        pack_bundle_id uuid
    );
    """,
    """
    CREATE TABLE public.org_units (
        id uuid NOT NULL,
        slug character varying(128) NOT NULL,
        name character varying(255) NOT NULL,
        unit_type character varying(32) NOT NULL,
        parent_id uuid,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        billing_enabled boolean DEFAULT true NOT NULL,
        lead_user_id character varying(128),
        member_user_ids_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        lead_user_ids_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        ontology_lead_user_ids_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        CONSTRAINT chk_org_units_bu_no_members CHECK ((((unit_type)::text <> 'BU'::text) OR
            (member_user_ids_jsonb = '[]'::jsonb))),
        CONSTRAINT chk_org_units_lead_user_ids_is_array CHECK
            ((jsonb_typeof(lead_user_ids_jsonb) = 'array'::text)),
        CONSTRAINT chk_org_units_ontology_leads_is_array CHECK
            ((jsonb_typeof(ontology_lead_user_ids_jsonb) = 'array'::text)),
        CONSTRAINT chk_org_units_ontology_leads_only_bu CHECK ((((unit_type)::text =
            'BU'::text) OR (ontology_lead_user_ids_jsonb = '[]'::jsonb))),
        CONSTRAINT org_units_unit_type_check CHECK ((unit_type IN ('ENTERPRISE', 'BU',
            'TRIBE', 'TEAM', 'SUB_TEAM')))
    );
    """,
    """
    CREATE TABLE public.pack_dna_mechanisms (
        id uuid NOT NULL,
        pack_bundle_id uuid NOT NULL,
        mechanism_slug text NOT NULL,
        name text NOT NULL,
        starlark_source text NOT NULL,
        source_sha256 character(64) NOT NULL,
        input_schema_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        output_schema_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        passing_test_payload_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        failing_test_payload_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.pack_draft_memberships (
        id uuid NOT NULL,
        draft_bundle_id uuid NOT NULL,
        entity_type text NOT NULL,
        entity_id text NOT NULL,
        entity_slug text NOT NULL,
        catalog_item_id uuid,
        workflow_v2_id uuid,
        vsm_v2_id uuid,
        ontology_concept_id uuid,
        ontology_relation_id uuid,
        ontology_axiom_id uuid,
        dna_mechanism_id uuid,
        policy_id uuid,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT chk_pack_draft_membership_typed_fk CHECK ((((entity_type = ANY
            (ARRAY['AGENT'::text, 'SKILL'::text, 'INSTRUCTION'::text,
            'HELP_ARTICLE'::text])) AND (catalog_item_id IS NOT NULL)) OR ((entity_type =
            'WORKFLOW_V2'::text) AND (workflow_v2_id IS NOT NULL)) OR ((entity_type =
            'VSM_V2'::text) AND (vsm_v2_id IS NOT NULL)) OR ((entity_type =
            'ONTOLOGY_CONCEPT'::text) AND (ontology_concept_id IS NOT NULL)) OR
            ((entity_type = 'ONTOLOGY_RELATION'::text) AND (ontology_relation_id IS NOT
            NULL)) OR ((entity_type = 'ONTOLOGY_AXIOM'::text) AND (ontology_axiom_id IS NOT
            NULL)) OR ((entity_type = 'DNA_MECHANISM'::text) AND (dna_mechanism_id IS NOT
            NULL)) OR ((entity_type = 'POLICY'::text) AND (policy_id IS NOT NULL)))),
        CONSTRAINT pack_draft_memberships_entity_type_check CHECK ((entity_type = ANY
            (ARRAY['AGENT'::text, 'SKILL'::text, 'INSTRUCTION'::text, 'WORKFLOW_V2'::text,
            'VSM_V2'::text, 'ONTOLOGY_CONCEPT'::text, 'ONTOLOGY_RELATION'::text,
            'ONTOLOGY_AXIOM'::text, 'DNA_MECHANISM'::text, 'POLICY'::text,
            'HELP_ARTICLE'::text])))
    );
    """,
    """
    CREATE TABLE public.permission_broker_policies (
        id uuid NOT NULL,
        policy_key character varying(128) NOT NULL,
        uri_pattern text NOT NULL,
        connector_scheme character varying(32) NOT NULL,
        required_role character varying(128) NOT NULL,
        approver_team character varying(128) NOT NULL,
        request_url_template text NOT NULL,
        sla_hours integer NOT NULL,
        procedure_markdown text DEFAULT ''::text NOT NULL,
        service_principal_allowed boolean DEFAULT false NOT NULL,
        approved_by_admin_id uuid,
        human_anchor_author_id uuid,
        human_anchor_signature text,
        freshness_ttl_days integer DEFAULT 90 NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        pack_bundle_id uuid,
        CONSTRAINT permission_broker_policies_freshness_ttl_days_check CHECK
            ((freshness_ttl_days > 0)),
        CONSTRAINT permission_broker_policies_sla_hours_check CHECK ((sla_hours > 0))
    );
    """,
    """
    CREATE TABLE public.permission_broker_tickets (
        id uuid NOT NULL,
        ticket_key character varying(128) NOT NULL,
        workspace_id uuid,
        requester_user_id uuid NOT NULL,
        policy_id uuid NOT NULL,
        step_key character varying(128) NOT NULL,
        step_number integer DEFAULT 1 NOT NULL,
        step_state character varying(64) DEFAULT 'PERMISSION_DENIED_STEP'::character varying
            NOT NULL,
        status character varying(64) DEFAULT 'WAITING_FOR_PERMISSION'::character varying NOT
            NULL,
        target_uri text NOT NULL,
        connector_scheme character varying(32) NOT NULL,
        execution_identity character varying(32) DEFAULT 'passthrough'::character varying
            NOT NULL,
        upstream_http_status integer DEFAULT 403 NOT NULL,
        required_role character varying(128) NOT NULL,
        approver_team character varying(128) NOT NULL,
        sla_hours integer NOT NULL,
        permission_broker_hint text NOT NULL,
        procedure_markdown text DEFAULT ''::text NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        request_url text NOT NULL,
        CONSTRAINT permission_broker_tickets_execution_identity_check CHECK
            ((execution_identity IN ('passthrough', 'service_principal'))),
        CONSTRAINT permission_broker_tickets_sla_hours_check CHECK ((sla_hours > 0)),
        CONSTRAINT permission_broker_tickets_status_check CHECK ((status IN
            ('WAITING_FOR_PERMISSION', 'PAUSED', 'REPLAYED', 'GRANTED'))),
        CONSTRAINT permission_broker_tickets_step_number_check CHECK ((step_number > 0)),
        CONSTRAINT permission_broker_tickets_step_state_check CHECK ((step_state IN
            ('PERMISSION_DENIED_STEP', 'PAUSED', 'REPLAYED', 'GRANTED'))),
        CONSTRAINT permission_broker_tickets_upstream_http_status_check CHECK
            ((upstream_http_status = ANY (ARRAY[401, 403])))
    );
    """,
    """
    CREATE TABLE public.platform_auth_settings (
        singleton_key character varying(16) NOT NULL,
        auth_mode character varying(16) DEFAULT 'LOCAL'::character varying NOT NULL,
        two_factor_mode character varying(16) DEFAULT 'NONE'::character varying NOT NULL,
        oidc_issuer_url character varying(512),
        oidc_client_id character varying(255),
        oidc_client_secret_encrypted text,
        oidc_client_secret_fingerprint character varying(32),
        oidc_scopes character varying(255) DEFAULT 'openid profile email'::character varying
            NOT NULL,
        oidc_redirect_uri character varying(512),
        sso_button_label character varying(160),
        boot_epoch uuid NOT NULL,
        updated_by character varying(255),
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT platform_auth_settings_auth_mode_check CHECK ((auth_mode IN ('LOCAL',
            'SSO'))),
        CONSTRAINT platform_auth_settings_singleton_key_check CHECK (((singleton_key)::text
            = 'GLOBAL'::text)),
        CONSTRAINT platform_auth_settings_two_factor_mode_check CHECK ((two_factor_mode IN
            ('NONE', 'EMAIL_OTP', 'TOTP')))
    );
    """,
    """
    CREATE TABLE public.platform_settings (
        id uuid NOT NULL,
        scope_level character varying(32) NOT NULL,
        scope_id uuid NOT NULL,
        category character varying(64) NOT NULL,
        key character varying(128) NOT NULL,
        value_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        secret_ref uuid,
        secret_fingerprint character varying(64),
        version integer DEFAULT 1 NOT NULL,
        etag character varying(64) NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_by character varying(128) DEFAULT 'system'::character varying NOT NULL,
        CONSTRAINT platform_settings_category_check CHECK ((category IN ('iam',
            'connectors', 'ai-models', 'packs', 'workflows', 'audit'))),
        CONSTRAINT platform_settings_scope_level_check CHECK ((scope_level IN ('GLOBAL',
            'BU', 'TEAM', 'WORKSPACE'))),
        CONSTRAINT platform_settings_version_check CHECK ((version >= 1))
    );
    """,
    """
    CREATE TABLE public.rag_reindexing_jobs (
        id uuid NOT NULL,
        target_model_id uuid NOT NULL,
        target_model_name character varying(128) NOT NULL,
        status character varying(32) NOT NULL,
        total_chunks integer DEFAULT 0 NOT NULL,
        processed_chunks integer DEFAULT 0 NOT NULL,
        progress_percentage integer DEFAULT 0 NOT NULL,
        error_message text,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        started_at timestamp with time zone,
        completed_at timestamp with time zone,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        created_by character varying(128) DEFAULT 'system'::character varying NOT NULL,
        cancelled_by_job_id uuid,
        CONSTRAINT rag_reindexing_jobs_status_check CHECK ((status IN ('PENDING',
            'IN_PROGRESS', 'COMPLETED', 'FAILED', 'CANCELLED')))
    );
    """,
    """
    CREATE TABLE public.rag_reindexing_pending_ingestions (
        id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        datasource_id uuid NOT NULL,
        job_id uuid,
        payload_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        status character varying(32) DEFAULT 'PENDING'::character varying NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        processed_at timestamp with time zone,
        CONSTRAINT rag_reindexing_pending_ingestions_status_check CHECK ((status IN
            ('PENDING', 'PROCESSED', 'FAILED')))
    );
    """,
    """
    CREATE TABLE public.reflexive_execution_sessions (
        id uuid NOT NULL,
        execution_id character varying(128) NOT NULL,
        workspace_id character varying(128),
        actor_slug character varying(128) NOT NULL,
        orchestration_mode character varying(32) DEFAULT 'non_deterministic'::character
            varying NOT NULL,
        effort_level character varying(16) DEFAULT 'standard'::character varying NOT NULL,
        status character varying(32) DEFAULT 'RUNNING'::character varying NOT NULL,
        snapshot_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        expires_at timestamp with time zone NOT NULL,
        execution_profile character varying(24) DEFAULT 'PROCESS'::character varying NOT
            NULL,
        CONSTRAINT ck_reflexive_exec_sessions_profile CHECK ((execution_profile IN
            ('PROCESS', 'ASSISTANT')))
    );
    """,
)
