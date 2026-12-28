"""Baseline PostgreSQL table definitions (part 3/7)."""

from __future__ import annotations

TABLE_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE public.human_anchor_signatures (
        id uuid NOT NULL,
        signature_key character varying(160) NOT NULL,
        workspace_id uuid NOT NULL,
        run_id uuid NOT NULL,
        step_execution_id uuid NOT NULL,
        step_key character varying(128) NOT NULL,
        section_key character varying(128) NOT NULL,
        content_text text NOT NULL,
        content_sha256 character(64) NOT NULL,
        char_length integer NOT NULL,
        authored_by_user_id uuid NOT NULL,
        author_display_name character varying(160) NOT NULL,
        signature_hash character varying(255) NOT NULL,
        signed_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT human_anchor_signatures_char_length_check CHECK ((char_length >= 30)),
        CONSTRAINT human_anchor_signatures_content_text_check CHECK
            ((char_length(btrim(content_text)) >= 30))
    );
    """,
    """
    CREATE TABLE public.human_arbitration_requests (
        id uuid NOT NULL,
        arbitration_key character varying(160) NOT NULL,
        workspace_id uuid NOT NULL,
        run_id uuid NOT NULL,
        step_execution_id uuid NOT NULL,
        step_key character varying(128) NOT NULL,
        tie_break_policy character varying(48) DEFAULT 'PAUSE_AND_ESCALATE'::character
            varying NOT NULL,
        status character varying(48) DEFAULT 'PENDING'::character varying NOT NULL,
        question_title character varying(255) NOT NULL,
        context_summary text DEFAULT ''::text NOT NULL,
        options_matrix_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        selected_option_key character varying(128),
        human_justification text,
        resolved_by_user_id uuid,
        resolved_by_axiom_key character varying(160),
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        resolved_at timestamp with time zone,
        CONSTRAINT human_arbitration_requests_status_check CHECK ((status IN ('PENDING',
            'RESOLVED_BY_HUMAN', 'RESOLVED_BY_AXIOM', 'DEFERRED_WITH_ASSUMPTION'))),
        CONSTRAINT human_arbitration_requests_tie_break_policy_check CHECK
            ((tie_break_policy IN ('PAUSE_AND_ESCALATE', 'ONTOLOGY_AXIOM_FIRST',
            'DEFER_AND_CONTINUE_WITH_ASSUMPTION')))
    );
    """,
    """
    CREATE TABLE public.iam_accounts (
        id uuid NOT NULL,
        principal_id character varying(128) NOT NULL,
        display_name character varying(160) NOT NULL,
        email character varying(255),
        account_kind character varying(32) NOT NULL,
        auth_source character varying(32) NOT NULL,
        roles_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        team_ids_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        status character varying(32) DEFAULT 'ACTIVE'::character varying NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT chk_iam_accounts_auth_source CHECK ((auth_source IN ('LOCAL_BOOTSTRAP',
            'LOCAL_PASSWORD', 'OIDC_FEDERATED', 'SERVICE_TOKEN'))),
        CONSTRAINT iam_accounts_account_kind_check CHECK ((account_kind IN ('HUMAN',
            'SERVICE_PRINCIPAL'))),
        CONSTRAINT iam_accounts_status_check CHECK ((status IN ('ACTIVE', 'INVITED',
            'DISABLED')))
    );
    """,
    """
    CREATE TABLE public.inference_attempts (
        id uuid NOT NULL,
        run_id uuid NOT NULL,
        step_execution_id uuid NOT NULL,
        attempt_index integer NOT NULL,
        requested_tier character varying(32) NOT NULL,
        resolved_tier character varying(32) NOT NULL,
        effort character varying(32) DEFAULT 'default'::character varying NOT NULL,
        model_family character varying(64) NOT NULL,
        model_name character varying(128) NOT NULL,
        deterministic_gate_passed boolean DEFAULT true NOT NULL,
        failure_reason text DEFAULT ''::text NOT NULL,
        input_tokens integer DEFAULT 0 NOT NULL,
        output_tokens integer DEFAULT 0 NOT NULL,
        cost_usd numeric(12,6) DEFAULT 0.000000 NOT NULL,
        idempotency_key character varying(255) NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT inference_attempts_attempt_index_check CHECK ((attempt_index >= 1)),
        CONSTRAINT inference_attempts_effort_check CHECK ((effort IN ('default', 'fast',
            'balanced', 'deep'))),
        CONSTRAINT inference_attempts_requested_tier_check CHECK ((requested_tier IN
            ('simple', 'medium', 'complex', 'auto'))),
        CONSTRAINT inference_attempts_resolved_tier_check CHECK ((resolved_tier IN
            ('simple', 'medium', 'complex')))
    );
    """,
    """
    CREATE TABLE public.jira_staged_actions (
        id uuid NOT NULL,
        workspace_id character varying(128) NOT NULL,
        run_id character varying(128) NOT NULL,
        step_execution_id character varying(128) NOT NULL,
        project_alias character varying(128) NOT NULL,
        project_key character varying(64) NOT NULL,
        action_type character varying(32) NOT NULL,
        issue_key character varying(64),
        summary character varying(512) NOT NULL,
        target_transition character varying(128),
        payload_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        status character varying(32) DEFAULT 'STAGED'::character varying NOT NULL,
        idempotency_key character varying(512) NOT NULL,
        provenance_run_lock_uri character varying(256),
        provenance_run_lock_sha256 character varying(128),
        external_key character varying(64),
        replayed_from_cache boolean DEFAULT false NOT NULL,
        staged_by character varying(128),
        approved_by character varying(128),
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT jira_staged_actions_action_type_check CHECK ((action_type IN
            ('create_issue', 'update_issue', 'add_comment', 'transition_issue'))),
        CONSTRAINT jira_staged_actions_status_check CHECK ((status IN ('STAGED',
            'EXECUTED')))
    );
    """,
    """
    CREATE TABLE public.kb_chunks (
        id uuid NOT NULL,
        chunk_key character varying(128) NOT NULL,
        document_id uuid NOT NULL,
        workspace_id uuid NOT NULL,
        datasource_alias character varying(128) NOT NULL,
        parent_chunk_id uuid,
        chunk_role character varying(32) NOT NULL,
        contextual_header text NOT NULL,
        content_text text NOT NULL,
        token_count integer NOT NULL,
        embedding public.halfvec(1024),
        search_tsv tsvector GENERATED ALWAYS AS (to_tsvector('simple'::regconfig,
            ((COALESCE(contextual_header, ''::text) || ' '::text) || COALESCE(content_text,
            ''::text)))) STORED,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        embedding_model_id uuid,
        embedding_generated_at timestamp with time zone,
        CONSTRAINT kb_chunks_chunk_role_check CHECK ((chunk_role IN ('PARENT', 'CHILD',
            'UNIFIED_JIRA', 'AST_SYMBOL', 'DDL_SCHEMA'))),
        CONSTRAINT kb_chunks_token_count_check CHECK ((token_count > 0))
    );
    """,
    """
    CREATE TABLE public.kb_documents (
        id uuid NOT NULL,
        doc_key character varying(128) NOT NULL,
        workspace_id uuid NOT NULL,
        datasource_id uuid NOT NULL,
        source_uri text NOT NULL,
        source_scheme character varying(32) NOT NULL,
        indexing_regime character varying(32) NOT NULL,
        title character varying(255) NOT NULL,
        revision_tag character varying(128) NOT NULL,
        content_sha256 character varying(64) NOT NULL,
        freshness_ttl_days integer DEFAULT 90 NOT NULL,
        last_verified_at timestamp with time zone DEFAULT now() NOT NULL,
        is_stale boolean DEFAULT false NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT kb_documents_indexing_regime_check CHECK ((indexing_regime IN
            ('DOC_PARENT_CHILD', 'CODE_AST_GRAPH', 'DB_DDL_ONLY'))),
        CONSTRAINT kb_documents_source_scheme_check CHECK ((source_scheme IN ('confluence',
            'jira', 'git', 'db')))
    );
    """,
    """
    CREATE TABLE public.kb_stale_alerts (
        id uuid NOT NULL,
        alert_key character varying(128) NOT NULL,
        workspace_id uuid NOT NULL,
        document_id uuid NOT NULL,
        alert_reason character varying(64) NOT NULL,
        diagnostic_marker character varying(64) DEFAULT '[STALE_WARNING]'::character varying
            NOT NULL,
        justifying_jira_key character varying(64),
        impacted_run_ids_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        resolved boolean DEFAULT false NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT kb_stale_alerts_alert_reason_check CHECK ((alert_reason IN
            ('TTL_EXPIRED', 'NEWER_JIRA_CONTRADICTION', 'CODE_DRIFT_DETECTED')))
    );
    """,
    """
    CREATE TABLE public.llm_model_endpoints (
        id uuid NOT NULL,
        endpoint_key character varying(128) NOT NULL,
        provider_slug character varying(64) NOT NULL,
        model_family character varying(64) NOT NULL,
        model_name character varying(128) NOT NULL,
        endpoint_uri text NOT NULL,
        connectivity_verified boolean DEFAULT false NOT NULL,
        is_active boolean DEFAULT true NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.mcp_exposed_agents (
        id uuid NOT NULL,
        workspace_slug character varying(128) NOT NULL,
        agent_slug character varying(128) NOT NULL,
        display_name character varying(255) NOT NULL,
        mcp_exposed boolean DEFAULT true NOT NULL,
        regime character varying(64) DEFAULT 'CONSULTATION_ANALYSIS'::character varying NOT
            NULL,
        system_prompt_layers_1_to_4 text DEFAULT ''::text NOT NULL,
        secret_refs_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        human_authored_required boolean DEFAULT false NOT NULL,
        updated_by character varying(128),
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT mcp_exposed_agents_regime_check CHECK ((regime IN
            ('CONSULTATION_ANALYSIS', 'GOVERNED_STAGED_COPILOT')))
    );
    """,
    """
    CREATE TABLE public.mcp_governed_pat_tokens (
        id uuid NOT NULL,
        token_sha256 character varying(64) NOT NULL,
        allowed_workspace_slugs_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        revoked_at timestamp with time zone,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL
    );
    """,
    """
    CREATE TABLE public.mcp_governed_proposals (
        id uuid NOT NULL,
        workspace_id character varying(128) NOT NULL,
        run_id character varying(128) DEFAULT 'run-default'::character varying NOT NULL,
        section_key character varying(128) NOT NULL,
        content_markdown text NOT NULL,
        ide_client character varying(64) DEFAULT 'vscode'::character varying NOT NULL,
        execution_identity character varying(32) DEFAULT 'passthrough'::character varying
            NOT NULL,
        status character varying(32) DEFAULT 'PROPOSED'::character varying NOT NULL,
        proposed_by character varying(128),
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        updated_at timestamp with time zone DEFAULT now() NOT NULL,
        CONSTRAINT mcp_governed_proposals_status_check CHECK ((status IN ('PROPOSED',
            'ACCEPTED', 'REJECTED')))
    );
    """,
    """
    CREATE TABLE public.ontology_axioms (
        id uuid NOT NULL,
        axiom_key character varying(128) NOT NULL,
        concept_id uuid NOT NULL,
        level character varying(32) NOT NULL,
        scope_id character varying(128) NOT NULL,
        rule_expression text NOT NULL,
        immutable boolean DEFAULT false NOT NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        dna_stereotype character varying(32) DEFAULT 'NORM'::character varying NOT NULL,
        mechanism_payload_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        pack_bundle_id uuid,
        CONSTRAINT chk_ontology_axioms_level CHECK ((level IN ('1_ENTERPRISE', '2_DOMAIN',
            '3_TEAM', '3_WORKSPACE', '4_WORKSPACE', '4_RUN_EPHEMERAL'))),
        CONSTRAINT ontology_axioms_dna_stereotype_check CHECK ((dna_stereotype IN
            ('DIRECTIVE', 'NORM', 'MECHANISM')))
    );
    """,
    """
    CREATE TABLE public.ontology_concepts (
        id uuid NOT NULL,
        concept_key character varying(128) NOT NULL,
        canonical_term character varying(255) NOT NULL,
        level character varying(32) NOT NULL,
        scope_id character varying(128) NOT NULL,
        parent_concept_id uuid,
        definition_text text NOT NULL,
        synonyms_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        banned_terms_jsonb jsonb DEFAULT '[]'::jsonb NOT NULL,
        profile_translations_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        expected_schema_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        introduced_in_snapshot_id character varying(128),
        snapshot_branch_status character varying(32) DEFAULT 'ACTIVE'::character varying NOT
            NULL,
        created_at timestamp with time zone DEFAULT now() NOT NULL,
        dna_stereotype character varying(32) DEFAULT 'CONCEPT'::character varying NOT NULL,
        mechanism_payload_jsonb jsonb DEFAULT '{}'::jsonb NOT NULL,
        pack_bundle_id uuid,
        CONSTRAINT chk_ontology_concepts_level CHECK ((level IN ('1_ENTERPRISE', '2_DOMAIN',
            '3_TEAM', '3_WORKSPACE', '4_WORKSPACE', '4_RUN_EPHEMERAL'))),
        CONSTRAINT ontology_concepts_dna_stereotype_check CHECK ((dna_stereotype IN
            ('CONCEPT', 'DIRECTIVE', 'NORM', 'MECHANISM'))),
        CONSTRAINT ontology_concepts_snapshot_branch_status_check CHECK
            ((snapshot_branch_status IN ('ACTIVE', 'SUPERSEDED')))
    );
    """,
)
