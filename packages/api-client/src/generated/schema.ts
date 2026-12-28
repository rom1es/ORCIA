/**
 * AUTO-GENERATED FILE FROM FASTAPI OPENAPI 3.1 SCHEMA — DO NOT EDIT MANUALLY.
 * Regenerate via: `.venv/bin/python scripts/export_openapi.py`
 */

export interface components {
  schemas: {
    AccostageBlockedPrerequisiteItem: {
      key: string;
      label_en: string;
      label_fr: string;
      required_role: "PLATFORM_ADMIN";
    };
    AccostageMilestoneItem: {
      completed: boolean;
      index: number;
      is_accessible: boolean;
      key: string;
      target_route: string;
      title_en: string;
      title_fr: string;
    };
    AccostageStatusResponse: {
      admin_created?: boolean;
      agentic_gates_ad10_enabled: boolean;
      amber_warning_badge?: string | null;
      assistant_trial_enabled: boolean;
      badge_label: string;
      blocked_by_profile?: (components["schemas"]["AccostageBlockedPrerequisiteItem"])[];
      boot_epoch?: string | null;
      completed_count: number;
      completed_milestone_keys: (string)[];
      distinct_families: (string)[];
      first_admin_display_name?: string | null;
      first_admin_email?: string | null;
      first_admin_initialized?: boolean;
      llm_tier_mode: "UNCONFIGURED" | "QUICK_TRIAL_SINGLE_FAMILY" | "FULL_ORTHOGONAL_AD10";
      models_count?: number;
      org_units_count?: number;
      platform_admin_display_name?: string | null;
      sources_count?: number;
      total_count: number;
      trace_id: string;
      users_count?: number;
      visible_milestones?: (components["schemas"]["AccostageMilestoneItem"])[];
      workflows_count?: number;
      workspaces_count?: number;
    };
    AcquireResourceLeasesRequest: {
      ancestor_run_ids?: (string)[];
      holder_parent_run_id?: string | null;
      holder_root_run_id: string;
      holder_run_id: string;
      holder_step_execution_id: string;
      resource_uris: (string)[];
      ttl_seconds?: number;
    };
    AcquireResourceLeasesResponse: {
      canonical_order: (string)[];
      leases: (components["schemas"]["ResourceLeaseItemResponse"])[];
      trace_id: string;
    };
    ActivateWorkspacePackRequest: {
      allow_unbound?: boolean;
      bundle_id?: string | null;
      priority_order?: number | null;
      slot_bindings?: (components["schemas"]["WorkspacePackSlotBindingInputSchema"])[];
      version?: string | null;
    };
    ActivateWorkspacePackResponse: {
      activated_at_iso: string;
      activation_id: string;
      is_active?: boolean;
      missing_datasource_slots?: (components["schemas"]["MissingDatasourceSlotItem"])[];
      missing_slots?: (string)[];
      pack_bundle_id: string;
      pack_slug: string;
      priority_order: number;
      readiness_ok?: boolean;
      trace_id: string;
      version: string;
      workspace_id: string;
    };
    ActiveBackgroundTurnStatusResponse: {
      assembled_system_prompt?: string;
      elapsed_ms?: number;
      error_message?: string | null;
      started_at_ms?: number;
      status?: "IDLE" | "RUNNING" | "COMPLETED" | "STOPPED" | "ERROR";
      streamed_text?: string;
      thinking_text?: string;
      turn_id?: string | null;
      user_prompt?: string;
      workspace_id: string;
    };
    AdminMcpAppListResponse: {
      approved_digests?: (string)[];
      etag?: string | null;
      execute_approved_digests?: (string)[];
      items?: (components["schemas"]["PinnedMcpAppResponse"])[];
    };
    AgentItemResponse: {
      agent_id: string;
      agent_kind?: "LOCAL" | "REMOTE_MCP_A2A";
      allowed_rag_sources?: (string)[];
      collision_pack_slugs?: (string)[];
      dialogue_mechanism?: "questionnaire_prealable" | "pause_par_bloc" | "direct";
      enabled_in_workspace?: boolean;
      guardrails?: (string)[];
      handle: string;
      human_partner_role?: "PO_PM" | "ARCHITECT" | "TECH_LEAD" | "SECURITY_QA" | "ALL";
      instructions: string;
      invocation_modes?: (string)[];
      is_colliding?: boolean;
      lifecycle_status?: "DRAFT" | "ACTIVE";
      llm_model_tier?: "team_default" | "fast" | "deep" | "discovery";
      max_tokens?: number;
      mcp_exposed?: boolean;
      mcp_tool_permissions?: Record<string, string>;
      name: string;
      ontology_views?: (string)[];
      output_contract_format?: "markdown_structure" | "confluence_draft" | "jira_draft" | "gate_risk_json";
      pack_slug?: string | null;
      posture?: "PRODUCER" | "EVALUATOR_GATE";
      prompt_ref?: string | null;
      qualified_ref?: string;
      remote_endpoint_url?: string | null;
      resolution_tier?: "WORKSPACE_OVERRIDE" | "WORKSPACE_PACK" | "SYSTEM_PACK";
      role_mission: string;
      sha256?: string;
      skill_ids?: (string)[];
      slug: string;
      source_pack_key?: string | null;
      temperature?: number;
      test_bench_status?: "UNTESTED" | "PASSED" | "FAILED";
      test_bench_validated?: boolean;
      thinking_level?: "simple" | "medium" | "complex" | "auto";
      uri: string;
      version?: string;
      visibility_scope?: "PRIVATE" | "TEAM" | "PACK";
      write_preview_required?: boolean;
    };
    AgentTraceEvent: {
      check_label?: string | null;
      delegate_agent_slug?: string | null;
      delta_text?: string | null;
      display_filename?: string | null;
      end_line?: number | null;
      event_id?: string;
      execution_id: string;
      file_badge_code?: "M\u2193" | "Y" | "TS" | "PY" | "DOC" | "JSON" | "SQL" | null;
      formatted_badge?: string | null;
      group_title?: string | null;
      kind: components["schemas"]["TraceEventKind"];
      metadata?: Record<string, unknown>;
      redacted?: boolean;
      resource_uri?: string | null;
      sequence_index: number;
      start_line?: number | null;
      status_label?: string | null;
      thought_duration_ms?: number | null;
      timestamp_utc?: string;
      turn_index: number;
      write_preview_id?: string | null;
    };
    AgentTraceEventItem: {
      check_label?: string | null;
      delegate_agent_slug?: string | null;
      delta_text?: string | null;
      display_filename?: string | null;
      end_line?: number | null;
      event_id: string;
      execution_id: string;
      file_badge_code?: "M\u2193" | "Y" | "TS" | "PY" | "DOC" | "JSON" | "SQL" | null;
      formatted_badge?: string | null;
      group_title?: string | null;
      kind: components["schemas"]["TraceEventKind"];
      metadata?: Record<string, unknown>;
      redacted?: boolean;
      resource_uri?: string | null;
      sequence_index: number;
      start_line?: number | null;
      status_label?: string | null;
      thought_duration_ms?: number | null;
      timestamp_utc: string;
      turn_index: number;
      write_preview_id?: string | null;
    };
    AgenticGateEvaluateRequest: {
      anonymize_pii_reversible?: boolean;
      candidate_artifact?: Record<string, unknown>;
      custom_pii_entities?: (string)[];
      data_classification?: "PUBLIC" | "INTERNAL" | "SENSITIVE" | "RESTRICTED";
      evaluator_model_family: string;
      evaluator_model_id: string;
      executor_model_family: string;
      fact_confidence_threshold?: number;
      ontology_facts?: Record<string, string>;
      pass_score_threshold?: number;
      pinned_kb_facts?: Record<string, string>;
      run_id: string;
      step1_prd_invariants?: (string)[];
      step2_arch_invariants?: (string)[];
      step_execution_id: string;
      step_key: string;
      step_memlog_markers?: (Record<string, string>)[];
      workspace_id: string;
    };
    AgenticGateEvaluateResponse: {
      briefing_4blocks: Record<string, unknown>;
      cot_items_purged: number;
      evaluation: components["schemas"]["GateEvaluationSchemaItem"];
      lens_results: (Record<string, unknown>)[];
      pii_tokens_redacted: number;
      rehydrated_summary: string;
      routed_model_family: string;
      routed_model_id: string;
      routed_to_local_sovereign_model: boolean;
      trace_id: string;
    };
    AgentsAndSkillsListResponse: {
      agents?: (components["schemas"]["AgentItemResponse"])[];
      skills?: (components["schemas"]["SkillItemResponse"])[];
      trace_id: string;
    };
    AiModelCreateRequest: {
      auth_mode?: "api_key" | "env_var" | "none_local";
      display_name?: string;
      effort?: "default" | "fast" | "balanced" | "deep";
      endpoint_uri: string;
      env_var_name?: string | null;
      fallback_model_name?: string | null;
      fallback_order?: number;
      inference_tier?: "simple" | "medium" | "complex" | "auto";
      max_cost_usd?: number;
      max_tokens_budget?: number;
      model_family: string;
      model_name: string;
      protocol_mode?: "openai_compatible" | "gemini_native" | "anthropic_messages";
      provider_slug: string;
      scope_id?: string;
      scope_level?: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
      secret_input?: components["schemas"]["SecretInputPayload"] | null;
      supports_tools?: boolean | null;
      supports_tools_override?: boolean | null;
      usage?: "chat" | "embedding";
    };
    AiModelDeleteImpactResponse: {
      dependent_workflow_ids: (string)[];
      dependent_workflows_count: number;
      inference_tier: "simple" | "medium" | "complex" | "auto";
      is_last_active_for_tier: boolean;
      mapping_id: string;
      model_name: string;
      pinned_active_runs_count: number;
      pinned_run_ids: (string)[];
      remaining_active_for_tier: number;
    };
    AiModelDeleteResponse: {
      mapping_id: string;
      status: "DELETED" | "DRAINING";
    };
    AiModelDiscoverRequest: {
      api_key?: string | null;
      endpoint_uri: string;
      mapping_id?: string | null;
      protocol_mode?: "openai_compatible" | "gemini_native" | "anthropic_messages";
      provider_slug?: string | null;
    };
    AiModelDiscoveryResponse: {
      endpoint_uri: string;
      models: (components["schemas"]["DiscoveredModelItem"])[];
      protocol_mode: "openai_compatible" | "gemini_native" | "anthropic_messages";
      provider_slug?: string | null;
      total_count: number;
    };
    AiModelMappingItemResponse: {
      auth_mode: "api_key" | "env_var" | "none_local";
      created_at: string;
      display_name: string;
      draining: boolean;
      effort: "default" | "fast" | "balanced" | "deep";
      endpoint_uri: string;
      env_var_name?: string | null;
      fallback_model_name?: string | null;
      fallback_order: number;
      health_status: "OPERATIONAL" | "DEGRADED" | "ERROR" | "UNTESTED";
      id: string;
      inference_tier: "simple" | "medium" | "complex" | "auto";
      is_active: boolean;
      last_latency_ms?: number | null;
      last_tested_at?: string | null;
      max_cost_usd: number;
      max_tokens_budget: number;
      model_family: string;
      model_name: string;
      protocol_mode: "openai_compatible" | "gemini_native" | "anthropic_messages";
      provider_slug: string;
      scope_id: string;
      scope_level: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
      secret_status: components["schemas"]["SecretStatusResponse"];
      supports_tools?: boolean;
      supports_tools_override?: boolean | null;
      updated_at: string;
      usage?: "chat" | "embedding";
    };
    AiModelMappingsListResponse: {
      active_tiers_coverage: Record<string, boolean>;
      items: (components["schemas"]["AiModelMappingItemResponse"])[];
      total_count: number;
    };
    AiModelPatchRequest: {
      auth_mode?: "api_key" | "env_var" | "none_local" | null;
      display_name?: string | null;
      effort?: "default" | "fast" | "balanced" | "deep" | null;
      endpoint_uri?: string | null;
      env_var_name?: string | null;
      fallback_model_name?: string | null;
      inference_tier?: "simple" | "medium" | "complex" | "auto" | null;
      is_active?: boolean | null;
      model_name?: string | null;
      protocol_mode?: "openai_compatible" | "gemini_native" | "anthropic_messages" | null;
      secret_input?: components["schemas"]["SecretInputPayload"] | null;
      supports_tools?: boolean | null;
      supports_tools_override?: boolean | null;
      usage?: "chat" | "embedding" | null;
    };
    AiModelTestResponse: {
      health_status: "OPERATIONAL" | "DEGRADED" | "ERROR" | "UNTESTED";
      latency_ms: number;
      mapping_id: string;
      message: string;
      supports_tools?: boolean;
      tested_at: string;
    };
    ApplyRecommendationResponse: {
      applied_at: string;
      applied_by: string;
      recommendation_id: string;
      status?: string;
      suggested_policy: string;
      workflow_id: string;
    };
    ApproveReflexiveWriteRequest: {
      approval_token?: components["schemas"]["SignedApprovalTokenInput"] | null;
      approved?: boolean;
      preview_id: string;
      rejection_reason?: string;
    };
    ArbitrationOptionSchemaItem: {
      cons?: (string)[];
      finops_impact: string;
      ontology_concept_key?: string | null;
      option_key: string;
      pros?: (string)[];
      recommended?: boolean;
      si_impact: string;
      title: string;
    };
    ArtifactTemplateCompileRequest: {
      template_key: string;
      variables?: Record<string, string>;
      workspace_id?: string;
    };
    ArtifactTemplateCompileResponse: {
      compiled_template: components["schemas"]["CompiledArtifactTemplateSchemaItem"];
      trace_id: string;
    };
    AssembledLayerPreviewSchemaItem: {
      content: string;
      immutable: boolean;
      label: string;
      layer_code: "1_CONSTITUTION" | "2_PACK_METIER" | "3_EQUIPE" | "4_ESPACE" | "5_UTILISATEUR";
      layer_number: number;
      origin_badge: "SOCLE" | "PACK" | "EQUIPE" | "ESPACE" | "UTILISATEUR";
      sha256: string;
    };
    AssistantActiveTurnsListResponse: {
      turns?: (components["schemas"]["ActiveBackgroundTurnStatusResponse"])[];
      workspace_id: string;
    };
    AssistantFolderSchemaItem: {
      assembled_layer5_prompt_block?: string;
      consolidated_summary: string;
      evidence_tags: (string)[];
      folder_id: string;
      has_restricted_sources: boolean;
      owner_user_id: string;
      pinned_notes_markdown: string;
      shares?: (components["schemas"]["FolderShareGrantSchemaItem"])[];
      title: string;
      visibility_mode: "PRIVATE" | "SHARED_SELECTED" | "WORKSPACE_OPEN";
      working_attachments_uris: (string)[];
      workspace_id: string;
    };
    AssistantGovernanceViewResponse: {
      assembled_layers: (components["schemas"]["AssembledLayerPreviewSchemaItem"])[];
      can_edit_workspace_layer: boolean;
      user_preferences: components["schemas"]["UserLayerPreferencesSchemaItem"];
      workspace_id: string;
      workspace_settings: components["schemas"]["WorkspaceLayerSettingsSchemaItem"];
    };
    AssistantHistorySearchHitSchemaItem: {
      folder_id?: string | null;
      item_id: string;
      item_kind: "THREAD" | "FOLDER" | "ARTIFACT_CARD";
      snippet: string;
      title: string;
    };
    AssistantThreadMessageSchemaItem: {
      citation_map?: Record<string, unknown>;
      content: string;
      created_at?: string;
      message_id: string;
      parent_turn_id?: string | null;
      role: "user" | "assistant";
      thread_id: string;
      token_count?: number;
      turn_id: string;
      workspace_id: string;
    };
    AssistantThreadMessagesListResponse: {
      messages?: (components["schemas"]["AssistantThreadMessageSchemaItem"])[];
      thread_id: string;
      workspace_id: string;
    };
    AssistantThreadSchemaItem: {
      creator_user_id: string;
      folder_id?: string | null;
      last_author_passthrough_identity?: string | null;
      last_author_user_id?: string | null;
      thread_id: string;
      thread_summary: string;
      title: string;
      turn_count: number;
      workspace_id: string;
    };
    AssistantTurnAcceptedResponse: {
      parent_turn_id?: string | null;
      speed_mode: "SPEED_1_FAST" | "SPEED_2_AGENT_TOOLS" | "SPEED_3_DEEP_AUDIT";
      status?: "RUNNING" | "COMPLETED" | "STOPPED" | "ERROR";
      stream_url: string;
      thread_id?: string | null;
      trace_id: string;
      turn_id: string;
      workspace_id: string;
    };
    AssistantTurnApproveRequest: {
      approved?: boolean;
      continue_in_process?: boolean;
      human_anchor_markdown?: string | null;
      human_authored_required?: boolean;
      proposal_id: string;
      rationale?: string | null;
      target_workflow_uri?: string | null;
      workspace_id: string;
    };
    AssistantTurnApproveResponse: {
      approved: boolean;
      audit_id?: string | null;
      dbos_workflow_id?: string | null;
      executed_step_keys?: (string)[];
      human_anchor_sha256?: string | null;
      proposal_id: string;
      run_id?: string | null;
      run_status?: string | null;
      snapshot_count?: number;
      status: "APPROVED" | "REJECTED";
      turn_id: string;
      waiting_step_keys?: (string)[];
      workflow_uri?: string | null;
      workspace_id: string;
    };
    AssistantTurnCreateRequest: {
      conversation_history?: (components["schemas"]["ConversationTurnMessageItem"])[];
      deep_audit_pill_active?: boolean;
      folder_id?: string | null;
      folder_pinned_notes?: string | null;
      hat?: string | null;
      locale?: string | null;
      parent_turn_id?: string | null;
      personal_instructions?: string | null;
      requested_speed?: "SPEED_1_FAST" | "SPEED_2_AGENT_TOOLS" | "SPEED_3_DEEP_AUDIT" | null;
      requested_tier?: "simple" | "medium" | "complex" | "auto" | null;
      response_format?: "BULLETS_SUMMARY" | "STRUCTURED_SECTIONS" | "STEP_BY_STEP" | null;
      response_tone?: "SYNTHETIC" | "BALANCED" | "DETAILED_CODE" | null;
      thinking_effort?: "fast" | "balanced" | "deep" | null;
      thread_id?: string | null;
      user_prompt: string;
      workspace_id: string;
      workspace_instructions?: string | null;
    };
    AssistantTurnFeedbackRequest: {
      comment?: string | null;
      rating: "up" | "down";
      reason_code?: string | null;
      workspace_id: string;
    };
    AssistantTurnFeedbackResponse: {
      comment?: string | null;
      feedback_id: string;
      rating: "up" | "down";
      reason_code?: string | null;
      turn_id: string;
      user_id: string;
      workspace_id: string;
    };
    AssistantTurnSynthesizeNowResponse: {
      message: string;
      status: "SYNTHESIZING" | "RUNNING" | "COMPLETED" | "STOPPED";
      turn_id: string;
      workspace_id: string;
    };
    AssistantWorkspaceOverviewResponse: {
      active_folder_pill_label?: string | null;
      folders: (components["schemas"]["AssistantFolderSchemaItem"])[];
      folders_count: number;
      history_hits: (components["schemas"]["AssistantHistorySearchHitSchemaItem"])[];
      tabs: ("ACTIVE_DISCUSSION" | "FOLDERS" | "HISTORY_SEARCH")[];
      threads: (components["schemas"]["AssistantThreadSchemaItem"])[];
      workspace_id: string;
    };
    AttachedWorkspaceRefResponse: {
      id: string;
      name: string;
      slug: string;
    };
    AuditExportResponse: {
      content: string;
      entries_count: number;
      exported_at: string;
      format: "json" | "md";
      manifest_sha256?: string | null;
      run_id: string;
    };
    AuditLedgerEntrySchema: {
      actor_display_name?: string | null;
      actor_email?: string | null;
      actor_id: string;
      actor_type: string;
      cas_references?: (string)[];
      cost_source?: string;
      cost_usd?: number;
      created_at?: string | null;
      effort?: string | null;
      event_type: string;
      id: string;
      inference_tier?: string | null;
      input_tokens?: number;
      latency_ms?: number;
      metadata?: Record<string, unknown>;
      model_id?: string | null;
      native_currency?: string | null;
      native_metric_type?: string | null;
      native_metric_value?: number | null;
      org_unit_id?: string | null;
      output_tokens?: number;
      pre_prompt_sha256?: string | null;
      reported_by_remote?: boolean;
      root_run_id?: string | null;
      run_id?: string | null;
      run_lock_sha256?: string | null;
      scope_path?: string;
      source_event_id: string;
      step_execution_id?: string | null;
      summary: string;
      trace_id: string;
      workflow_contract_sha256?: string | null;
      workspace_id?: string | null;
    };
    AuditLedgerPageResponse: {
      entries: (components["schemas"]["AuditLedgerEntrySchema"])[];
      limit: number;
      offset: number;
      total: number;
    };
    AuditProvenanceSummaryResponse: {
      actors_involved: (string)[];
      cas_references: (string)[];
      first_event_at?: string | null;
      is_run_lock_aligned: boolean;
      last_event_at?: string | null;
      models_invoked: (string)[];
      root_run_id?: string | null;
      run_id: string;
      run_lock_sha256?: string | null;
      total_cost_usd: number;
      total_events: number;
      total_input_tokens: number;
      total_output_tokens: number;
      workflow_contract_sha256?: string | null;
    };
    AuthSessionBootstrapResponse: {
      authenticated: boolean;
      session?: components["schemas"]["AuthTokenResponse"] | null;
      trace_id: string;
    };
    AuthTokenResponse: {
      access_token?: string;
      challenge_kind?: "EMAIL_OTP" | "TOTP" | "TOTP_ENROLL" | null;
      challenge_token?: string | null;
      display_name: string;
      email: string;
      expires_in_seconds?: number;
      human_profile_archetype: string;
      masked_destination?: string | null;
      must_change_password?: boolean;
      platform_role: "PLATFORM_ADMIN" | "SECOPS" | "BU_LEAD" | "BU_DIRECTOR" | "TEAM_LEAD" | "ONTOLOGY_LEAD" | "CONTRIBUTOR" | "GATE_REVIEWER" | "ONTOLOGY_STEWARD_L3" | "OBSERVER";
      primary_org_unit_id: string;
      requires_two_factor?: boolean;
      roles?: (string)[];
      token_type?: "Bearer";
      totp_manual_key?: string | null;
      totp_provisioning_uri?: string | null;
      trace_id: string;
      user_id: string;
    };
    AutonomousActionInput: {
      action_key: string;
      payload?: Record<string, unknown>;
      scheme?: string;
      secret_ref_uri?: string | null;
    };
    AutonomousGovernanceMetricsSchema: {
      autonomous_escalation_rate?: number;
      avg_autonomous_cost_usd?: number;
      avg_ttm_gain_minutes?: number;
      escalated_runs_count?: number;
      invalidated_samples_count?: number;
      invalidation_alert?: boolean;
      killed_runs_count?: number;
      pending_samples?: (components["schemas"]["PostHocAuditSampleSchema"])[];
      pending_samples_count?: number;
      post_hoc_invalidation_rate?: number;
      sampled_runs_count?: number;
      total_autonomous_runs?: number;
    };
    AutonomousRunExecutionResponse: {
      contract_id: string;
      escalation_reason?: string | null;
      executed_actions?: (Record<string, unknown>)[];
      issued_token_preview_ids?: (string)[];
      run_id: string;
      status: "COMMITTED_AUTONOMOUS" | "PAUSED_AUTONOMOUS_ESCALATION" | "KILL_SWITCH_STOPPED";
      trace_id: string;
      workflow_id: string;
      workspace_id: string;
    };
    AutonomousRunSupervisionItemSchema: {
      contract_id: string;
      cost_usd: number;
      created_at_iso: string;
      help_resource_id?: string | null;
      post_hoc_status: string;
      previous_version_available?: boolean;
      run_id: string;
      run_status: string;
      trigger_id?: string | null;
      trigger_label: string;
      trigger_status: string;
      trigger_type: string;
      workflow_id: string;
      workflow_title: string;
      workspace_id: string;
    };
    AutonomousRunsListResponse: {
      runs?: (components["schemas"]["AutonomousRunSupervisionItemSchema"])[];
      trace_id?: string | null;
      workspace_id?: string | null;
    };
    AutonomyContractResponse: {
      allowed_read_sources?: (string)[];
      allowed_write_actions?: (string)[];
      criticality: "LOW_NON_CRITICAL" | "STANDARD";
      id: string;
      max_cost_per_run_usd: number;
      post_hoc_sampling_rate: number;
      revoked_at_iso?: string | null;
      revoked_by_user_id?: string | null;
      service_principal_id: string;
      signature_sha256: string;
      signed_at_iso: string;
      signed_by_role: "TEAM_LEAD" | "BU_LEAD" | "PLATFORM_ADMIN";
      signed_by_user_id: string;
      status: "ACTIVE" | "REVOKED" | "SUPERSEDED";
      tie_break_policy: "ONTOLOGY_AXIOM_FIRST" | "DEFER_AND_CONTINUE_WITH_ASSUMPTION" | "PAUSE_AND_ESCALATE";
      workflow_id: string;
      workflow_sha256: string;
      workflow_version: string;
      workspace_id: string;
    };
    AutonomyContractStateResponse: {
      active_contract?: components["schemas"]["AutonomyContractResponse"] | null;
      eligible_service_principals?: (components["schemas"]["EligibleServicePrincipalItem"])[];
      history?: (components["schemas"]["AutonomyContractResponse"])[];
      trace_id: string;
      workflow_id: string;
      workspace_id: string;
    };
    BackgroundAuditReportSchemaItem: {
      assumptions: (components["schemas"]["StepMemlogSchemaItem"])[];
      run_id: string;
      sse_event_topic: string;
      sse_latency_ms: number;
      suspected_code_bugs: (components["schemas"]["StepMemlogSchemaItem"])[];
      suspected_obsolete_docs: (components["schemas"]["StepMemlogSchemaItem"])[];
      total_steps_committed: number;
      workflow_uri: string;
    };
    BackgroundAuditRunRequest: {
      divergence_note?: string;
      run_id: string;
    };
    BackgroundAuditRunResponse: {
      report: components["schemas"]["BackgroundAuditReportSchemaItem"];
      trace_id: string;
    };
    BindWorkspacePackSlotsRequest: {
      bindings: (components["schemas"]["WorkspacePackSlotBindingInputSchema"])[];
      bundle_id?: string | null;
    };
    BindWorkspacePackSlotsResponse: {
      pack_slug: string;
      slot_bindings: (components["schemas"]["WorkspacePackSlotBindingItemResponse"])[];
      trace_id: string;
      workspace_id: string;
    };
    BlackboardSnapshotSchemaItem: {
      artifact_cas_key: string;
      artifact_payload: Record<string, unknown>;
      artifact_sha256: string;
      branch_status: "ACTIVE" | "SUPERSEDED";
      id: string;
      memlog_summary?: (components["schemas"]["StepMemlogSchemaItem"])[];
      parent_snapshot_id?: string | null;
      run_id: string;
      snapshot_key: string;
      step_execution_id: string;
      step_key: string;
      superseded_snapshot_ids?: (string)[];
    };
    BmadSkillPackImportRequest: {
      customize_toml?: string;
      skill_markdown: string;
      steps: (components["schemas"]["BmadSkillStepInputItem"])[];
      uri: string;
      workspace_id?: string | null;
    };
    BmadSkillPackImportResponse: {
      catalog_item: components["schemas"]["CatalogItemResponse"];
      trace_id: string;
      workflow_definition: components["schemas"]["WorkflowDefinitionResponseItem"];
    };
    BmadSkillStepInputItem: {
      content_markdown: string;
      filename: string;
    };
    BoundedWorkflowRunState: {
      audit_trail?: (Record<string, unknown>)[];
      cancellation_reason?: string | null;
      cancelled_at_iso?: string | null;
      cancelled_by_actor_id?: string | null;
      current_sub_step_index?: number;
      execution_mode: components["schemas"]["ExecutionMode"];
      final_artifact_pointer?: components["schemas"]["ClaimCheckPointer"] | null;
      gate_report?: components["schemas"]["GatePipelineExecutionReport"] | null;
      inputs?: Record<string, unknown>;
      iteration?: number;
      launch_metadata?: components["schemas"]["ProcessLaunchMetadataSpec"] | null;
      mcp_context_bundle?: Record<string, unknown> | null;
      orchestration_type?: components["schemas"]["ProcessOrchestrationType"];
      reentry_mode?: "initial" | "corrections";
      reflexive_execution_id?: string | null;
      return_loop_remarks?: string | null;
      return_loop_target_step_num?: string | null;
      run_id: string;
      status?: "RUNNING" | "WAITING_SUBSTEP_HITL" | "WAITING_EXTERNAL_GATE" | "WAITING_FINAL_ANCHOR" | "COMPLETED_APPROVED" | "RETURN_LOOP_TRIGGERED" | "SLA_SUSPENDED" | "FAILED_GATES" | "CANCELLED";
      sub_step_records?: (components["schemas"]["SubStepExecutionRecord"])[];
      trace_events?: (components["schemas"]["AgentTraceEvent"])[];
      workflow_id: string;
      workflow_slug: string;
      workflow_snapshot?: components["schemas"]["WorkflowCanvasGraphSpec"] | null;
      workflow_version: string;
      workspace_id?: string | null;
    };
    BudgetOverrideRequest: {
      override_amount_usd: number;
      reason: string;
      workspace_id?: string | null;
    };
    BudgetOverrideResponse: {
      approved_by: string;
      created_at?: string | null;
      id: string;
      new_run_status?: string;
      override_amount_usd: number;
      reason: string;
      requested_by: string;
      run_id: string;
    };
    CancelWorkflowV2RunRequest: {
      confirmation_token?: string | null;
      reason?: string | null;
    };
    CasObjectResponse: {
      cas_key: string;
      content_text: string;
      content_type: string;
      sha256: string;
      trace_id: string;
    };
    CatalogItemResponse: {
      cas_key: string;
      description: string;
      granted_permissions: ("DISCOVER" | "EXECUTE" | "READ_SOURCE" | "EDIT" | "ADMIN")[];
      id: string;
      resource_id: string;
      resource_type: "workflow" | "agent" | "skill" | "template" | "datasource";
      scheme: string;
      sha256: string;
      sha256_short: string;
      source_format: "ORCIA" | "BMAD_PACK";
      source_masked: boolean;
      title: string;
      uri: string;
      version: string;
      visibility_scope: "DRAFT" | "SHARED_WORKSPACE" | "SHARED_TEAM" | "SHARED_BU" | "PUBLISHED_ORG" | "PENDING_APPROVAL";
    };
    CatalogItemsListResponse: {
      items: (components["schemas"]["CatalogItemResponse"])[];
      trace_id: string;
    };
    CatalogPromoteRequest: {
      target_scope: "DRAFT" | "SHARED_WORKSPACE" | "SHARED_TEAM" | "SHARED_BU" | "PUBLISHED_ORG" | "PENDING_APPROVAL";
      workspace_id?: string | null;
    };
    CatalogPromoteResponse: {
      item: components["schemas"]["CatalogItemResponse"];
      previous_scope: "DRAFT" | "SHARED_WORKSPACE" | "SHARED_TEAM" | "SHARED_BU" | "PUBLISHED_ORG" | "PENDING_APPROVAL";
      trace_id: string;
    };
    CatalogResourceInspectionResponse: {
      granted_permissions: ("DISCOVER" | "EXECUTE" | "READ_SOURCE" | "EDIT" | "ADMIN")[];
      resource_id: string;
      resource_uri: string;
      source_masked: boolean;
      title: string;
      trace_id: string;
      visibility_scope: "DRAFT" | "SHARED_WORKSPACE" | "SHARED_TEAM" | "SHARED_BU" | "PUBLISHED_ORG" | "PENDING_APPROVAL";
    };
    CatalogResourceSourceResponse: {
      resource_id: string;
      resource_uri: string;
      system_prompt_secret: string;
      trace_id: string;
    };
    CatalogUriResolveRequest: {
      expected_sha256?: string | null;
      uri: string;
    };
    CatalogUriResolveResponse: {
      cache_hit: boolean;
      cas_key: string;
      content_text: string;
      resolution_ms: number;
      resolved_version: string;
      scheme: string;
      sha256: string;
      trace_id: string;
      uri: string;
    };
    CertifyPackToolRequest: {
      actor_role?: string;
      container_command?: (string)[];
      container_image_digest?: string;
      failing_test_payload?: Record<string, unknown>;
      passing_test_payload?: Record<string, unknown>;
      rule_id?: string;
      sandbox_tier?: "TIER_1B_STARLARK" | "TIER_2_CONTAINER";
      starlark_source?: string;
      tool_slug: string;
    };
    CertifyPackToolResponse: {
      certificate_sha256: string;
      certified: boolean;
      diagnostics: (string)[];
      elapsed_ms: number;
      failing_vector_rejected_ok: boolean;
      network_isolated: boolean;
      passing_vector_ok: boolean;
      sandbox_tier: "TIER_1B_STARLARK" | "TIER_2_CONTAINER";
      tool_slug: string;
    };
    ChangePasswordRequest: {
      current_password: string;
      new_password: string;
    };
    ChangePasswordResponse: {
      email: string;
      must_change_password?: boolean;
      success?: boolean;
      trace_id: string;
    };
    ChunkApprovalSchemaItem: {
      challenge_reason?: string | null;
      chunk_key: string;
      content_markdown?: string;
      gate_evaluation_id: string;
      human_anchor_sha256?: string | null;
      human_anchor_signature_id?: string | null;
      human_authored_required?: boolean;
      id: string;
      reviewed_at?: string | null;
      reviewer_user_id?: string | null;
      run_id: string;
      section_index?: number;
      section_title: string;
      status?: "PENDING" | "APPROVED" | "CO_EDITED" | "CHALLENGED";
      step_execution_id: string;
      word_count?: number;
      workspace_id: string;
    };
    ClaimCheckPointer: {
      byte_size: number;
      inline_preview?: string | null;
      mime_type?: string;
      s3_uri: string;
      sha256: string;
    };
    ClaimCheckPointerItem: {
      byte_size: number;
      inline_preview?: string | null;
      mime_type?: string;
      s3_uri: string;
      sha256: string;
    };
    ClaimTaskRequest: {
      force?: boolean;
      step_key?: string;
      ttl_seconds?: number;
      workspace_id?: string;
    };
    ClaimTaskResponse: {
      lock_key?: string | null;
      notification: components["schemas"]["TaskNotificationItemResponse"];
      peer_presence_state: "UNCLAIMED" | "CLAIMED_BY_ME" | "CLAIMED_BY_PEER";
      sse_event: components["schemas"]["SseEventEnvelopeResponse"];
      trace_id: string;
      viewer_presence_state: "UNCLAIMED" | "CLAIMED_BY_ME" | "CLAIMED_BY_PEER";
    };
    ClosureMissingDependencyResponse: {
      entity_id: string;
      entity_type: string;
      reason: string;
      referenced_by: string;
    };
    CodegraphActiveRepoResponse: {
      alias: string;
      codegraph_enabled?: boolean;
      codegraph_head_sha?: string | null;
      codegraph_status?: string;
      datasource_id: string;
      source_nature?: string;
      uri: string;
    };
    CodegraphToolItemResponse: {
      description: string;
      input_schema?: Record<string, unknown>;
      name: string;
      read_only?: boolean;
    };
    CodegraphToolsListResponse: {
      active_repositories?: (components["schemas"]["CodegraphActiveRepoResponse"])[];
      provider: string;
      tools?: (components["schemas"]["CodegraphToolItemResponse"])[];
      trace_id: string;
      workspace_id: string;
    };
    CognitiveImpactDashboardResponse: {
      active_framing_alert: boolean;
      active_framing_hours: number;
      active_framing_ratio: number;
      active_framing_target?: number;
      architecture_deviation_alert: boolean;
      architecture_deviation_index: number;
      architecture_deviation_target?: number;
      autonomous_governance?: components["schemas"]["AutonomousGovernanceMetricsSchema"] | null;
      pattern_drift_alert: boolean;
      pattern_drift_index: number;
      quick_pass_alert: boolean;
      quick_pass_rate: number;
      quick_pass_threshold?: number;
      recommendations?: (components["schemas"]["GatePolicyRecommendationSchema"])[];
      review_hours: number;
      rubber_stamping_alert: boolean;
      rubber_stamping_rate: number;
      total_human_hours: number;
      uncovered_deviations_count: number;
      workflow_breakdowns?: (components["schemas"]["WorkflowCognitiveMetricsSchema"])[];
    };
    CognitiveRoutingOutcomeResponse: {
      attempts: (components["schemas"]["InferenceAttemptResponse"])[];
      effort: "default" | "fast" | "balanced" | "deep";
      final_resolved_tier: "simple" | "medium" | "complex";
      model_family: string;
      model_name: string;
      paused_budget_exceeded: boolean;
      requested_tier: "simple" | "medium" | "complex" | "auto";
      response_content: string;
      run_id: string;
      step_execution_id: string;
      total_cost_usd: number;
    };
    CommandPaletteEntryResponse: {
      access_mode?: "CONTRIBUTOR_ACTION_REQUIRED" | "READ_ONLY_OBSERVER" | null;
      category: "RUN" | "WORKSPACE" | "NAVIGATION" | "ONTOLOGY" | "CATALOG";
      entry_id: string;
      label_fr: string;
      shortcut: string;
      subtitle_fr: string;
      target_route: string;
    };
    CommandPaletteSearchResponse: {
      items: (components["schemas"]["CommandPaletteEntryResponse"])[];
      query: string;
      trace_id: string;
    };
    CommitStagedJiraActionRequest: {
      gate_status: "PASS" | "FAIL" | "WAITING_HUMAN";
      run_lock_sha256: string;
      staged_action_id: string;
    };
    CommitStagedJiraActionResponse: {
      executed_action: components["schemas"]["StagedJiraActionItemSchema"];
      trace_id: string;
    };
    CompileStarlarkMechanismRequest: {
      directive_title: string;
      failing_test_payload?: Record<string, unknown> | null;
      natural_language_rule_fr: string;
      norm_title: string;
      passing_test_payload?: Record<string, unknown> | null;
      regex_pattern?: string;
      required_field: string;
      rule_id: string;
      simulate_initial_bad_regex?: boolean;
      target_json_schema?: Record<string, unknown>;
    };
    CompiledArtifactTemplateSchemaItem: {
      agent_json_schema: Record<string, unknown>;
      bound_ontology_terms: (string)[];
      cognitive_chunks: (components["schemas"]["CompiledMarkdownChunkSchemaItem"])[];
      human_markdown_view: string;
      sha256: string;
      template_key: string;
      uri: string;
      version: string;
    };
    CompiledMarkdownChunkSchemaItem: {
      chunk_index: number;
      human_authored_required: boolean;
      markdown_content: string;
      section_key: string;
      section_title: string;
      word_count: number;
    };
    ConfigureAgentMcpExposureRequest: {
      agent_slug: string;
      display_name: string;
      human_authored_required?: boolean;
      mcp_exposed?: boolean;
      pat_token_to_register?: string | null;
      regime?: "CONSULTATION_ANALYSIS" | "GOVERNED_STAGED_COPILOT";
      workspace_slug: string;
    };
    ConfigureFolderSharingRequest: {
      outside_workspace_user_ids?: (string)[];
      shares?: (components["schemas"]["FolderShareGrantSchemaItem"])[];
      visibility_mode: "PRIVATE" | "SHARED_SELECTED" | "WORKSPACE_OPEN";
      workspace_id: string;
    };
    ConfigureFolderSharingResponse: {
      folder_id: string;
      has_restricted_sources: boolean;
      restricted_sources_warning?: string | null;
      shares: (components["schemas"]["FolderShareGrantSchemaItem"])[];
      visibility_mode: "PRIVATE" | "SHARED_SELECTED" | "WORKSPACE_OPEN";
      workspace_id: string;
    };
    ConfigureWorkspaceTabsRequest: {
      default_artifact_destination_uri: string;
      local_root_realpath?: string | null;
      pending_glossary_candidates_count?: number;
      sources?: (components["schemas"]["WorkspaceSourceSummarySchema"])[];
      workspace_slug: string;
    };
    ConnectorHealthStatus: {
      connector_type: string;
      error_message?: string | null;
      latency_ms?: number;
      ok: boolean;
    };
    ConnectorRequirementHealthItemResponse: {
      connector_type: string;
      health: components["schemas"]["ConnectorHealthStatus"];
      required_scopes: (string)[];
      used_for: string;
    };
    ConnectorSecretStatusResponse: {
      configured: boolean;
      fingerprint?: string | null;
      updated_at_iso?: string | null;
    };
    ConnectorTestConnectionResponse: {
      connector_id: string;
      diagnostic_message: string;
      latency_ms: number;
      scheme: string;
      status: "HEALTHY" | "DEGRADED" | "UNREACHABLE";
      tested_at_iso: string;
      timeout_budget_ms: number;
      uri: string;
    };
    ContextualHelpPublishRequest: {
      layer?: "BASE" | "PACK" | "WORKSPACE" | "USER" | null;
      new_markdown_body: string;
      new_summary_what_for: string;
      new_title: string;
      new_version: string;
      resource_id: string;
    };
    ContextualHelpResolveResponse: {
      active_article: components["schemas"]["HelpArticleSchemaItem"];
      ask_assistant_prefill: string;
      cache_hit: boolean;
      contract_label?: string | null;
      is_autonomous_generated?: boolean;
      lang: "fr" | "en";
      merged_layers: ("BASE" | "PACK" | "WORKSPACE" | "USER")[];
      pack: string;
      previous_version_available?: boolean;
      redis_cache_key: string;
      rollback_available: boolean;
      route: string;
      run_id?: string | null;
      trace_id?: string | null;
      trigger_label?: string | null;
    };
    ContextualHelpRollbackRequest: {
      resource_id: string;
    };
    ContractParameter: {
      catalog_entity_uri_pattern?: string | null;
      default_value?: string | null;
      label: string;
      name: string;
      required?: boolean;
      scalar_type?: "string" | "integer" | "boolean" | "enum" | "catalog_ref";
    };
    ControlCenterOverviewResponse: {
      consolidated_finops_usd: number;
      contributor_runs: (components["schemas"]["SupervisedRunItemResponse"])[];
      datasources: (components["schemas"]["SupervisedDatasourceItemResponse"])[];
      guidance_steps: (components["schemas"]["GuidanceStepItemResponse"])[];
      observer_banner_fr?: string | null;
      observer_runs: (components["schemas"]["SupervisedRunItemResponse"])[];
      org_units: (components["schemas"]["OrgUnitSummaryResponse"])[];
      scope_id: string;
      scope_label: string;
      scope_type: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
      trace_id: string;
      viewer_access_mode: "CONTRIBUTOR_ACTION_REQUIRED" | "READ_ONLY_OBSERVER";
      workflow_overrides: (components["schemas"]["DeclarativeOverrideLayerResponse"])[];
      workspaces_governance: (components["schemas"]["WorkspaceGovernanceItemResponse"])[];
    };
    ControlMaturityStatus: "place" | "ajouter" | "hypothese";
    ConversationTurnMessageItem: {
      content: string;
      name?: string | null;
      role: "user" | "assistant";
      tool_call_id?: string | null;
    };
    CreateAssistantThreadRequest: {
      folder_id?: string | null;
      initial_summary?: string;
      title: string;
      workspace_id: string;
    };
    CreateBusinessPackRequest: {
      actor_id?: string;
      actor_role?: string;
      agents?: (string)[];
      dna_seeds?: (components["schemas"]["DnaChainPackSeedItemRequest"])[];
      domain_name?: string;
      human_anchor_intent: string;
      human_profiles?: (string)[];
      pack_slug: string;
      title: string;
      version?: string;
      workflows?: (string)[];
    };
    CreateBusinessPackResponse: {
      generated_file_paths: (string)[];
      human_anchor_intent: string;
      kernel_or_core_touched: boolean;
      manifest_validation_elapsed_ms: number;
      max_starlark_elapsed_ms: number;
      pack_id: string;
      pack_slug: string;
      starlark_rules_certified_count: number;
      target_directory: string;
      title: string;
      version: string;
    };
    CreateOrUpdateAssistantFolderRequest: {
      consolidated_summary?: string;
      evidence_tags?: (string)[];
      folder_id?: string | null;
      has_restricted_sources?: boolean;
      pinned_notes_markdown?: string;
      title: string;
      working_attachments_uris?: (string)[];
      workspace_id: string;
    };
    CreatePackDraftRequest: {
      author?: string;
      declared_slots?: (components["schemas"]["PackComposerSlotSchema"])[];
      description?: string;
      license?: string;
      maintainers?: (string)[];
      name: string;
      quick_actions?: (components["schemas"]["PackComposerQuickActionSchema"])[];
      scope_id: string;
      scope_type?: "BU" | "TEAM" | "WORKSPACE";
      slug: string;
      version?: string;
    };
    CreateWorkflowTriggerRequest: {
      auto_help_on_publish?: boolean;
      cooldown_window_seconds?: number;
      cron_expr?: string | null;
      log_sink_query_text?: string | null;
      log_sink_service?: string | null;
      max_consecutive_failures?: number;
      max_daily_cost_usd?: number;
      max_runs_per_hour?: number;
      outbox_event_filter?: string | null;
      status?: "ACTIVE" | "PAUSED";
      trigger_key?: string | null;
      trigger_type: "WEBHOOK" | "LOG_SINK_ALERT" | "CRON" | "OUTBOX_EVENT" | "MANUAL_AUTONOMOUS";
      webhook_secret?: components["schemas"]["SecretInputPayload"] | null;
    };
    CreateWorkspaceDatasourceRequest: {
      alias: string;
      codegraph_auth_mode?: "SERVICE_ACCOUNT" | "WORKSPACE_LEAD_TOKEN";
      codegraph_enabled?: boolean;
      codegraph_owner_user_id?: string | null;
      connector_id?: string | null;
      referent_user_id?: string | null;
      scheme: string;
      service_account_id?: string | null;
      source_nature?: "DOCUMENT_KB" | "WORK_TRACKER" | "SOURCE_CODE" | "RELATIONAL_SCHEMA" | null;
      sync_identity_mode?: "SERVICE_ACCOUNT" | "TEAM_REFERENT_USER";
      sync_mode?: "WEBHOOK_PUSH" | "POLLING_24H";
      target_ref?: string | null;
      target_scope?: string | null;
      uri: string;
    };
    DatasourceWebhookIngressResponse: {
      accepted: boolean;
      datasource_id: string;
      delivery_key: string;
      outbox_published: boolean;
      outcome: string;
      trace_id: string;
    };
    DbDdlIndexRequest: {
      datasource_alias: string;
      datasource_id: string;
      db_uri: string;
      ddl_sql: string;
      ontology_concepts?: (string)[];
      schema_version: string;
      workspace_id: string;
    };
    DeactivateWorkspacePackResponse: {
      is_active?: boolean;
      pack_bundle_id: string;
      pack_slug: string;
      trace_id: string;
      workspace_id: string;
    };
    DeclarativeOverrideLayerResponse: {
      base_layer: string;
      spine_contract_ref: string;
      team_override: string;
      title: string;
      user_override: string;
      workflow_key: string;
      workspace_override: string;
    };
    DeclarativePackSummaryResponse: {
      agents_count: number;
      agents_slugs?: (string)[];
      archive_sha256?: string;
      bundle_id?: string;
      bundle_kind?: string;
      bundle_sha256: string;
      cas_object_key?: string | null;
      connector_health?: (components["schemas"]["ConnectorRequirementHealthItemResponse"])[];
      declared_slots?: (components["schemas"]["PackSlotSpec"])[];
      description: string;
      gates_count: number;
      gates_slugs?: (string)[];
      id: string;
      name: string;
      quick_actions?: (components["schemas"]["QuickActionSpec"])[];
      rbac_namespace: string;
      required_connectors?: (components["schemas"]["RequiredConnectorSpec"])[];
      scope_id?: string;
      scope_type?: string;
      skills_count: number;
      skills_slugs?: (string)[];
      slug: string;
      status?: string;
      version: string;
      vsm_count: number;
      workflows_count: number;
    };
    DeclarativePacksListResponse: {
      packs: (components["schemas"]["DeclarativePackSummaryResponse"])[];
    };
    DelegateGrantRequest: {
      actor_persona?: string;
      conditions?: Record<string, unknown>;
      effect?: "ALLOW" | "DENY" | "INHERITANCE_BLOCK";
      hidden_when_unauthorized?: boolean;
      inheritance_block?: boolean;
      resource_kind?: "ALL" | "WORKFLOW" | "AGENT" | "DATASOURCE" | "CONNECTOR";
      scope_path?: string;
      subject_id?: string;
      subject_type?: "USER" | "ROLE" | "SERVICE_PRINCIPAL";
      verbs?: ("create" | "read" | "update" | "delete" | "execute" | "grant")[];
      workspace_id?: string | null;
    };
    DeleteSkillOrAgentResponse: {
      deleted_id: string;
      detached_from_agent_ids?: (string)[];
      trace_id: string;
      unlinked_draft_packs?: (Record<string, string>)[];
    };
    DeleteWorkflowTriggerResponse: {
      deleted_id: string;
      trace_id: string;
    };
    DemoWorkspaceProvisionResponse: {
      kb_documents_indexed: number;
      ontology_concepts_seeded: number;
      plaintext_secrets_count: number;
      published_workflow_uri: string;
      rag_reciprocity_verified: boolean;
      workspace_id: string;
      workspace_name: string;
      workspace_slug: string;
    };
    DeploymentRoleSchemaItem: {
      description: string;
      entrypoint_command: (string)[];
      forbidden_modules_in_process: (string)[];
      loads_docling: boolean;
      required_extras: (string)[];
      role: string;
      supported_sandbox_tiers: (string)[];
    };
    DeploymentRolesListResponse: {
      roles: (components["schemas"]["DeploymentRoleSchemaItem"])[];
      trace_id: string;
    };
    DeterministicControlExecutionRecord: {
      attempts?: number;
      control_id: string;
      diagnostic_stderr?: string;
      runner_plugin_id: string;
      self_healed?: boolean;
      status: "NOMINAL" | "FAILED";
      violations?: (string)[];
    };
    DeterministicControlSpec: {
      config?: Record<string, unknown>;
      id: string;
      max_self_heal_retries?: number;
      name: string;
      on_ko_behavior: string;
      runner_plugin_id: string;
      short_label: string;
      status?: components["schemas"]["ControlMaturityStatus"];
      verifies_description: string;
    };
    DeterministicGateEvaluateRequest: {
      allowed_dependencies?: (string)[] | null;
      artifact_payload?: Record<string, unknown>;
      max_memory_mb?: number;
      ontology_axioms?: (components["schemas"]["OntologyAxiomRuleInputItem"])[];
      raise_on_failure?: boolean;
      required_sections?: (string)[];
      run_id: string;
      simulate_fs_escape_path?: string | null;
      simulate_memory_alloc_mb?: number;
      simulate_network_escape?: boolean;
      simulate_timeout_sleep_ms?: number;
      simulate_tmp_overflow_mb?: number;
      step_execution_id: string;
      step_key: string;
      timeout_ms?: number;
      workspace_id: string;
    };
    DeterministicGateEvaluateResponse: {
      evaluation: components["schemas"]["GateEvaluationSchemaItem"];
      trace_id: string;
    };
    DeterministicSubStepSpec: {
      approver_rbac_role?: string;
      checkpoint_label: string;
      enabled?: boolean;
      id: string;
      instruction_prompt_or_ref: string;
      name: string;
      output_description: string;
      requires_human_checkpoint?: boolean;
      role_description: string;
      short_label: string;
      skill_refs?: (string)[];
      step_executor_type?: "agent_executor" | "program_executor";
      toolbox_mcp_permissions?: (Record<string, string>)[];
      trigger_condition_label: string;
      write_preview_required?: boolean;
    };
    DiscoveredModelItem: {
      description?: string | null;
      display_name?: string | null;
      id: string;
      owned_by?: string | null;
      supports_tools?: boolean;
      usage_hint?: "chat" | "embedding" | "unknown";
    };
    DiscoveredRemoteCapabilitySchema: {
      badge_fr: string;
      description: string;
      qualification: "READ_ONLY" | "WRITE_STAGED_REQUIRED";
      tool_name: string;
    };
    DnaChainNodeSchema: {
      inviolable?: boolean;
      level: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE";
      node_key: string;
      stereotype: "DIRECTIVE" | "NORM" | "MECHANISM";
    };
    DnaChainPackSeedItemRequest: {
      directive_code: string;
      directive_title: string;
      failing_test_payload?: Record<string, unknown>;
      mechanism_code: string;
      norm_code: string;
      norm_title: string;
      passing_test_payload?: Record<string, unknown>;
      rule_id: string;
      starlark_source: string;
    };
    DocVsCodeAuditRequest: {
      code_rule_summary: string;
      confluence_uri: string;
      doc_rule_summary: string;
      git_repo_uri: string;
      git_symbol: string;
      newer_done_jira_key?: string | null;
      workspace_id?: string | null;
    };
    DocVsCodeAuditResponse: {
      confluence_uri: string;
      explanation: string;
      git_repo_uri: string;
      git_symbol: string;
      justifying_jira_key?: string | null;
      qualification_marker: "[DOC_OBSOLETE_SUSPECTED]" | "[BUG_CODE_SUSPECTED]" | "[ALIGNED]";
      trace_id?: string | null;
    };
    DocumentIngestionRequest: {
      actor_persona?: string;
      classification?: "C0_C2_STANDARD" | "C3_CONFIDENTIAL_RESTRICTED";
      pii_decision?: "PSEUDONYMIZE" | "INDEX_AS_IS_AUDITED" | "CANCEL_IMPORT" | null;
      raw_extracted_text?: string;
      title?: string;
      uri?: string;
      workspace_id?: string;
    };
    DocumentIngestionResponse: {
      arbitration_options: ("PSEUDONYMIZE" | "INDEX_AS_IS_AUDITED" | "CANCEL_IMPORT")[];
      audit_derogation_recorded: boolean;
      classification: "C0_C2_STANDARD" | "C3_CONFIDENTIAL_RESTRICTED";
      document_id: string;
      extracted_char_count: number;
      indexed_chunk_id?: string | null;
      pii_categories: (string)[];
      pii_detected: boolean;
      pseudonymized: boolean;
      status: "INDEXED" | "WAITING_FOR_PII_ARBITRATION" | "CANCELLED";
      title: string;
      uri: string;
      workspace_id: string;
    };
    DuplicateAgentRequest: {
      new_name?: string | null;
      visibility_scope?: "PRIVATE" | "TEAM";
    };
    EffectiveWorkflowResolveRequest: {
      workflow_uri: string;
      workspace_id: string;
    };
    EffectiveWorkflowResolveResponse: {
      applied_override_keys: (string)[];
      base_workflow: components["schemas"]["WorkflowDefinitionResponseItem"];
      effective_workflow: components["schemas"]["WorkflowDefinitionResponseItem"];
      run_lock: components["schemas"]["RunLockManifestItem"];
      trace_id: string;
    };
    EffortLevel: "default" | "low" | "medium" | "high";
    EligibleServicePrincipalItem: {
      display_name: string;
      id: string;
      principal_id: string;
      roles?: (string)[];
      status: string;
      team_ids?: (string)[];
    };
    EmergencyStopRequest: {
      reason?: string;
      suspend_trigger?: boolean;
      workspace_id?: string | null;
    };
    EmergencyStopResponse: {
      run_id: string;
      sse_dispatch_latency_ms: number;
      status: string;
      trace_id?: string | null;
      trigger_suspended: boolean;
      workspace_id: string;
    };
    EnterpriseConnectorCreateRequest: {
      admin_secret_value?: string | null;
      auth_mode: "OAUTH2_PASSTHROUGH" | "PERSONAL_ACCESS_TOKEN" | "OIDC_FEDERATION" | "SERVICE_SECRET" | "SSH_DEPLOY_KEY";
      base_url?: string;
      connector_kind: "GITHUB" | "GITLAB" | "JIRA" | "CONFLUENCE" | "OIDC_SSO" | "S3_OBJECT_STORE" | "SMTP_MAIL";
      enabled?: boolean;
      name: string;
    };
    EnterpriseConnectorDeleteResponse: {
      connector_id: string;
      deleted?: boolean;
      trace_id: string;
    };
    EnterpriseConnectorItemResponse: {
      admin_secret_status: components["schemas"]["ConnectorSecretStatusResponse"];
      auth_mode: "OAUTH2_PASSTHROUGH" | "PERSONAL_ACCESS_TOKEN" | "OIDC_FEDERATION" | "SERVICE_SECRET" | "SSH_DEPLOY_KEY";
      base_url: string;
      connector_kind: "GITHUB" | "GITLAB" | "JIRA" | "CONFLUENCE" | "OIDC_SSO" | "S3_OBJECT_STORE" | "SMTP_MAIL";
      created_at_iso: string;
      enabled: boolean;
      id: string;
      name: string;
      ssh_key_fingerprint?: string | null;
      ssh_public_key?: string | null;
      updated_at_iso: string;
    };
    EnterpriseConnectorUpdateRequest: {
      admin_secret_value?: string | null;
      auth_mode?: "OAUTH2_PASSTHROUGH" | "PERSONAL_ACCESS_TOKEN" | "OIDC_FEDERATION" | "SERVICE_SECRET" | "SSH_DEPLOY_KEY" | null;
      base_url?: string | null;
      clear_admin_secret?: boolean;
      enabled?: boolean | null;
      name?: string | null;
    };
    EnterpriseConnectorsListResponse: {
      items: (components["schemas"]["EnterpriseConnectorItemResponse"])[];
      trace_id: string;
    };
    EvaluateResourceAccessRequest: {
      context?: Record<string, unknown>;
      require_execute?: boolean;
      require_secret_read?: boolean;
      roles?: (string)[];
      scope_path?: string;
      subject_id?: string;
      subject_type?: "USER" | "ROLE" | "SERVICE_PRINCIPAL";
      title?: string;
    };
    EvaluateStarlarkMechanismRequest: {
      payload: Record<string, unknown>;
    };
    EvaluationLensItem: {
      code: string;
      threshold: number;
      weight: number;
    };
    EvictMemoryCachesResponse: {
      cleared_caches?: (string)[];
      evicted: boolean;
      trace_id: string;
    };
    EvolveBusinessPackWhatIfRequest: {
      active_run_lock_ids?: (string)[];
      actor_role?: string;
      modified_norms?: (string)[];
      modified_workflows?: (string)[];
      pack_slug: string;
      previous_version?: string;
      subscribed_workspaces?: (Record<string, unknown>)[];
      target_version?: string;
    };
    EvolveBusinessPackWhatIfResponse: {
      active_run_locks_preserved: boolean;
      breaking_changes_detected: boolean;
      impacted_workflows_count: number;
      impacted_workspaces_count: number;
      pack_slug: string;
      previous_version: string;
      target_version: string;
      untouched_run_lock_ids: (string)[];
      workspace_impacts: (components["schemas"]["WhatIfWorkspaceImpactItemResponse"])[];
    };
    ExceptionWaiverResponse: {
      approved_by_role: string;
      approved_by_user_id: string;
      conflict_rule_id: string;
      created_at: string;
      dna_chain: (components["schemas"]["DnaChainNodeSchema"])[];
      expires_at: string;
      norm_level: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE";
      reason: string;
      source_sha256: string;
      source_uri: string;
      status: "ACTIVE" | "INVALIDATED_SHA_DRIFT" | "EXPIRED" | "REVOKED";
      waiver_id: string;
      workspace_id: string;
    };
    ExecuteAgentRequest: {
      prompt: string;
    };
    ExecuteAgentResponse: {
      agent_handle: string;
      agent_id: string;
      agent_name: string;
      invoked_skills?: (components["schemas"]["InvokedSkillTraceResponseItem"])[];
      lifecycle_status?: "DRAFT" | "ACTIVE";
      prompt: string;
      response_text: string;
      status?: "SUCCEEDED";
      test_bench_status?: "UNTESTED" | "PASSED" | "FAILED";
      thinking_level: "simple" | "medium" | "complex" | "auto";
      trace_id: string;
    };
    ExecuteSkillRequest: {
      input_text: string;
      parameters?: Record<string, string>;
    };
    ExecuteSkillResponse: {
      applied_parameters: Record<string, string>;
      command_handle: string;
      expected_output_format: string;
      input_text: string;
      output_text: string;
      skill_id: string;
      skill_name: string;
      status?: "SUCCEEDED";
      trace_id: string;
    };
    ExecuteTierRoutingRequest: {
      effort?: "default" | "fast" | "balanced" | "deep";
      evaluator_model_family?: string | null;
      fail_simple_tier_gate?: boolean;
      inference_tier?: "simple" | "medium" | "complex" | "auto";
      run_id?: string;
      scope_id?: string;
      step_execution_id?: string;
      system_prompt?: string;
      user_prompt?: string;
    };
    ExecutionMode: "native_orcia" | "external_delegated";
    ExportFromWorkspaceToPackRequest: {
      actor_role?: string;
      asset_kind?: "AGENT" | "WORKFLOW" | "NORM" | "STARLARK_MECHANISM";
      asset_slug: string;
      raw_asset_payload?: Record<string, unknown>;
      source_workspace_key: string;
      target_pack_slug: string;
      target_pack_version?: string;
    };
    ExportFromWorkspaceToPackResponse: {
      asset_kind: "AGENT" | "WORKFLOW" | "NORM" | "STARLARK_MECHANISM";
      asset_slug: string;
      promoted_uri: string;
      sanitized_payload: Record<string, unknown>;
      scrubbed_references_count: number;
      source_workspace_key: string;
      target_pack_slug: string;
      target_pack_version: string;
    };
    ExposedMcpAgentResponse: {
      agent_slug: string;
      display_name: string;
      exposed_tools: (string)[];
      human_authored_required: boolean;
      mcp_exposed: boolean;
      regime: "CONSULTATION_ANALYSIS" | "GOVERNED_STAGED_COPILOT";
      workspace_slug: string;
    };
    ExternalRebaseResponse: {
      artifact_uri: string;
      chunks: (components["schemas"]["RebasedSectionChunkSchema"])[];
      divergence_detected: boolean;
      external_sha256: string;
      imported_version: number;
      previous_sha256: string;
      previous_version: number;
      step_memlog_annotations: (string)[];
    };
    FinopsBreakdownResponse: {
      baselines?: (components["schemas"]["WorkflowBaselineResponse"])[];
      overview: components["schemas"]["FinopsOverviewResponse"];
      processes?: (components["schemas"]["FinopsProcessItemResponse"])[];
      scope_budgets?: (components["schemas"]["ScopeBudgetResponse"])[];
      tiers?: (components["schemas"]["FinopsTierEffortItemResponse"])[];
    };
    FinopsOverviewResponse: {
      accounted_runs_count?: number;
      active_circuit_breakers_count?: number;
      cache_savings_eur?: number;
      cache_savings_usd?: number;
      external_units_breakdown?: Record<string, number>;
      internal_tokens: number;
      paused_runs_count?: number;
      remote_tokens: number;
      reported_external_cost_eur: number;
      reported_external_cost_usd: number;
      total_cost_eur: number;
      total_cost_usd: number;
      total_external_calls: number;
      total_llm_tokens: number;
      verified_internal_cost_eur: number;
      verified_internal_cost_usd: number;
    };
    FinopsProcessItemResponse: {
      active_budget_override?: boolean;
      amortized_setup_cost_eur: number;
      amortized_setup_cost_usd: number;
      baseline_manual_cost_eur: number;
      baseline_manual_cost_usd: number;
      has_declared_baseline?: boolean;
      human_time_cost_eur: number;
      human_time_cost_usd: number;
      paused_reason?: "BUDGET" | "RETRIES" | null;
      paused_runs_count?: number;
      run_cost_eur: number;
      run_cost_usd: number;
      runs_count: number;
      sample_paused_run_id?: string | null;
      total_cost_eur: number;
      total_cost_usd: number;
      ttm_reduction_pct: number;
      workflow_id: string;
      workflow_title: string;
    };
    FinopsTierEffortItemResponse: {
      cost_eur: number;
      cost_usd: number;
      effort: string;
      escalated_from_auto_count?: number;
      inference_tier: string;
      input_tokens: number;
      invocations_count: number;
      output_tokens: number;
      total_tokens: number;
    };
    FireManualTriggerRequest: {
      idempotency_key?: string | null;
      payload?: Record<string, unknown>;
    };
    FolderShareGrantSchemaItem: {
      access_role?: "READ_ONLY" | "CO_CONTRIBUTOR";
      grantee_user_id: string;
    };
    GateEvaluationSchemaItem: {
      duration_ms: number;
      evaluated_at: string;
      gate_type: "DETERMINISTIC" | "AGENTIC" | "HUMAN";
      id: string;
      missing_sections: (string)[];
      ontology_axioms_passed: boolean;
      outbox_event_id?: string | null;
      pattern_drift_findings: (components["schemas"]["PatternDriftFindingSchemaItem"])[];
      pattern_drift_passed: boolean;
      run_id: string;
      sandbox_exit_code?: number;
      sandbox_stderr?: string;
      sandbox_tier: "TIER_1_WASM" | "TIER_2_CONTAINER" | "NONE";
      schema_validation_passed: boolean;
      score: number;
      status: "PASS" | "FAIL" | "ERROR" | "PENDING_HUMAN_REVIEW";
      step_execution_id: string;
      step_key: string;
      violated_axioms: (Record<string, string>)[];
      workspace_id: string;
    };
    GateEvaluationsListResponse: {
      evaluations: (components["schemas"]["GateEvaluationSchemaItem"])[];
      trace_id: string;
    };
    GateExecutionStrategy: "fail_fast" | "aggregated_audit";
    GatePipelineExecutionReport: {
      deterministic_passed: boolean;
      deterministic_records?: (components["schemas"]["DeterministicControlExecutionRecord"])[];
      final_artifact_text: string;
      overall_status: "NOMINAL" | "FAILED_DETERMINISTIC" | "ESCALATED_PROBABILISTIC";
      probabilistic_invoked: boolean;
      probabilistic_records?: (components["schemas"]["ProbabilisticControlExecutionRecord"])[];
      total_self_heal_retries_used?: number;
    };
    GatePolicyRecommendationSchema: {
      action_label: string;
      applied_at?: string | null;
      applied_by?: string | null;
      description: string;
      id: string;
      recommendation_type: string;
      status?: string;
      suggested_policy: string;
      title: string;
      workflow_id: string;
      workflow_title: string;
    };
    GenerateAndAttachHelpRequest: {
      actor_role?: string;
      article_id: string;
      article_slug: string;
      bound_routes: (string)[];
      faq_en: (string)[];
      faq_fr: (string)[];
      glossary_terms?: (string)[];
      known_glossary_terms?: (string)[];
      pack_slug?: string;
      purpose_en: string;
      purpose_fr: string;
      related_workflows?: (string)[];
      roles_allowed?: (string)[];
      steps_en: (string)[];
      steps_fr: (string)[];
      title_en: string;
      title_fr: string;
      trigger_regime?: "STAGED_HUMAN_REVIEW" | "AUTONOMOUS_CONTRACT";
      ui_component_name?: string;
      version?: string;
    };
    GenerateAndAttachHelpResponse: {
      article_id: string;
      authority_role?: "REFERENCE";
      bound_routes: (string)[];
      en_cas_key: string;
      en_sha256: string;
      exported_git_paths: (string)[];
      fr_cas_key: string;
      fr_sha256: string;
      hot_attach_elapsed_ms: number;
      invalidated_redis_keys: (string)[];
      pack_id: string;
      trigger_regime: "STAGED_HUMAN_REVIEW" | "AUTONOMOUS_CONTRACT";
      validation_en: components["schemas"]["ValidateHelpArticleResponse"];
      validation_fr: components["schemas"]["ValidateHelpArticleResponse"];
      version: string;
    };
    GeneratedStarlarkMechanismResponse: {
      causal_breadcrumb: string;
      compile_elapsed_ms: number;
      directive_title: string;
      explanation_fr: string;
      failing_test_payload: Record<string, unknown>;
      mechanism_id: string;
      norm_title: string;
      passing_test_payload: Record<string, unknown>;
      rule_id: string;
      script_name: string;
      self_corrected: boolean;
      sha256: string;
      signed_and_active: boolean;
      starlark_code: string;
      verified_badge_fr: string;
    };
    GitProbeRequest: {
      repository_uri?: string | null;
      target_ref?: string | null;
    };
    GitProbeResponse: {
      head_sha?: string | null;
      latency_ms: number;
      normalized_uri?: string | null;
      reachable: boolean;
      remediation?: string | null;
      status_code: string;
      trace_id: string;
    };
    GlossaryCandidateSchema: {
      candidate_id: string;
      canonical_term: string;
      confidence_score: number;
      created_at: string;
      definition_fr: string;
      fingerprint: string;
      level: "3_WORKSPACE" | "4_RUN_EPHEMERAL";
      ontology_conflict_warning: string | null;
      pre_checked_for_in_flow_promotion: boolean;
      status: "PENDING_VALIDATION" | "ACTIVE" | "REJECTED_CANDIDATE";
      workspace_id: string;
    };
    GovernedMcpInvokeRequest: {
      agent_slug?: string;
      caller_verbs?: (string)[];
      passthrough_identity: string;
      prompt_text: string;
      raw_pat_token: string;
      requested_write_target_uri?: string | null;
      tool_name?: string | null;
    };
    GovernedMcpInvokeResponse: {
      audit_actor_type: "MCP_IDE_CLIENT";
      history_badge_fr: string;
      invocation_id: string;
      meta_usage: Record<string, number>;
      passthrough_identity: string;
      sanitized_response_text: string;
      secret_refs_exposed: (string)[];
      staged_actions: (string)[];
      system_prompt_exposed: string | null;
      tool_name: string;
      workspace_slug: string;
    };
    GrantDeleteResponse: {
      deleted_id: string;
      trace_id: string;
    };
    GuardedEntityDeleteResponse: {
      deleted_id: string;
      deleted_uuid: string;
      entity_type: string;
      trace_id: string;
      unlinked_draft_packs?: (Record<string, string>)[];
    };
    GuidanceStepItemResponse: {
      action_command: string;
      description_fr: string;
      step_number: number;
      title_fr: string;
    };
    HealthResponse: {
      status?: "ok";
      trace_id: string;
      version: string;
    };
    HelpArticleSchemaItem: {
      bound_routes: (string)[];
      cas_key: string;
      common_pitfalls_items?: (string)[];
      faq_items: (string)[];
      item_type?: string;
      key_terms_items: (string)[];
      lang: "fr" | "en";
      layer: "BASE" | "PACK" | "WORKSPACE" | "USER";
      markdown_body: string;
      pack_name?: string | null;
      previous_cas_key?: string | null;
      previous_version?: string | null;
      real_example_text?: string | null;
      resource_id: string;
      sha256: string;
      step_by_step_items: (string)[];
      summary_what_for: string;
      title: string;
      uri: string;
      version: string;
    };
    HitlSignalRequest: {
      action: "APPROVE" | "AMEND_DIFF" | "REJECT_RETRY_SUBSTEP" | "REJECT_AND_LOOP" | "SUSPEND_SLA";
      actor_id?: string;
      actor_role?: string;
      amended_markdown?: string | null;
      correction_remarks?: string | null;
      external_event_payload?: Record<string, unknown> | null;
      signed_approval_token?: components["schemas"]["SignedApprovalToken"] | null;
      sub_step_id?: string | null;
      target_step_num?: string | null;
      target_sub_step_id?: string | null;
    };
    HumanAnchorSignRequest: {
      author_type?: "HUMAN" | "AGENT";
      content_text: string;
      run_id: string;
      section_key?: string;
      signature_text?: string;
      step_key: string;
    };
    HumanAnchorSignResponse: {
      signature: components["schemas"]["HumanAnchorSignatureSchemaItem"];
      step_execution: components["schemas"]["StepExecutionSchemaItem"];
      trace_id: string;
    };
    HumanAnchorSignatureSchemaItem: {
      author_display_name: string;
      authored_by_user_id: string;
      char_length: number;
      content_sha256: string;
      content_text: string;
      id: string;
      run_id: string;
      section_key: string;
      signature_hash: string;
      signature_key: string;
      step_execution_id: string;
      step_key: string;
      workspace_id: string;
    };
    HumanArbitrationCreateRequest: {
      context_summary?: string;
      options_matrix: (components["schemas"]["ArbitrationOptionSchemaItem"])[];
      question_title: string;
      tie_break_policy?: "ONTOLOGY_AXIOM_FIRST" | "DEFER_AND_CONTINUE_WITH_ASSUMPTION" | "PAUSE_AND_ESCALATE" | null;
    };
    HumanArbitrationCreateResponse: {
      arbitration: components["schemas"]["HumanArbitrationRequestSchemaItem"];
      step_execution: components["schemas"]["StepExecutionSchemaItem"];
      trace_id: string;
    };
    HumanArbitrationRequestSchemaItem: {
      arbitration_key: string;
      context_summary: string;
      human_justification?: string | null;
      id: string;
      options_matrix: (components["schemas"]["ArbitrationOptionSchemaItem"])[];
      outbox_event_id?: string | null;
      question_title: string;
      resolved_by_axiom_key?: string | null;
      resolved_by_user_id?: string | null;
      run_id: string;
      selected_option_key?: string | null;
      status: "PENDING" | "RESOLVED_BY_HUMAN" | "RESOLVED_BY_AXIOM" | "DEFERRED_WITH_ASSUMPTION";
      step_execution_id: string;
      step_key: string;
      tie_break_policy: "ONTOLOGY_AXIOM_FIRST" | "DEFER_AND_CONTINUE_WITH_ASSUMPTION" | "PAUSE_AND_ESCALATE";
      workspace_id: string;
    };
    HumanArbitrationResolveRequest: {
      arbitration_id: string;
      human_justification?: string | null;
      selected_option_key: string;
    };
    HumanArbitrationResolveResponse: {
      arbitration: components["schemas"]["HumanArbitrationRequestSchemaItem"];
      committed_snapshot?: components["schemas"]["BlackboardSnapshotSchemaItem"] | null;
      step_execution: components["schemas"]["StepExecutionSchemaItem"];
      trace_id: string;
    };
    HumanGateChunkDecideRequest: {
      action: "APPROVE" | "CO_EDIT" | "CHALLENGE";
      challenge_reason?: string | null;
      co_edited_content?: string | null;
    };
    HumanGateChunkDecideResponse: {
      chunk: components["schemas"]["ChunkApprovalSchemaItem"];
      evaluation: components["schemas"]["HumanGateEvaluationSchemaItem"];
      trace_id: string;
    };
    HumanGateEvaluateRequest: {
      agentic_score?: number;
      artifact_payload?: Record<string, unknown>;
      briefing_4blocks_jsonb?: Record<string, unknown> | null;
      deterministic_status?: string;
      ontology_conflicts?: number;
      policy?: "mandatory_full" | "risk_or_exception_based" | "sampling";
      run_id: string;
      sampling_override?: boolean | null;
      stale_warnings?: number;
      step_execution_id: string;
      step_key: string;
      workspace_id: string;
    };
    HumanGateEvaluateResponse: {
      evaluation: components["schemas"]["HumanGateEvaluationSchemaItem"];
      trace_id: string;
    };
    HumanGateEvaluationListResponse: {
      evaluations: (components["schemas"]["HumanGateEvaluationSchemaItem"])[];
      trace_id: string;
    };
    HumanGateEvaluationSchemaItem: {
      agentic_score: number;
      auto_passed: boolean;
      briefing_4blocks_jsonb: Record<string, unknown>;
      chunks: (components["schemas"]["ChunkApprovalSchemaItem"])[];
      deterministic_status: string;
      evaluated_at: string;
      fast_approval_warning: boolean;
      hypotheses_block_inspected: boolean;
      id: string;
      ontology_conflicts: number;
      outbox_event_id?: string | null;
      policy: "mandatory_full" | "risk_or_exception_based" | "sampling";
      review_duration_ms: number;
      reviewer_user_id?: string | null;
      run_id: string;
      stale_warnings: number;
      status: "PASS" | "FAIL" | "PENDING_HUMAN_REVIEW";
      step_execution_id: string;
      step_key: string;
      total_word_count: number;
      workspace_id: string;
    };
    HumanGateFinalizeRequest: {
      explicit_hypotheses_confirmation?: boolean;
      review_duration_ms: number;
    };
    HumanGateFinalizeResponse: {
      evaluation: components["schemas"]["HumanGateEvaluationSchemaItem"];
      trace_id: string;
    };
    HumanProfileBadge: {
      access_mode: "CONTRIBUTOR_ACTION_REQUIRED" | "READ_ONLY_OBSERVER";
      archetype_key: string;
      display_name: string;
      org_unit_id?: string;
      org_unit_name?: string;
      role?: string;
    };
    HybridRagHitSchemaItem: {
      bm25_rank: number;
      chunk_key: string;
      contextual_header: string;
      datasource_alias: string;
      document_key: string;
      injected_content: string;
      is_stale: boolean;
      parent_chunk_key: string;
      revision_tag: string;
      rrf_score: number;
      source_uri: string;
      stale_warning_marker?: string | null;
      vector_rank: number;
    };
    HybridRagSearchRequest: {
      allowed_datasource_aliases?: (string)[] | null;
      query_text: string;
      top_k?: number;
      workspace_id: string;
    };
    HybridRagSearchResponse: {
      detected_banned_terms: (string)[];
      expanded_terms: (string)[];
      hits: (components["schemas"]["HybridRagHitSchemaItem"])[];
      trace_id?: string | null;
    };
    HydratedStepContextSchemaItem: {
      declared_input_uris: (string)[];
      execution_mode: "INTERACTIVE_COACHING" | "BACKGROUND_FAST_PATH" | "AUTONOMOUS_CONTRACT";
      future_step_instructions_leaked?: number;
      resolved_inputs: Record<string, unknown>;
      run_id: string;
      step_directive: string;
      step_key: string;
      step_title: string;
      step_type: "AGENT" | "SKILL" | "SUB_WORKFLOW" | "HUMAN_TASK" | "HTTP_ACTION" | "POST_ACTION_VERIFICATION";
      undeclared_artifacts_leaked?: number;
    };
    IamAccountCreateRequest: {
      account_kind?: "HUMAN" | "SERVICE_PRINCIPAL";
      auth_source?: "LOCAL_BOOTSTRAP" | "LOCAL_PASSWORD" | "OIDC_FEDERATED" | "SERVICE_TOKEN" | null;
      display_name?: string;
      email?: string | null;
      led_bu_ids?: (string)[] | null;
      led_team_ids?: (string)[] | null;
      ontology_led_bu_ids?: (string)[] | null;
      principal_id?: string | null;
      roles?: (string)[];
      status?: "ACTIVE" | "INVITED" | "DISABLED";
      team_ids?: (string)[];
    };
    IamAccountDeleteResponse: {
      deleted_id: string;
      trace_id: string;
    };
    IamAccountPatchRequest: {
      display_name?: string | null;
      email?: string | null;
      led_bu_ids?: (string)[] | null;
      led_team_ids?: (string)[] | null;
      ontology_led_bu_ids?: (string)[] | null;
      roles?: (string)[] | null;
      status?: "ACTIVE" | "INVITED" | "DISABLED" | null;
      team_ids?: (string)[] | null;
    };
    IamAccountResponse: {
      account_kind: "HUMAN" | "SERVICE_PRINCIPAL";
      auth_source: "LOCAL_BOOTSTRAP" | "LOCAL_PASSWORD" | "OIDC_FEDERATED" | "SERVICE_TOKEN";
      created_at_iso: string;
      display_name: string;
      email?: string | null;
      id: string;
      led_bu_ids?: (string)[];
      led_team_ids?: (string)[];
      ontology_led_bu_ids?: (string)[];
      principal_id: string;
      roles: ("PLATFORM_ADMIN" | "SECOPS" | "BU_LEAD" | "TEAM_LEAD" | "ONTOLOGY_LEAD" | "CONTRIBUTOR" | "OBSERVER")[];
      status: "ACTIVE" | "INVITED" | "DISABLED";
      team_ids: (string)[];
      temporary_password?: string | null;
      updated_at_iso: string;
    };
    IamAccountsListResponse: {
      accounts: (components["schemas"]["IamAccountResponse"])[];
      trace_id: string;
    };
    ImpactAssessmentResult: {
      deterministic_gates_passed: boolean;
      estimated_cost_usd: number;
      estimated_tokens: number;
      external_writes_executed?: number;
      findings?: (Record<string, unknown>)[];
      probabilistic_gates_passed: boolean;
      sandbox_isolated?: boolean;
      sub_steps_evaluated: number;
      version: string;
      workflow_id: string;
    };
    InFlowPromotionRequest: {
      promote_candidate_ids?: (string)[];
      reject_candidate_ids?: (string)[];
    };
    InFlowPromotionResponse: {
      assistant_prompt_cache_invalidated: boolean;
      promoted_terms: (string)[];
      rejected_terms: (string)[];
      what_if_impact_warnings: (string)[];
      workspace_id: string;
    };
    InboxNotificationListResponse: {
      amber_badge_count: number;
      items: (components["schemas"]["TaskNotificationItemResponse"])[];
      trace_id: string;
      viewer_user_id: string;
      workspace_id: string;
    };
    InferenceAttemptResponse: {
      attempt_index: number;
      cost_usd: number;
      deterministic_gate_passed: boolean;
      effort: "default" | "fast" | "balanced" | "deep";
      failure_reason: string;
      id: string;
      idempotency_key: string;
      model_family: string;
      model_name: string;
      requested_tier: "simple" | "medium" | "complex" | "auto";
      resolved_tier: "simple" | "medium" | "complex";
    };
    InitDatasourceRequest: {
      alias: string;
      cql_filter?: string | null;
      execution_identity?: "passthrough" | "service_principal";
      freshness_ttl_days: number;
      human_anchor_author_id?: string | null;
      human_anchor_justification: string;
      human_anchor_signature: string;
      jql_filter?: string | null;
      permission_broker_markdown: string;
      role: string;
      scheme: string;
      uri: string;
      visibility_scope?: "SHARED_WORKSPACE" | "SHARED_TEAM";
      workspace_id: string;
    };
    InitDatasourceResponse: {
      catalog_item: components["schemas"]["CatalogItemResponse"];
      datasource: components["schemas"]["WorkspaceDatasourceItem"];
      policy: components["schemas"]["PermissionBrokerPolicyItem"];
      run: components["schemas"]["SystemBootstrapRunItem"];
      trace_id: string;
    };
    InitExistingProjectRequest: {
      architecture_paradigm: string;
      detected_dependencies: (string)[];
      human_anchor_justification: string;
      human_anchor_signature: string;
      repository_uri: string;
      spine_version?: string;
      workspace_id: string;
    };
    InitExistingProjectResponse: {
      catalog_item: components["schemas"]["CatalogItemResponse"];
      run: components["schemas"]["SystemBootstrapRunItem"];
      spine_baseline: components["schemas"]["WorkspaceSpineBaselineSchemaItem"];
      trace_id: string;
    };
    InitOrganizationRequest: {
      llm_endpoints: (components["schemas"]["LlmModelEndpointItem"])[];
      local_argon2id_enabled?: boolean;
      oidc_enabled?: boolean;
      organization_name: string;
      rbac_role_mappings?: Record<string, string>;
    };
    InitOrganizationResponse: {
      orthogonal_families: (string)[];
      run: components["schemas"]["SystemBootstrapRunItem"];
      trace_id: string;
    };
    InitSkillRequest: {
      description: string;
      max_memory_mb?: number;
      required_sections?: (string)[];
      simulate_fs_escape_path?: string | null;
      simulate_memory_alloc_mb?: number;
      simulate_network_escape?: boolean;
      simulate_timeout_sleep_ms?: number;
      skill_key: string;
      skill_uri: string;
      test_payload?: Record<string, unknown>;
      timeout_ms?: number;
      title: string;
      version?: string;
      visibility_scope?: "SHARED_WORKSPACE" | "SHARED_TEAM";
      workspace_id: string;
    };
    InitSkillResponse: {
      catalog_item: components["schemas"]["CatalogItemResponse"];
      gate_evaluation: components["schemas"]["GateEvaluationSchemaItem"];
      run: components["schemas"]["SystemBootstrapRunItem"];
      trace_id: string;
    };
    InitUserPassthroughSecretItem: {
      connector_scheme: string;
      plaintext_secret: string;
      target_host: string;
    };
    InitUserRequest: {
      confirmed_human_profile_archetype: string;
      passthrough_secrets: (components["schemas"]["InitUserPassthroughSecretItem"])[];
      user_email?: string | null;
    };
    InitUserResponse: {
      credentials: (components["schemas"]["PassthroughSecretMetadataResponse"])[];
      onboarding_state: components["schemas"]["UserOnboardingStateItem"];
      run: components["schemas"]["SystemBootstrapRunItem"];
      trace_id: string;
    };
    InitWorkspaceRequest: {
      invited_members?: (components["schemas"]["MemberInvitationInputItem"])[];
      parent_org_unit_id: string;
      subteam_name?: string | null;
      subteam_slug?: string | null;
      team_name: string;
      team_ontology_terms?: (components["schemas"]["OntologyTermInputItem"])[];
      team_override_scalars?: Record<string, string | number | boolean>;
      team_slug: string;
      workspaces: (components["schemas"]["WorkspaceBootstrapInputItem"])[];
    };
    InitWorkspaceResponse: {
      onboarding_states: (components["schemas"]["UserOnboardingStateItem"])[];
      run: components["schemas"]["SystemBootstrapRunItem"];
      trace_id: string;
      workspaces: (components["schemas"]["WorkspaceSummaryItem"])[];
    };
    InstalledBusinessPackItemResponse: {
      agents_count: number;
      description: string;
      description_en: string;
      domain_name: string;
      is_system_pack?: boolean;
      pack_key: string;
      pack_slug: string;
      title: string;
      title_en: string;
      version: string;
      workflows_count: number;
    };
    InstalledBusinessPackListResponse: {
      packs: (components["schemas"]["InstalledBusinessPackItemResponse"])[];
    };
    InvalidateAndRestoreRequest: {
      comment?: string;
      help_resource_id?: string | null;
      workspace_id?: string | null;
    };
    InvalidateAndRestoreResponse: {
      help_resource_id?: string | null;
      redis_cache_invalidated_ms: number;
      restored_version: string;
      run_id: string;
      sse_dispatch_latency_ms: number;
      status: string;
      trace_id?: string | null;
      workspace_id: string;
    };
    InvokeCodegraphToolRequest: {
      arguments?: Record<string, unknown>;
      tool_name: string;
    };
    InvokeCodegraphToolResponse: {
      provider: string;
      result?: Record<string, unknown>;
      tool_name: string;
      trace_id: string;
      workspace_id: string;
    };
    InvokedSkillTraceResponseItem: {
      command_handle: string;
      output_summary: string;
      skill_id: string;
      skill_name: string;
    };
    JiraIssueUpdatedWebhookRequest: {
      issue_key: string;
      new_status: string;
      run_id: string;
      step_execution_id: string;
      webhook_event?: string;
      workspace_id: string;
    };
    JiraIssueUpdatedWebhookResponse: {
      issue_key: string;
      new_status: string;
      outbox_event_id: string | null;
      processing_ms: number;
      project_key: string;
      replay_triggered: boolean;
      run_id: string;
      sse_channel: string;
      step_execution_id: string;
      trace_id: string;
      webhook_event: string;
      workspace_id: string;
    };
    JiraJqlSearchRequest: {
      jql: string;
      project_alias: string;
      workspace_id: string;
    };
    JiraJqlSearchResponse: {
      issues: (Record<string, unknown>)[];
      project_alias: string;
      project_key: string;
      trace_id: string;
      workspace_id: string;
    };
    KbDocumentSchemaItem: {
      age_days: number;
      content_sha256: string;
      datasource_alias: string;
      datasource_id: string;
      doc_key: string;
      freshness_ttl_days: number;
      id: string;
      indexing_regime: string;
      is_stale: boolean;
      revision_tag: string;
      source_scheme: string;
      source_uri: string;
      title: string;
      workspace_id: string;
    };
    KbStaleAlertSchemaItem: {
      alert_key: string;
      alert_reason: "TTL_EXPIRED" | "NEWER_JIRA_CONTRADICTION" | "CODE_DRIFT_DETECTED";
      diagnostic_marker: string;
      document_key: string;
      id: string;
      impacted_run_ids: (string)[];
      justifying_jira_key?: string | null;
      resolved: boolean;
      source_uri: string;
      workspace_id: string;
    };
    KnownOrgUserResponse: {
      display_name: string;
      email?: string | null;
      principal_id: string;
    };
    KnownOrgUsersSearchResponse: {
      has_more?: boolean;
      items?: (components["schemas"]["KnownOrgUserResponse"])[];
    };
    LaunchProcessFromFolderRequest: {
      target_workflow_uri?: string;
      workspace_id: string;
    };
    LaunchProcessFromFolderResponse: {
      dbos_workflow_id?: string | null;
      executed_step_keys?: (string)[];
      folder_id: string;
      initiated_by_user_id: string;
      passthrough_identity: string;
      prefilled_contract_inputs: Record<string, unknown>;
      run_id?: string | null;
      run_status?: string | null;
      snapshot_count?: number;
      waiting_step_keys?: (string)[];
      workflow_uri: string;
      workspace_id: string;
    };
    LlmConnectionTestRequest: {
      api_key?: string | null;
      api_key_configured?: boolean;
      auth_mode?: "api_key" | "env_var" | "none_local";
      endpoint_uri?: string;
      model_name?: string;
      provider_slug?: string;
    };
    LlmConnectionTestResponse: {
      auth_mode: "api_key" | "env_var" | "none_local";
      endpoint_uri: string;
      latency_ms: number;
      message_en: string;
      message_fr: string;
      model_name: string;
      ok: boolean;
      provider_slug: string;
      status: "CONNECTED" | "INVALID_PARAMETERS" | "AUTH_REQUIRED";
      trace_id: string;
    };
    LlmModelEndpointItem: {
      connectivity_verified?: boolean;
      endpoint_key: string;
      endpoint_uri: string;
      id: string;
      is_active?: boolean;
      model_family: string;
      model_name: string;
      provider_slug: string;
    };
    LocalLoginRequest: {
      email: string;
      password: string;
      totp_code?: string | null;
    };
    LogoutResponse: {
      revoked?: boolean;
      trace_id: string;
    };
    McpExposureStateResponse: {
      agents: (components["schemas"]["ExposedMcpAgentResponse"])[];
      any_exposed: boolean;
      exposed_tools: (string)[];
      workspace_slug: string;
    };
    McpPersonalTokenCreateRequest: {
      allowed_workspace_slugs?: (string)[];
      expires_in_days?: number;
      exposed_capabilities?: ("ASSISTANT" | "PUBLISHED_AGENTS" | "KB_GLOSSARY_SEARCH" | "STAGED_DRAFTS")[];
      label?: string;
      rpm_limit?: number;
      target_kind?: "SPACE" | "AGENT";
      target_slug?: string;
    };
    McpPersonalTokenIssuedResponse: {
      plaintext_token: string;
      record: components["schemas"]["McpPersonalTokenMetadataItem"];
      trace_id?: string | null;
    };
    McpPersonalTokenListResponse: {
      tokens: (components["schemas"]["McpPersonalTokenMetadataItem"])[];
      trace_id?: string | null;
    };
    McpPersonalTokenMetadataItem: {
      allowed_workspace_slugs: (string)[];
      created_at_iso?: string | null;
      expires_at_iso?: string | null;
      expires_in_days: 30 | 90;
      exposed_capabilities: ("ASSISTANT" | "PUBLISHED_AGENTS" | "KB_GLOSSARY_SEARCH" | "STAGED_DRAFTS")[];
      ide_json_snippet: string;
      label: string;
      mcp_endpoint_uri: string;
      revoked: boolean;
      revoked_at_iso?: string | null;
      rpm_limit: number;
      target_kind: "SPACE" | "AGENT";
      target_slug: string;
      token_id: string;
      token_prefix: string;
      token_sha256: string;
      user_id: string;
    };
    McpToolCallRequest: {
      arguments?: Record<string, unknown>;
      execution_identity?: string;
      ide_client?: string;
      tool_name: string;
      workspace_id: string;
    };
    McpToolCallResponse: {
      data: Record<string, unknown>;
      execution_identity: "passthrough";
      ide_client: string;
      status: "OK";
      tool_name: string;
      trace_id: string;
      workspace_id: string;
    };
    McpToolDescriptorSchema: {
      blocks_human_authored_sections: boolean;
      description: string;
      mode: "READ_ONLY" | "GOVERNED_DRAFT_WRITE";
      name: string;
      passthrough_required: boolean;
    };
    McpToolsListResponse: {
      tools: (components["schemas"]["McpToolDescriptorSchema"])[];
      trace_id: string;
    };
    MemberInvitationInputItem: {
      display_name: string;
      email: string;
      human_profile_archetype: string;
      role?: "PLATFORM_ADMIN" | "SECOPS" | "BU_LEAD" | "BU_DIRECTOR" | "TEAM_LEAD" | "ONTOLOGY_LEAD" | "CONTRIBUTOR" | "GATE_REVIEWER" | "ONTOLOGY_STEWARD_L3" | "OBSERVER";
    };
    MissingDatasourceSlotItem: {
      connector_scheme?: string;
      label?: string;
      required?: boolean;
      slot_id: string;
    };
    NonDeterministicControlSpec: {
      agent_ref: string;
      evaluator_type: "adversarial_agent" | "custom_agent_evaluator" | "self_check";
      hypothesis_note?: string | null;
      id: string;
      model_override?: string | null;
      name: string;
      on_ko_behavior: string;
      risk_threshold?: number;
      short_label: string;
      status?: components["schemas"]["ControlMaturityStatus"];
      verifies_description: string;
    };
    OidcAuthorizeUrlResponse: {
      authorize_url: string;
      state: string;
      trace_id: string;
    };
    OidcCallbackExchangeRequest: {
      code: string;
      redirect_uri?: string | null;
      state: string;
    };
    OidcDiscoveryTestRequest: {
      issuer_url: string;
    };
    OidcDiscoveryTestResponse: {
      authorization_endpoint: string;
      issuer: string;
      latency_ms: number;
      ok?: boolean;
      token_endpoint: string;
      trace_id: string;
      userinfo_endpoint?: string | null;
    };
    OntologyAndRagStateResponse: {
      concepts: (components["schemas"]["OntologyConceptSchemaItem"])[];
      documents: (components["schemas"]["KbDocumentSchemaItem"])[];
      promotions: (components["schemas"]["OntologyPromotionProposalSchemaItem"])[];
      relations: (components["schemas"]["OntologyRelationSchemaItem"])[];
      stale_alerts: (components["schemas"]["KbStaleAlertSchemaItem"])[];
      trace_id?: string | null;
      tripartite_edges: (components["schemas"]["TripartiteTraceEdgeSchemaItem"])[];
    };
    OntologyAxiomRuleInputItem: {
      axiom_key: string;
      forbidden_term?: string;
      required_term?: string;
    };
    OntologyConceptSchemaItem: {
      banned_terms: (string)[];
      canonical_term: string;
      concept_key: string;
      definition_text: string;
      expected_schema: Record<string, string>;
      id: string;
      introduced_in_snapshot_id?: string | null;
      level: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE" | "4_WORKSPACE" | "4_RUN_EPHEMERAL";
      pack_bundle_id?: string | null;
      pack_slug?: string | null;
      parent_concept_id?: string | null;
      profile_translations: Record<string, string>;
      scope_id: string;
      snapshot_branch_status: "ACTIVE" | "SUPERSEDED";
      synonyms: (string)[];
    };
    OntologyConceptWithPermissionsItem: {
      banned_terms: (string)[];
      can_edit?: boolean;
      can_propose_promotion?: boolean;
      canonical_term: string;
      concept_key: string;
      definition_text: string;
      expected_schema: Record<string, string>;
      id: string;
      introduced_in_snapshot_id?: string | null;
      level: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE" | "4_WORKSPACE" | "4_RUN_EPHEMERAL";
      next_promotion_level?: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE" | "4_WORKSPACE" | "4_RUN_EPHEMERAL" | null;
      next_promotion_scope_id?: string | null;
      pack_bundle_id?: string | null;
      pack_slug?: string | null;
      parent_concept_id?: string | null;
      profile_translations: Record<string, string>;
      scope_id: string;
      snapshot_branch_status: "ACTIVE" | "SUPERSEDED";
      synonyms: (string)[];
    };
    OntologyConceptsListResponse: {
      concepts: (components["schemas"]["OntologyConceptWithPermissionsItem"])[];
      trace_id?: string | null;
      writable_levels: ("1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE" | "4_WORKSPACE" | "4_RUN_EPHEMERAL")[];
      writable_scopes: (components["schemas"]["WritableScopeOptionItem"])[];
    };
    OntologyPromoteRequest: {
      proposal_key: string;
    };
    OntologyPromotionCreateRequest: {
      concept_key: string;
      proposed_change?: string;
      target_level?: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE" | "4_WORKSPACE" | "4_RUN_EPHEMERAL" | null;
      target_scope_id?: string | null;
    };
    OntologyPromotionDecideRequest: {
      decision: "APPROVE" | "REJECT";
      review_comment?: string | null;
    };
    OntologyPromotionDecideResponse: {
      promoted_concept?: components["schemas"]["OntologyConceptSchemaItem"] | null;
      proposal: components["schemas"]["OntologyPromotionProposalDetailItem"];
      status: "PENDING_REVIEW" | "APPROVED" | "REJECTED";
      trace_id?: string | null;
    };
    OntologyPromotionProposalDetailItem: {
      badge_color_token?: string;
      can_decide?: boolean;
      canonical_term: string;
      colliding_definition?: string | null;
      collision_detected?: boolean;
      concept_key: string;
      created_at?: string | null;
      definition_text?: string;
      id: string;
      impact_report: components["schemas"]["WhatIfSimulationResponse"];
      proposal_key: string;
      proposed_by_user_id: string;
      review_comment?: string | null;
      reviewed_at?: string | null;
      reviewed_by_user_id?: string | null;
      source_concept_id?: string | null;
      source_level: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE" | "4_WORKSPACE" | "4_RUN_EPHEMERAL";
      source_scope_id?: string | null;
      status: "PENDING_REVIEW" | "APPROVED" | "REJECTED";
      target_level: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE" | "4_WORKSPACE" | "4_RUN_EPHEMERAL";
      target_scope_id: string;
    };
    OntologyPromotionProposalSchemaItem: {
      badge_color_token?: string;
      canonical_term: string;
      concept_key: string;
      id: string;
      impact_report: components["schemas"]["WhatIfSimulationResponse"];
      proposal_key: string;
      proposed_by_user_id: string;
      source_level: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE" | "4_WORKSPACE" | "4_RUN_EPHEMERAL";
      status: "PENDING_REVIEW" | "APPROVED" | "REJECTED";
      target_level: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE" | "4_WORKSPACE" | "4_RUN_EPHEMERAL";
      target_scope_id: string;
    };
    OntologyPromotionsListResponse: {
      pending_count: number;
      proposals: (components["schemas"]["OntologyPromotionProposalDetailItem"])[];
      trace_id?: string | null;
    };
    OntologyRelationSchemaItem: {
      cardinality: string;
      id: string;
      relation_key: string;
      relation_type: string;
      source_concept_key: string;
      target_concept_key: string;
    };
    OntologyResolveRequest: {
      domain_scope_id?: string;
      enterprise_scope_id?: string;
      human_profile?: string;
      run_scope_id?: string | null;
      team_chain_scope_ids?: (string)[];
      workspace_scope_id?: string;
    };
    OntologyResolveResponse: {
      active_pack_priorities?: Record<string, number>;
      broker_policies?: (Record<string, unknown>)[];
      concepts: (components["schemas"]["OntologyConceptSchemaItem"])[];
      dna_mechanisms?: (Record<string, unknown>)[];
      instructions?: (Record<string, unknown>)[];
      profile_labels: Record<string, string>;
      relations: (components["schemas"]["OntologyRelationSchemaItem"])[];
      trace_id?: string | null;
    };
    OntologyTermInputItem: {
      definition: string;
      level?: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE";
      term_key: string;
    };
    OntologyUpsertConceptRequest: {
      banned_terms?: (string)[];
      canonical_term: string;
      concept_key: string;
      definition_text: string;
      expected_schema?: Record<string, string>;
      introduced_in_snapshot_id?: string | null;
      level: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE" | "4_WORKSPACE" | "4_RUN_EPHEMERAL";
      parent_concept_id?: string | null;
      profile_translations?: Record<string, string>;
      scope_id: string;
      synonyms?: (string)[];
    };
    OrchestrationSetupStateResponse: {
      compiled_default_template: components["schemas"]["CompiledArtifactTemplateSchemaItem"];
      runs: (components["schemas"]["WorkflowRunSchemaItem"])[];
      trace_id: string;
      workflows: (components["schemas"]["WorkflowAsCodeDefinitionSchemaItem"])[];
    };
    OrgUnitCreateRequest: {
      billing_enabled?: boolean;
      kind: "BU" | "TEAM";
      lead_user_id?: string | null;
      lead_user_ids?: (string)[] | null;
      member_user_ids?: (string)[];
      name: string;
      ontology_lead_user_ids?: (string)[] | null;
      parent_id?: string | null;
      slug?: string | null;
    };
    OrgUnitDeleteResponse: {
      deleted?: boolean;
      deleted_id: string;
      trace_id: string;
    };
    OrgUnitInviteUserRequest: {
      assignment_role: string;
      display_name: string;
      email: string;
      target_org_unit_id: string;
    };
    OrgUnitInviteUserResponse: {
      account_id: string;
      assignment_role: string;
      display_name: string;
      effective_roles?: (string)[];
      email: string;
      must_change_password?: boolean;
      org_unit: components["schemas"]["OrgUnitResponse"];
      principal_id: string;
      target_org_unit_id: string;
      temporary_password?: string | null;
      trace_id: string;
    };
    OrgUnitPatchRequest: {
      billing_enabled?: boolean | null;
      lead_user_id?: string | null;
      lead_user_ids?: (string)[] | null;
      member_user_ids?: (string)[] | null;
      name?: string | null;
      ontology_lead_user_ids?: (string)[] | null;
      parent_id?: string | null;
    };
    OrgUnitResponse: {
      attached_workspaces?: (components["schemas"]["AttachedWorkspaceRefResponse"])[];
      attached_workspaces_count?: number;
      billing_enabled?: boolean;
      can_create_child?: boolean;
      can_delete?: boolean;
      can_edit?: boolean;
      can_invite_users?: boolean;
      can_manage_members?: boolean;
      can_manage_ontology_leads?: boolean;
      id: string;
      kind: "BU" | "TEAM";
      lead_user_id?: string | null;
      lead_user_ids?: (string)[];
      member_user_ids?: (string)[];
      name: string;
      ontology_lead_user_ids?: (string)[];
      parent_id?: string | null;
      slug: string;
    };
    OrgUnitSummaryResponse: {
      id: string;
      name: string;
      parent_id?: string | null;
      slug: string;
      unit_type: "ENTERPRISE" | "BU" | "TRIBE" | "TEAM" | "SUB_TEAM";
    };
    OrgUnitTreeItem: {
      id: string;
      name: string;
      parent_id?: string | null;
      slug: string;
      unit_type: "ENTERPRISE" | "BU" | "TRIBE" | "TEAM" | "SUB_TEAM";
    };
    OrgUnitsListResponse: {
      known_users?: (components["schemas"]["KnownOrgUserResponse"])[];
      org_units: (components["schemas"]["OrgUnitResponse"])[];
      trace_id: string;
    };
    OutboxReplayRequest: {
      actor_persona?: string;
      consumer_name?: string;
      dry_run?: boolean;
      event_ids?: (string)[];
      max_events?: number;
    };
    OutboxReplayResponse: {
      consumer_name: string;
      dry_run: boolean;
      event_ids: (string)[];
      replayed_count: number;
      scanned_count: number;
    };
    PackClosureReportResponse: {
      auto_included_count?: number;
      complete: boolean;
      missing_dependencies?: (components["schemas"]["ClosureMissingDependencyResponse"])[];
      non_active_dependencies?: (components["schemas"]["ClosureMissingDependencyResponse"])[];
      prose_lint_warnings?: (components["schemas"]["ProseLintWarningResponse"])[];
    };
    PackComposerQuickActionSchema: {
      icon?: string;
      id: string;
      label: string;
      target_workflow_slug: string;
    };
    PackComposerSlotSchema: {
      connector_kind?: string;
      description_en?: string;
      description_fr?: string;
      required?: boolean;
      required_access?: (string)[];
      scheme: string;
      slot_key: string;
      source_nature?: string;
    };
    PackDeleteResponse: {
      bundle_id: string;
      deleted?: boolean;
      slug: string;
      trace_id: string;
      version: string;
    };
    PackDraftDeleteResponse: {
      bundle_id: string;
      deleted?: boolean;
      slug: string;
      trace_id: string;
      version: string;
    };
    PackDraftDetailResponse: {
      archive_sha256?: string;
      author?: string;
      bundle_id: string;
      bundle_kind?: string;
      cas_object_key?: string | null;
      closure?: components["schemas"]["PackClosureReportResponse"] | null;
      created_by_user_id?: string | null;
      declared_slots?: (components["schemas"]["PackComposerSlotSchema"])[];
      description?: string;
      license?: string;
      maintainers?: (string)[];
      members?: (components["schemas"]["PackDraftMemberResponse"])[];
      name: string;
      pack_id: string;
      published_at_iso?: string | null;
      quick_actions?: (components["schemas"]["PackComposerQuickActionSchema"])[];
      scope_id?: string;
      scope_type?: string;
      slug: string;
      source_origin?: string;
      status?: string;
      trace_id?: string;
      updated_at_iso?: string;
      version: string;
    };
    PackDraftListResponse: {
      drafts?: (components["schemas"]["PackDraftDetailResponse"])[];
      trace_id?: string;
    };
    PackDraftMemberInputSchema: {
      entity_id: string;
      entity_slug?: string | null;
      entity_type: "AGENT" | "SKILL" | "INSTRUCTION" | "WORKFLOW_V2" | "VSM_V2" | "ONTOLOGY_CONCEPT" | "ONTOLOGY_RELATION" | "ONTOLOGY_AXIOM" | "DNA_MECHANISM" | "POLICY" | "HELP_ARTICLE";
    };
    PackDraftMemberResponse: {
      catalog_item_id?: string | null;
      created_at_iso?: string;
      dna_mechanism_id?: string | null;
      draft_bundle_id: string;
      entity_id: string;
      entity_slug: string;
      entity_type: "AGENT" | "SKILL" | "INSTRUCTION" | "WORKFLOW_V2" | "VSM_V2" | "ONTOLOGY_CONCEPT" | "ONTOLOGY_RELATION" | "ONTOLOGY_AXIOM" | "DNA_MECHANISM" | "POLICY" | "HELP_ARTICLE";
      id: string;
      lifecycle_status?: string;
      ontology_axiom_id?: string | null;
      ontology_concept_id?: string | null;
      ontology_relation_id?: string | null;
      policy_id?: string | null;
      title?: string;
      vsm_v2_id?: string | null;
      workflow_v2_id?: string | null;
    };
    PackExportRequest: {
      auto_include_dependencies?: boolean;
    };
    PackImportEntityCountsResponse: {
      agents?: number;
      dna_mechanisms?: number;
      help_articles?: number;
      instructions?: number;
      ontology_terms?: number;
      policies?: number;
      skills?: number;
      vsm?: number;
      workflows?: number;
    };
    PackImportRequest: {
      replace_draft?: boolean;
      scope_id?: string | null;
      scope_type?: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE" | null;
      zip_base64: string;
    };
    PackImportResponse: {
      archive_sha256: string;
      bundle_id: string;
      bundle_kind: string;
      cas_object_key?: string | null;
      counts: components["schemas"]["PackImportEntityCountsResponse"];
      idempotent_noop?: boolean;
      name: string;
      pack_id: string;
      scope_id: string;
      scope_type: string;
      slug: string;
      status: string;
      trace_id: string;
      version: string;
    };
    PackPublishRequest: {
      auto_include_dependencies?: boolean;
    };
    PackSlotSpec: {
      connector_kind?: string;
      description_en?: string;
      description_fr?: string;
      required?: boolean;
      required_access?: (string)[];
      scheme: string;
      slot_key: string;
      source_nature?: string;
    };
    PacksConnectorHealthResponse: {
      all_healthy: boolean;
      checked_at_iso: string;
      connectors: (components["schemas"]["ConnectorRequirementHealthItemResponse"])[];
      healthy_count: number;
      total_count: number;
    };
    PassthroughSecretMetadataResponse: {
      connector_scheme: string;
      encrypted_at_rest?: boolean;
      id: string;
      key_version: number;
      target_host: string;
      trace_id: string;
      user_id: string;
    };
    PassthroughSecretStoreRequest: {
      connector_scheme: string;
      plaintext_secret: string;
      target_host: string;
    };
    PatchPlatformSettingRequest: {
      actor_persona?: string;
      category?: "iam" | "connectors" | "ai-models" | "packs" | "workflows" | "audit";
      key?: string;
      scope_id?: string;
      scope_level?: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
      secret_input?: components["schemas"]["SecretInputPayload"] | null;
      value_jsonb?: Record<string, unknown>;
    };
    PatternDriftFindingSchemaItem: {
      forbidden_symbol: string;
      message: string;
      rule_id: string;
      severity: string;
    };
    PendingWritePreviewItem: {
      action: string;
      action_summary: string;
      connector_type: string;
      created_at_utc: string;
      diff_or_payload_preview?: Record<string, unknown>;
      payload?: Record<string, unknown>;
      payload_sha256: string;
      preview_id: string;
      target_resource_uri: string;
    };
    PermissionBrokerPolicyItem: {
      approved_by_admin_id?: string | null;
      approver_team: string;
      connector_scheme: string;
      freshness_ttl_days?: number;
      human_anchor_author_id?: string | null;
      human_anchor_signature?: string | null;
      id: string;
      policy_key: string;
      procedure_markdown?: string;
      request_url_template: string;
      required_role: string;
      service_principal_allowed?: boolean;
      sla_hours: number;
      uri_pattern: string;
    };
    PermissionBrokerStateResponse: {
      policies: (components["schemas"]["PermissionBrokerPolicyItem"])[];
      tickets: (components["schemas"]["PermissionBrokerTicketItem"])[];
      trace_id: string;
    };
    PermissionBrokerTicketItem: {
      approver_team: string;
      connector_scheme: string;
      execution_identity: "passthrough" | "service_principal";
      id: string;
      jira_request_url: string;
      permission_broker_hint: string;
      policy_id: string;
      procedure_markdown?: string;
      request_url: string;
      requester_user_id: string;
      required_role: string;
      sla_hours: number;
      status: "WAITING_FOR_PERMISSION" | "PAUSED" | "REPLAYED" | "GRANTED";
      step_key: string;
      step_number: number;
      step_state: "PERMISSION_DENIED_STEP" | "PAUSED" | "REPLAYED" | "GRANTED";
      target_uri: string;
      ticket_key: string;
      upstream_http_status: 401 | 403;
      workspace_id?: string | null;
    };
    PermissionCheckRequest: {
      execution_identity?: "passthrough" | "service_principal";
      granted_external_roles?: (string)[];
      raise_on_denied?: boolean;
      resource_id?: string | null;
      simulated_upstream_status?: 200 | 401 | 403 | null;
      step_key?: string;
      step_number?: number;
      target_uri: string;
      workspace_id?: string | null;
    };
    PermissionCheckResponse: {
      allowed: boolean;
      connector_scheme: string;
      execution_identity: "passthrough" | "service_principal";
      permission_broker_hint?: string | null;
      policy: components["schemas"]["PermissionBrokerPolicyItem"];
      status: "GRANTED" | "WAITING_FOR_PERMISSION";
      target_uri: string;
      ticket?: components["schemas"]["PermissionBrokerTicketItem"] | null;
      trace_id: string;
    };
    PermissionPolicyImportMarkdownRequest: {
      markdown_text: string;
      policy_key?: string | null;
      workspace_id?: string | null;
    };
    PermissionPolicyImportMarkdownResponse: {
      policy: components["schemas"]["PermissionBrokerPolicyItem"];
      trace_id: string;
    };
    PermissionTicketActionRequest: {
      action: "PAUSE" | "REPLAY";
      workspace_id?: string | null;
    };
    PermissionTicketActionResponse: {
      ticket: components["schemas"]["PermissionBrokerTicketItem"];
      trace_id: string;
    };
    PilotWorkflowRunResponse: {
      destination: components["schemas"]["ResolvedArtifactDestinationResponse"];
      executed_steps: (string)[];
      generator_model_family: string;
      judge_model_family: string;
      judge_sovereignty_tier: "CLOUD_PUBLIC" | "EU_SOVEREIGN" | "ON_PREM_AIRGAPPED";
      requires_human_anchor_card: boolean;
      staged_transitions: (string)[];
      ticket_key: string;
      workflow_uri: string;
    };
    PinMcpAppRequest: {
      actor_persona?: string | null;
      allow_wasm?: boolean;
      declared_tools?: (string)[];
      mime_type?: string;
      snapshot_content: string;
      ui_uri: string;
    };
    PinnedMcpAppResponse: {
      allow_wasm: boolean;
      asset_sha256: string;
      cas_object_key: string;
      declared_tools?: (string)[];
      etag?: string | null;
      mime_type: string;
      pinned_at_iso: string;
      pinned_by: string;
      sri: string;
      ui_uri: string;
    };
    PinnedPackManifestSchema: {
      archive_sha256: string;
      pack_bundle_id: string;
      pack_slug: string;
      priority_order: number;
      resolved_pack_slots?: (components["schemas"]["ResolvedPackSlotSchema"])[];
      version: string;
    };
    PlatformAuthSettingsResponse: {
      auth_mode: "LOCAL" | "SSO";
      boot_epoch: string;
      oidc_client_id?: string | null;
      oidc_client_secret_configured?: boolean;
      oidc_client_secret_fingerprint?: string | null;
      oidc_issuer_url?: string | null;
      oidc_redirect_uri?: string | null;
      oidc_scopes?: string;
      smtp_connector_configured?: boolean;
      smtp_connector_name?: string | null;
      sso_button_label?: string | null;
      trace_id: string;
      two_factor_mode: "NONE" | "EMAIL_OTP" | "TOTP";
      updated_at_iso?: string;
      updated_by?: string | null;
    };
    PlatformSettingResponse: {
      category: "iam" | "connectors" | "ai-models" | "packs" | "workflows" | "audit";
      etag: string;
      id: string;
      key: string;
      scope_id: string;
      scope_level: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
      secret_status: components["schemas"]["SecretStatusResponse"];
      updated_at: string;
      updated_by: string;
      value_jsonb: Record<string, unknown>;
      version: number;
    };
    PlatformSetupStatePublicResponse: {
      is_initialized?: boolean;
      step: string;
    };
    PlatformSetupStatePutRequest: {
      audit_events?: (Record<string, unknown>)[];
      catalog_items?: (Record<string, unknown>)[];
      datasources?: (Record<string, unknown>)[];
      llm_tiers?: (Record<string, unknown>)[];
      ontology_concepts?: (Record<string, unknown>)[];
      org_units?: (Record<string, unknown>)[];
      packs?: (Record<string, unknown>)[];
      rbac_grants?: (Record<string, unknown>)[];
      runs?: (Record<string, unknown>)[];
      workflows?: (Record<string, unknown>)[];
      workspaces?: (Record<string, unknown>)[];
    };
    PlatformSetupStateResponse: {
      audit_events?: (Record<string, unknown>)[];
      catalog_items?: (Record<string, unknown>)[];
      datasources?: (Record<string, unknown>)[];
      first_admin_display_name?: string | null;
      first_admin_email?: string | null;
      first_admin_initialized?: boolean;
      llm_tiers?: (Record<string, unknown>)[];
      ontology_concepts?: (Record<string, unknown>)[];
      org_units?: (Record<string, unknown>)[];
      packs?: (Record<string, unknown>)[];
      rbac_grants?: (Record<string, unknown>)[];
      runs?: (Record<string, unknown>)[];
      trace_id: string;
      workflows?: (Record<string, unknown>)[];
      workspaces?: (Record<string, unknown>)[];
    };
    PluginSecurityEventRequest: {
      asset_sha256?: string | null;
      bundle_id?: string | null;
      detail?: string;
      event_kind: "WEBVIEW_LOADED" | "RENDER_ERROR" | "SECURITY_VIOLATION";
      plugin_id: string;
      tool_name?: string | null;
      violation_code?: string | null;
    };
    PluginSecurityEventResponse: {
      accepted?: boolean;
      deduplicated?: boolean;
      error_fingerprint_sha256?: string | null;
      event_kind: string;
      recorded_in_audit_ledger: boolean;
    };
    PluginToolCallRequest: {
      arguments?: Record<string, unknown>;
      asset_sha256?: string | null;
      pack_bundle_id: string;
      plugin_id: string;
      tool_call_id?: string | null;
      tool_name: string;
    };
    PluginToolCallResponse: {
      approval_proposal?: Record<string, unknown> | null;
      audit_event_type: "ASSISTANT_TOOL_INVOKED" | "ASSISTANT_TOOL_DENIED";
      audit_ledger_id?: string | null;
      deduplicated?: boolean;
      delimited_output: string;
      latency_ms?: number;
      origin?: "TIER2_WEBVIEW";
      outbox_event_id?: string | null;
      pack_bundle_id: string;
      pii_redacted_count?: number;
      plugin_id: string;
      raw_scrubbed_summary: string;
      tool_call_id: string;
      tool_name: string;
      trace_id: string;
      verdict: "EXECUTED" | "DENIED" | "APPROVAL_REQUIRED" | "TIMED_OUT" | "DEDUPLICATED" | "ERROR";
    };
    PopularUsageItemResponse: {
      item_key: string;
      item_type: "AGENT" | "PROCESS" | "SKILL" | "TOOL";
      target_route: string;
      title: string;
      usage_count: number;
    };
    PostHocAuditSampleSchema: {
      contract_id: string;
      id: string;
      review_comment?: string | null;
      review_status: "PENDING_SAMPLE" | "VALIDATED" | "INVALIDATED_ROLLED_BACK";
      reviewed_at?: string | null;
      reviewer_user_id?: string | null;
      run_id: string;
      run_status: string;
      sampled_at: string;
      trigger_label: string;
      workflow_title: string;
      workspace_id: string;
    };
    PostHocReviewRequest: {
      comment?: string;
      decision: "VALIDATED" | "INVALIDATED_ROLLED_BACK";
      help_resource_id?: string | null;
      workspace_id?: string | null;
    };
    PostHocReviewResponse: {
      restored_version?: string | null;
      review_status: "VALIDATED" | "INVALIDATED_ROLLED_BACK";
      run_id: string;
      run_status: string;
      trace_id?: string | null;
    };
    ProbabilisticControlExecutionRecord: {
      agent_ref: string;
      control_id: string;
      findings?: (string)[];
      risk_score: number;
      status: "NOMINAL" | "ALERT" | "ESCALATED";
    };
    ProblemDetails: {
      detail: string;
      draft_packs?: (Record<string, string>)[] | null;
      error_code: string;
      instance?: string | null;
      leak_findings?: (Record<string, string>)[] | null;
      missing_dependencies?: (Record<string, string>)[] | null;
      permission_broker_hint?: string | null;
      progress_percentage?: number | null;
      status: number;
      title: string;
      trace_id: string;
      type?: string;
    };
    ProcessLaunchMetadataSpec: {
      context?: string;
      documentation_url?: string | null;
      instance_title?: string | null;
      step_milestones?: (components["schemas"]["ProcessLaunchMilestoneSpec"])[];
      target_end_date: string;
      ticket_url?: string | null;
    };
    ProcessLaunchMilestoneSpec: {
      due_date: string;
      node_id: string;
      step_title?: string;
    };
    ProcessOrchestrationType: "non_deterministic" | "deterministic_dbos";
    ProcessPendingRunItemResponse: {
      actor_slug: string;
      completed_steps_count?: number;
      created_at_iso?: string;
      instance_title?: string | null;
      is_pending: boolean;
      raw_status: string;
      reflexive_execution_id?: string | null;
      run_id: string;
      source: string;
      status: string;
      target_end_date?: string | null;
      total_steps_count?: number;
      updated_at_iso?: string;
      workflow_id: string;
      workflow_slug: string;
      workflow_title: string;
      workflow_version?: string;
      workspace_id?: string | null;
    };
    ProcessPendingRunsListResponse: {
      items: (components["schemas"]["ProcessPendingRunItemResponse"])[];
      pending_count: number;
      total_count: number;
      trace_id: string;
      window?: "24h" | "7d" | null;
    };
    ProgressiveLlmEndpointRequest: {
      endpoint_key: string;
      endpoint_uri: string;
      model_family: string;
      model_name: string;
      provider_slug: string;
    };
    ProseLintWarningResponse: {
      entity_slug: string;
      entity_type: string;
      message: string;
      token: string;
    };
    PublicAuthConfigResponse: {
      auth_mode: "LOCAL" | "SSO";
      boot_epoch: string;
      oidc_enabled: boolean;
      sso_button_label?: string | null;
      trace_id: string;
      two_factor_mode: "NONE" | "EMAIL_OTP" | "TOTP";
    };
    QuickActionSpec: {
      icon?: string;
      id: string;
      label: string;
      target_workflow_slug: string;
    };
    RagReciprocityResponse: {
      cited_chunk_id: string;
      cited_uri: string;
      control_query: string;
      document_id: string;
      passed: boolean;
      response_markdown: string;
      uri: string;
    };
    RagReindexStatusResponse: {
      completed_at?: string | null;
      created_at?: string | null;
      error_message?: string | null;
      indexed_chunks_count?: number;
      indexed_documents_count?: number;
      job_id?: string | null;
      processed_chunks?: number;
      progress_percentage?: number;
      started_at?: string | null;
      status?: "IDLE" | "PENDING" | "IN_PROGRESS" | "COMPLETED" | "FAILED" | "CANCELLED";
      target_model_id?: string | null;
      target_model_name?: string | null;
      total_chunks?: number;
      updated_at?: string | null;
    };
    RagReindexTriggerResponse: {
      job_id: string;
      message: string;
      status?: "IDLE" | "PENDING" | "IN_PROGRESS" | "COMPLETED" | "FAILED" | "CANCELLED";
      target_model_id: string;
      target_model_name: string;
    };
    RawGlossaryCandidateInput: {
      canonical_term: string;
      confidence_score?: number;
      definition_fr: string;
    };
    ReadinessResponse: {
      initialized?: boolean;
      status?: "ready";
      trace_id: string;
      version: string;
    };
    RebaseExternalArtifactEditsRequest: {
      artifact_uri: string;
      current_version?: number;
      external_markdown: string;
      orcia_markdown: string;
      step_memlog_entries?: (string)[];
    };
    RebasedSectionChunkSchema: {
      chunk_key: string;
      content_markdown: string;
      locked_against_agent_overwrite: boolean;
      section_title: string;
      status: "APPROVED" | "HUMAN_AMENDED_EXTERNAL";
    };
    ReconcileWorkspaceStalenessItem: {
      alias: string;
      datasource_id: string;
      delta_sync_needed: boolean;
      elapsed_hours: number;
      freshness_status: string;
      outcome: string;
      probed_fingerprint?: string | null;
    };
    ReconcileWorkspaceStalenessResponse: {
      evaluated_count: number;
      results: (components["schemas"]["ReconcileWorkspaceStalenessItem"])[];
      stale_count: number;
      synced_count: number;
      trace_id: string;
      workspace_id: string;
    };
    RecursiveRunLockManifestSchemaItem: {
      applied_override_keys: (string)[];
      effective_workflow_sha256: string;
      kb_snapshot_hash: string;
      manifest_sha256: string;
      overrides_sha256: string;
      run_id: string;
      sources: (components["schemas"]["RunLockSourceTripletItem"])[];
      sub_workflow_locks: (components["schemas"]["SubWorkflowLockSchemaItem"])[];
      workflow_sha256: string;
      workflow_uri: string;
      workflow_version: string;
      workspace_id: string;
    };
    ReflexiveExecutionSnapshotResponse: {
      actor_slug: string;
      actor_user_id?: string | null;
      allow_sub_agent_delegation?: boolean;
      artifact_pointer?: components["schemas"]["ClaimCheckPointerItem"] | null;
      available_delegate_agents?: (string)[];
      created_at_utc: string;
      delegation_depth: number;
      effort_level: components["schemas"]["EffortLevel"];
      effort_mode: "standard" | "approfondi";
      execution_id: string;
      expires_at_utc: string;
      final_markdown?: string;
      force_final?: boolean;
      max_budget_tokens: number;
      max_turns: number;
      objective: string;
      orchestration_type: components["schemas"]["ProcessOrchestrationType"];
      pending_write_preview?: components["schemas"]["PendingWritePreviewItem"] | null;
      scratchpad?: (components["schemas"]["ReflexiveScratchpadItem"])[];
      status: "RUNNING" | "WAITING_WRITE_PREVIEW" | "COMPLETED" | "CANCELLED" | "FAILED";
      tokens_used: number;
      trace_events?: (components["schemas"]["AgentTraceEventItem"])[];
      trace_id: string;
      turns_used: number;
      updated_at_utc: string;
      workspace_id?: string | null;
    };
    ReflexiveScratchpadItem: {
      action_kind: string;
      excerpt?: string;
      formatted_badge?: string;
      line_anchor?: string;
      metadata?: Record<string, unknown>;
      redacted?: boolean;
      resource_uri?: string;
      summary?: string;
      turn_index: number;
    };
    RegisterExceptionWaiverRequest: {
      conflict_rule_id: string;
      dna_chain?: (components["schemas"]["DnaChainNodeSchema"])[];
      norm_level?: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE";
      reason: string;
      source_sha256: string;
      source_uri: string;
      ttl_days?: number;
    };
    ReleaseTaskClaimRequest: {
      force?: boolean;
    };
    RemoteServiceTelemetryItemResponse: {
      anomaly_count?: number;
      avg_latency_ms?: number;
      circuit_state?: "CLOSED" | "CIRCUIT_OPEN" | "HALF_OPEN";
      connector_key: string;
      consolidated_cost_eur?: number;
      consolidated_cost_usd?: number;
      daily_calls_count?: number;
      default_unit_name?: string | null;
      display_name: string;
      fixed_cost_per_call_eur: number;
      last_invoked_at?: string | null;
      last_tripped_reason?: string | null;
      max_daily_calls?: number | null;
      max_monthly_cost_eur?: number | null;
      max_reported_cost_per_call_eur: number;
      quota_used_pct?: number;
      scope_id?: string | null;
      scope_type: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
      service_kind: string;
      total_business_units?: number;
      total_remote_tokens?: number;
      unit_tariff_eur: number;
      valuation_mode: "NATIVE_TELEMETRY" | "FIXED_SCALE" | "VOLUMETRIC_ONLY";
    };
    RemoteServiceTestAndDiscoverRequest: {
      allow_private_network?: boolean;
      endpoint_url: string;
      has_user_personal_token?: boolean;
      identity_mode?: "PASSTHROUGH" | "SECRET_REF";
      protocol?: "MCP_STREAMABLE_HTTP_SSE" | "OPENAPI_3_1_REST" | "A2A_REMOTE_AGENT" | "WASM_SANDBOX";
      raw_tool_names?: (string)[];
      secret_ref_valid?: boolean;
      simulated_dry_run_bytes?: number;
      simulated_dry_run_elapsed_ms?: number;
    };
    RemoteServiceTestAndDiscoverResponse: {
      can_activate: boolean;
      discovered_capabilities: (components["schemas"]["DiscoveredRemoteCapabilitySchema"])[];
      dry_run_audit_actor_type: "ADMIN_CONNECTION_TEST";
      dry_run_run_id: null;
      endpoint_url: string;
      finops_meta_usage: Record<string, number>;
      identity_mode: "PASSTHROUGH" | "SECRET_REF";
      protocol: "MCP_STREAMABLE_HTTP_SSE" | "OPENAPI_3_1_REST" | "A2A_REMOTE_AGENT" | "WASM_SANDBOX";
      steps: (components["schemas"]["TestBenchStepResultSchema"])[];
    };
    RemoteServicesListResponse: {
      open_circuits_count?: number;
      services?: (components["schemas"]["RemoteServiceTelemetryItemResponse"])[];
      total_external_calls?: number;
      total_remote_tokens?: number;
      total_reported_cost_eur?: number;
      units_breakdown?: Record<string, number>;
    };
    ReorderWorkspacePacksRequest: {
      ordered_pack_slugs: (string)[];
    };
    ReorderWorkspacePacksResponse: {
      packs: (components["schemas"]["ReorderedWorkspacePackItemResponse"])[];
      trace_id: string;
      workspace_id: string;
    };
    ReorderedWorkspacePackItemResponse: {
      pack_bundle_id: string;
      pack_slug: string;
      priority_order: number;
    };
    RequestedWritePreviewInput: {
      action?: string;
      action_summary: string;
      connector_type?: string;
      payload?: Record<string, unknown>;
      target_resource_uri: string;
    };
    RequiredConnectorSpec: {
      connector_type: string;
      required_scopes?: (string)[];
      used_for: string;
    };
    ResendLoginTwoFactorRequest: {
      challenge_token: string;
    };
    ResendLoginTwoFactorResponse: {
      expires_in_seconds: number;
      masked_destination?: string | null;
      sent?: boolean;
      trace_id: string;
    };
    ResetCircuitBreakerRequest: {
      scope_id?: string | null;
      target_state?: "CLOSED" | "HALF_OPEN";
    };
    ResetCircuitBreakerResponse: {
      anomaly_count: number;
      circuit_state: "CLOSED" | "CIRCUIT_OPEN" | "HALF_OPEN";
      connector_key: string;
      reset_at: string;
      reset_by: string;
    };
    ResolveAgentOrSkillResponse: {
      candidates?: (string)[];
      collision_pack_slugs?: (string)[];
      entity_id: string;
      is_colliding?: boolean;
      kind: "agent" | "skill";
      pack_slug?: string | null;
      qualified_ref: string;
      raw_ref: string;
      resolution_tier: "WORKSPACE_OVERRIDE" | "WORKSPACE_PACK" | "SYSTEM_PACK";
      slug: string;
      trace_id: string;
    };
    ResolveArtifactDestinationRequest: {
      artifact_slug: string;
      artifact_type: string;
      content_markdown?: string;
      local_root_realpath?: string | null;
      run_override_uri?: string | null;
      version?: number;
      workflow_step_target_uri?: string | null;
      workspace_default_uri?: string | null;
      workspace_slug: string;
    };
    ResolveMcpAppRequest: {
      ui_uri: string;
      upstream_sha256?: string | null;
    };
    ResolveMcpAppResponse: {
      allow_wasm: boolean;
      asset_sha256: string;
      cas_object_key: string;
      content: string;
      csp_header: string;
      declared_tools?: (string)[];
      mime_type: string;
      sri: string;
      ui_uri: string;
    };
    ResolvedArtifactDestinationResponse: {
      canonical_alias_uri: string;
      cas_storage_path: string;
      resolved_uri: string;
      selected_level: "1_RUN_OVERRIDE" | "2_WORKFLOW_STEP_TARGET" | "3_WORKSPACE_DEFAULT" | "4_ORCIA_VAULT_FALLBACK";
      staged_for_gate_publication: boolean;
    };
    ResolvedPackSlotSchema: {
      connector_scheme?: string | null;
      pack_slug: string;
      required: boolean;
      scheme: string;
      slot_key: string;
      status: "bound" | "optional_unbound";
      target_id?: string | null;
      target_kind: "UNBOUND" | "WORKSPACE_DATASOURCE" | "ENTERPRISE_CONNECTOR" | "INTERNAL";
      target_uri?: string | null;
    };
    ResourceDiscoveryResponse: {
      allowed_verbs: ("create" | "read" | "update" | "delete" | "execute" | "grant")[];
      can_request_access: boolean;
      locked: boolean;
      reason?: string | null;
      scope_path: string;
      secret_config_visible: boolean;
      title: string;
    };
    ResourceLeaseItemResponse: {
      acquired_at: string;
      expires_at: string;
      fencing_token: number;
      holder_parent_run_id?: string | null;
      holder_root_run_id: string;
      holder_run_id: string;
      holder_step_execution_id: string;
      id: string;
      resource_class: string;
      resource_uri: string;
    };
    ReturnLoopSpec: {
      behavior_actuel?: string | null;
      behavior_ia?: string | null;
      is_primary?: boolean;
      reentry_mode?: string;
      remarks_carried?: string | null;
      target_step_num: string;
      target_sub_step_id?: string | null;
      when_condition: string;
    };
    RevokeAutonomyContractRequest: {
      scope_path?: string;
    };
    RevokePassthroughTokenResponse: {
      connector_id: string;
      revoked?: boolean;
      trace_id: string;
    };
    RoleMatrixEntryResponse: {
      native_verbs: ("create" | "read" | "update" | "delete" | "execute" | "grant")[];
      natural_scope: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
      resource_permissions: Record<string, ("create" | "read" | "update" | "delete" | "execute" | "grant")[]>;
      role: "PLATFORM_ADMIN" | "SECOPS" | "BU_LEAD" | "TEAM_LEAD" | "ONTOLOGY_LEAD" | "CONTRIBUTOR" | "OBSERVER";
      secret_visibility: "WRITE_ONLY_NEVER_READABLE"; // pragma: allowlist secret
    };
    RoleMatrixResponse: {
      roles: (components["schemas"]["RoleMatrixEntryResponse"])[];
      secret_visibility_policy: "WRITE_ONLY_NEVER_READABLE"; // pragma: allowlist secret
      trace_id: string;
    };
    RolePermissionGrantResponse: {
      conditions: Record<string, unknown>;
      created_at_iso: string;
      effect: "ALLOW" | "DENY" | "INHERITANCE_BLOCK";
      granted_by_user_id?: string | null;
      hidden_when_unauthorized: boolean;
      id: string;
      inheritance_block: boolean;
      resource_kind?: "ALL" | "WORKFLOW" | "AGENT" | "DATASOURCE" | "CONNECTOR";
      scope_path: string;
      subject_id: string;
      subject_type: "USER" | "ROLE" | "SERVICE_PRINCIPAL";
      verb: "create" | "read" | "update" | "delete" | "execute" | "grant";
    };
    RunBlackboardStateResponse: {
      accumulated_root_cost_usd: number;
      active_snapshots: (components["schemas"]["BlackboardSnapshotSchemaItem"])[];
      human_anchors?: (components["schemas"]["HumanAnchorSignatureSchemaItem"])[];
      pending_arbitrations?: (components["schemas"]["HumanArbitrationRequestSchemaItem"])[];
      root_run_id: string;
      run_id: string;
      run_status?: string;
      step_executions: (components["schemas"]["StepExecutionSchemaItem"])[];
      trace_id: string;
    };
    RunLockManifestItem: {
      applied_override_keys: (string)[];
      effective_workflow_sha256: string;
      manifest_sha256: string;
      sources: (components["schemas"]["RunLockSourceTripletItem"])[];
      workflow_sha256: string;
      workflow_uri: string;
      workflow_version: string;
      workspace_id: string;
    };
    RunLockManifestReadResponse: {
      locked_at_iso?: string;
      manifest_sha256: string;
      pinned_packs?: (components["schemas"]["PinnedPackManifestSchema"])[];
      resolved_pack_slots?: (components["schemas"]["ResolvedPackSlotSchema"])[];
      run_id: string;
      trace_id: string;
      workflow_id?: string;
      workflow_slug?: string;
      workflow_version?: string;
      workspace_id: string;
    };
    RunLockSourceTripletItem: {
      alias: string;
      cas_key: string;
      resolved_version: string;
      scheme: string;
      sha256: string;
      uri: string;
    };
    RunMutationGuardCheckRequest: {
      action?: string;
    };
    RunMutationGuardCheckResponse: {
      access_mode: "CONTRIBUTOR_ACTION_REQUIRED" | "READ_ONLY_OBSERVER";
      allowed?: boolean;
      run_id: string;
      step_execution_id: string;
      trace_id: string;
    };
    RunPilotTicketToTechSpecRequest: {
      generator_model_family: string;
      judge_model_family: string;
      judge_sovereignty_tier?: "CLOUD_PUBLIC" | "EU_SOVEREIGN" | "ON_PREM_AIRGAPPED";
      run_override_uri?: string | null;
      ticket_key: string;
      ticket_summary: string;
      workspace_slug: string;
      workspace_sovereignty_tier?: "CLOUD_PUBLIC" | "EU_SOVEREIGN" | "ON_PREM_AIRGAPPED";
    };
    SaveWorkflowV2Request: {
      publish?: boolean;
      workflow: components["schemas"]["WorkflowDefinitionV2"];
    };
    SaveWorkflowV2Response: {
      forked_as_draft: boolean;
      workflow: components["schemas"]["WorkflowDefinitionV2"];
    };
    ScopeBudgetResponse: {
      created_at?: string | null;
      hard_stop_pct?: number;
      id: string;
      monthly_budget_usd: number;
      scope_id?: string | null;
      scope_type: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
      updated_at?: string | null;
      warning_threshold_pct?: number;
    };
    ScopeMutationCheckResponse: {
      access_mode: "CONTRIBUTOR_ACTION_REQUIRED" | "READ_ONLY_OBSERVER";
      allowed?: boolean;
      effective_role: "PLATFORM_ADMIN" | "SECOPS" | "BU_LEAD" | "BU_DIRECTOR" | "TEAM_LEAD" | "ONTOLOGY_LEAD" | "CONTRIBUTOR" | "GATE_REVIEWER" | "ONTOLOGY_STEWARD_L3" | "OBSERVER";
      trace_id: string;
      workspace_id: string;
    };
    ScopeNode: {
      access_mode?: "CONTRIBUTOR_ACTION_REQUIRED" | "READ_ONLY_OBSERVER";
      id: string;
      level: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
      name: string;
      parent_id?: string | null;
    };
    SecretInputPayload: {
      action?: "keep" | "set" | "clear";
      plaintext_value?: string | null;
    };
    SecretStatusResponse: {
      configured: boolean;
      fingerprint?: string | null;
      masked_hint?: string | null;
      updated_at: string;
      updated_by: string;
    };
    SetPackDraftMembersRequest: {
      members?: (components["schemas"]["PackDraftMemberInputSchema"])[];
    };
    SetWorkflowBaselineRequest: {
      manual_cost_usd: number;
      manual_time_minutes: number;
      scope_id?: string | null;
      target_ttm_reduction_pct?: number;
      workflow_definition_id: string;
    };
    ShellModuleItem: {
      contributor_badge_count?: number;
      enabled?: boolean;
      has_stale_warning?: boolean;
      icon: string;
      key: "cockpit" | "inbox" | "catalog" | "ontology" | "gates" | "finops" | "admin" | "bootstrap";
      order: number;
      route: string;
    };
    ShellNavigationResponse: {
      active_scope_id: string;
      human_profile: components["schemas"]["HumanProfileBadge"];
      modules: (components["schemas"]["ShellModuleItem"])[];
      scopes: (components["schemas"]["ScopeNode"])[];
      trace_id: string;
    };
    SignAutonomyContractRequest: {
      allowed_read_sources?: (string)[];
      allowed_write_actions?: (string)[];
      criticality?: "LOW_NON_CRITICAL" | "STANDARD" | "HIGH_CRITICAL";
      max_cost_per_run_usd?: number;
      post_hoc_sampling_rate?: number;
      scope_path?: string;
      service_principal_id: string;
      tie_break_policy?: "ONTOLOGY_AXIOM_FIRST" | "DEFER_AND_CONTINUE_WITH_ASSUMPTION" | "PAUSE_AND_ESCALATE";
      workflow_sha256?: string;
      workflow_version?: string;
    };
    SignedApprovalToken: {
      approved_at_utc: string;
      approver_user_id: string;
      broker_signature: string;
      payload_sha256: string;
      preview_id: string;
    };
    SignedApprovalTokenInput: {
      approved_at_utc: string;
      approver_user_id: string;
      broker_signature: string;
      payload_sha256: string;
      preview_id: string;
    };
    SkillItemResponse: {
      collision_pack_slugs?: (string)[];
      command_handle: string;
      enabled_in_workspace?: boolean;
      expected_output_format?: string;
      input_parameters?: (string)[];
      instructions: string;
      is_colliding?: boolean;
      name: string;
      objective: string;
      pack_slug?: string | null;
      qualified_ref?: string;
      resolution_tier?: "WORKSPACE_OVERRIDE" | "WORKSPACE_PACK" | "SYSTEM_PACK";
      sha256?: string;
      skill_id: string;
      slug: string;
      source_pack_key?: string | null;
      uri: string;
      version?: string;
      visibility_scope?: "PRIVATE" | "TEAM" | "PACK";
    };
    SseEventEnvelopeResponse: {
      channel: string;
      dispatch_latency_ms: number;
      event_id: string;
      event_name: string;
      payload?: Record<string, unknown>;
      published_at_iso: string;
      run_id: string;
      step_execution_id: string;
      workspace_id: string;
    };
    SshDeployKeyResponse: {
      ssh_key_fingerprint: string;
      ssh_public_key: string;
      target_id: string;
      trace_id: string;
      updated_at_iso?: string | null;
    };
    StageJiraActionRequest: {
      action_type: "create_issue" | "update_issue" | "add_comment" | "transition_issue";
      fields_payload?: Record<string, unknown>;
      issue_key?: string | null;
      project_alias: string;
      run_id: string;
      step_execution_id: string;
      summary: string;
      target_transition?: string | null;
      workspace_id: string;
    };
    StageJiraActionResponse: {
      draft_artifact_jsonb: Record<string, unknown>;
      staged_action: components["schemas"]["StagedJiraActionItemSchema"];
      trace_id: string;
    };
    StagedJiraActionItemSchema: {
      action_type: "create_issue" | "update_issue" | "add_comment" | "transition_issue";
      executed_issue_key?: string | null;
      fields_payload: Record<string, unknown>;
      idempotency_key: string;
      issue_key: string | null;
      project_alias: string;
      project_key: string;
      provenance_run_lock_sha256?: string | null;
      provenance_run_lock_uri?: string | null;
      replayed_from_cache?: boolean;
      run_id: string;
      staged_action_id: string;
      status: "STAGED" | "EXECUTED";
      step_execution_id: string;
      summary: string;
      target_transition: string | null;
      workspace_id: string;
    };
    StagedJiraActionListResponse: {
      actions: (components["schemas"]["StagedJiraActionItemSchema"])[];
      trace_id: string;
    };
    StarlarkEvaluationResponse: {
      elapsed_ms: number;
      llm_tokens_consumed: number;
      passed: boolean;
      staged_effects: (components["schemas"]["StarlarkStagedEffectSchema"])[];
      steps_executed: number;
      verdicts: (components["schemas"]["StarlarkVerdictSchema"])[];
    };
    StarlarkStagedEffectSchema: {
      action_type: string;
      payload: Record<string, unknown>;
      staged_only: boolean;
      target_uri: string;
    };
    StarlarkVerdictSchema: {
      message_fr: string;
      rule_id: string;
      status: "PASS" | "FAIL";
    };
    StartAutonomousRunRequest: {
      actions?: (components["schemas"]["AutonomousActionInput"])[];
      agentic_score?: number;
      criticality?: "LOW_NON_CRITICAL" | "STANDARD" | "HIGH_CRITICAL";
      deterministic_passed?: boolean;
      estimated_cost_usd?: number;
      fact_verification_score?: number;
      force_post_hoc_sample?: boolean;
      help_article_lang?: "fr" | "en";
      help_article_markdown?: string | null;
      ontology_conflicts?: number;
      scope_path?: string;
      stale_warnings?: number;
    };
    StartReflexiveExecutionRequest: {
      actor_slug?: string;
      allow_sub_agent_delegation?: boolean;
      available_delegate_agents?: (string)[];
      effort_level?: components["schemas"]["EffortLevel"];
      effort_mode?: "standard" | "approfondi" | null;
      initial_resources?: (string)[];
      objective: string;
      requested_write_preview?: components["schemas"]["RequestedWritePreviewInput"] | null;
      run_in_background?: boolean;
      step_delay_ms?: number;
      workspace_id?: string | null;
    };
    StartWorkflowV2RunRequest: {
      auto_approve_checkpoints?: boolean;
      correction_remarks?: string | null;
      initial_resources?: (string)[];
      inputs?: Record<string, unknown>;
      iteration?: number;
      launch_metadata?: components["schemas"]["ProcessLaunchMetadataSpec"] | null;
      reentry_mode?: string;
      workflow_snapshot?: components["schemas"]["WorkflowCanvasGraphSpec"] | null;
      workspace_id?: string | null;
    };
    StepControlsPipeline: {
      delegated_to_step_num?: string | null;
      delegation_note?: string | null;
      deterministic?: (components["schemas"]["DeterministicControlSpec"])[];
      non_deterministic?: (components["schemas"]["NonDeterministicControlSpec"])[];
      sandbox_dry_run?: boolean;
      strategy?: components["schemas"]["GateExecutionStrategy"];
    };
    StepExecuteRequest: {
      author_type?: "HUMAN" | "AGENT";
      commit_immediately?: boolean;
      cost_usd?: number;
      divergence_note?: string | null;
      human_decision?: string | null;
      require_human_anchor?: boolean;
      run_id: string;
      simulated_divergence?: string | null;
      step_key: string;
    };
    StepExecuteResponse: {
      committed_snapshot?: components["schemas"]["BlackboardSnapshotSchemaItem"] | null;
      step_execution: components["schemas"]["StepExecutionSchemaItem"];
      trace_id: string;
    };
    StepExecutionSchemaItem: {
      attempt_count: number;
      child_run_id?: string | null;
      committed_snapshot_id?: string | null;
      cost_usd: number;
      draft_artifact: Record<string, unknown>;
      draft_cas_key?: string | null;
      execution_mode: "INTERACTIVE_COACHING" | "BACKGROUND_FAST_PATH" | "AUTONOMOUS_CONTRACT";
      hydrated_input_uris?: (string)[];
      id: string;
      max_agent_retries: number;
      run_id: string;
      status: "PENDING" | "WAITING_FOR_HUMAN_ANCHOR" | "EXECUTING_AGENT" | "WAITING_FOR_HUMAN_ARBITRATION" | "EVALUATING_GATES" | "WAITING_FOR_HUMAN_GATE" | "COMMITTED" | "CHALLENGED_REWIND" | "PAUSED_BUDGET_EXCEEDED" | "PAUSED_MAX_RETRIES" | "FAILED";
      step_execution_key: string;
      step_index: number;
      step_key: string;
      step_memlog?: (components["schemas"]["StepMemlogSchemaItem"])[];
      step_type: "AGENT" | "SKILL" | "SUB_WORKFLOW" | "HUMAN_TASK" | "HTTP_ACTION" | "POST_ACTION_VERIFICATION";
    };
    StepHumanResumeRequest: {
      decision: string;
    };
    StepHydrateRequest: {
      run_id: string;
      step_key: string;
    };
    StepHydrateResponse: {
      hydrated_context: components["schemas"]["HydratedStepContextSchemaItem"];
      trace_id: string;
    };
    StepMemlogSchemaItem: {
      details: string;
      entry_id: string;
      marker_type: string;
      source_uris?: (string)[];
      step_key: string;
      summary: string;
    };
    StepReplayRequest: {
      revised_section_payload?: Record<string, unknown> | null;
      sub_workflow_step_key?: string | null;
    };
    StepReplayResponse: {
      replay: components["schemas"]["StepReplayResultSchemaItem"];
      trace_id: string;
    };
    StepReplayResultSchemaItem: {
      new_active_snapshot_ids: (string)[];
      replayed_from_step_key: string;
      reused_upstream_snapshot_ids: (string)[];
      run_id: string;
      run_lock_sha256: string;
      sub_workflow_step_key?: string | null;
      superseded_snapshot_ids: (string)[];
      upstream_steps_reexecuted_count: number;
      upstream_tokens_consumed: number;
    };
    StudioDryRunRequest: {
      input_values?: Record<string, unknown>;
      preview_markdown_output?: string | null;
    };
    StudioDryRunResponse: {
      deterministic_structure_gate_passed: boolean;
      executed_steps: (string)[];
      external_writes_count: number;
      missing_markdown_sections: (string)[];
      revision_id: string;
      skipped_layers: (string)[];
      version: string;
      workflow_uri: string;
    };
    SubStepExecutionRecord: {
      artifact_pointer?: components["schemas"]["ClaimCheckPointer"] | null;
      codegraph_impact?: Record<string, unknown> | null;
      correction_remarks_applied?: string | null;
      human_actor_id?: string | null;
      idempotency_key: string;
      iteration: number;
      reflexive_execution_id?: string | null;
      status: "WAITING_CHECKPOINT" | "WAITING_WRITE_PREVIEW" | "WAITING_EXTERNAL_EVENT" | "COMPLETED" | "SKIPPED" | "CANCELLED";
      sub_step_id: string;
      sub_step_name: string;
      write_preview_card?: components["schemas"]["WritePreviewCard"] | null;
    };
    SubWorkflowLockSchemaItem: {
      applied_override_keys: (string)[];
      effective_workflow_sha256: string;
      nesting_depth: number;
      sources: (components["schemas"]["RunLockSourceTripletItem"])[];
      step_key: string;
      sub_workflow_locks?: (components["schemas"]["SubWorkflowLockSchemaItem"])[];
      workflow_sha256: string;
      workflow_uri: string;
      workflow_version: string;
    };
    SupervisedDatasourceItemResponse: {
      alias: string;
      execution_identity: string;
      freshness_ttl_days: number;
      id: string;
      role: string;
      scheme: string;
      tripartite_status: "ALIGNED" | "STALE_WARNING" | "INDEXING";
      uri: string;
      workspace_id: string;
      workspace_name: string;
    };
    SupervisedRunItemResponse: {
      access_mode: "CONTRIBUTOR_ACTION_REQUIRED" | "READ_ONLY_OBSERVER";
      blackboard_payload_masked?: boolean;
      blackboard_summary: string;
      budget_consumed_usd: number;
      claimed_by_display_name?: string | null;
      claimed_by_user_id?: string | null;
      current_step_id: string;
      current_step_key: string;
      execution_mode: "COACHING" | "FAST_PATH";
      run_id: string;
      status: "RUNNING" | "PAUSED_HUMAN_GATE" | "PAUSED_ARBITRATION" | "COMPLETED";
      title: string;
      workflow_key: string;
      workspace_id: string;
      workspace_name: string;
    };
    SurgicalExploreRequest: {
      end_line?: number;
      max_results?: number;
      primitive: components["schemas"]["SurgicalPrimitiveName"];
      query?: string;
      resource_uri?: string;
      start_line?: number;
      workspace_id?: string | null;
    };
    SurgicalExploreResponse: {
      check_label?: string | null;
      display_filename: string;
      end_line?: number | null;
      exists?: boolean;
      file_badge_code?: "M\u2193" | "Y" | "TS" | "PY" | "DOC" | "JSON" | "SQL";
      formatted_badge?: string;
      kind?: components["schemas"]["SurgicalPrimitiveName"];
      lines?: (components["schemas"]["SurgicalLineEntryItem"])[];
      outline?: (components["schemas"]["SurgicalOutlineNodeItem"])[];
      permission_request_hint?: string | null;
      redacted?: boolean;
      redacted_reason?: string | null;
      resource_uri: string;
      sha256?: string | null;
      snippets?: (components["schemas"]["SurgicalSnippetMatchItem"])[];
      start_line?: number | null;
      summary?: string;
      total_lines?: number;
      trace_id: string;
    };
    SurgicalInspectLinesResponse: {
      check_label?: string | null;
      display_filename: string;
      end_line?: number | null;
      exists?: boolean;
      file_badge_code?: "M\u2193" | "Y" | "TS" | "PY" | "DOC" | "JSON" | "SQL";
      formatted_badge?: string;
      kind?: components["schemas"]["SurgicalPrimitiveName"];
      lines?: (components["schemas"]["SurgicalLineEntryItem"])[];
      outline?: (components["schemas"]["SurgicalOutlineNodeItem"])[];
      permission_request_hint?: string | null;
      redacted?: boolean;
      redacted_reason?: string | null;
      resource_uri: string;
      sha256?: string | null;
      snippets?: (components["schemas"]["SurgicalSnippetMatchItem"])[];
      start_line?: number | null;
      summary?: string;
      total_lines?: number;
      trace_id: string;
    };
    SurgicalLineEntryItem: {
      content: string;
      line_number: number;
    };
    SurgicalOutlineNodeItem: {
      kind: string;
      level?: number;
      line_number: number;
      title: string;
    };
    SurgicalPrimitiveName: "check_resource_state" | "outline_resource_structure" | "search_workspace_snippets" | "inspect_resource_lines";
    SurgicalSnippetMatchItem: {
      display_filename: string;
      end_line: number;
      excerpt: string;
      file_badge_code?: "M\u2193" | "Y" | "TS" | "PY" | "DOC" | "JSON" | "SQL";
      line_anchor?: string;
      resource_uri: string;
      start_line: number;
    };
    SystemBootstrapRunItem: {
      execution_payload: Record<string, unknown>;
      gate_passed: boolean;
      gate_report: Record<string, unknown>;
      id: string;
      run_key: string;
      scope_level: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
      status: "COMPLETED" | "BLOCKED_BY_GATE" | "FAILED";
      target_org_unit_id?: string | null;
      target_workspace_id?: string | null;
      triggered_by_user_id: string;
      workflow_uri: string;
    };
    SystemBootstrapStateResponse: {
      is_model_orthogonal: boolean;
      llm_endpoints: (components["schemas"]["LlmModelEndpointItem"])[];
      onboarding_states: (components["schemas"]["UserOnboardingStateItem"])[];
      orthogonal_families: (string)[];
      runs: (components["schemas"]["SystemBootstrapRunItem"])[];
      trace_id: string;
      workflows: (components["schemas"]["SystemBootstrapWorkflowItem"])[];
    };
    SystemBootstrapWorkflowItem: {
      description: string;
      deterministic_gate_rules: (string)[];
      id: string;
      required_role: string;
      scope_level: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
      sha256: string;
      title: string;
      uri: string;
    };
    TaskNotificationItemResponse: {
      can_force_unclaim?: boolean;
      claimed_at?: string | null;
      claimed_by_display_name?: string | null;
      claimed_by_user_id?: string | null;
      created_at: string;
      id: string;
      lock_expires_at?: string | null;
      notification_type: "HUMAN_GATE" | "HUMAN_ARBITRATION" | "HUMAN_ANCHOR" | "UPSTREAM_CHALLENGE" | "PERMISSION_ALERT" | "STALE_WARNING" | "AUTONOMOUS_ESCALATION" | "POST_HOC_AUDIT_SAMPLE";
      peer_opacity?: number;
      presence_state: "UNCLAIMED" | "CLAIMED_BY_ME" | "CLAIMED_BY_PEER";
      run_id: string;
      scope_kind: "PERSONAL" | "TEAM";
      status: "OPEN" | "CLAIMED" | "RESOLVED";
      step_execution_id: string;
      step_key: string;
      summary: string;
      target_team_id?: string | null;
      target_user_id?: string | null;
      title: string;
      workspace_id: string;
    };
    TemporaryPasswordProvisionResponse: {
      account_id: string;
      display_name: string;
      email: string;
      must_change_password?: boolean;
      principal_id: string;
      temporary_password: string;
      trace_id: string;
    };
    TestBenchStepResultSchema: {
      detail_fr: string;
      status: "PASS" | "FAIL" | "WAITING_USER_PASSTHROUGH_TOKEN" | "SKIPPED";
      step_code: "1_NETWORK_TLS_ANTI_SSRF" | "2_AUTHENTICATION" | "3_CONTRACT_DISCOVERY" | "4_HOT_DRY_RUN";
      step_number: 1 | 2 | 3 | 4;
    };
    Tier2TddVerifyRequest: {
      buggy_files?: Record<string, string>;
      cas_readonly_dir?: string | null;
      max_memory_mb?: number;
      patched_files?: Record<string, string>;
      raise_on_failure?: boolean;
      run_id: string;
      step_key: string;
      test_files?: Record<string, string>;
      timeout_ms?: number;
      tools?: (string)[];
      workspace_id: string;
    };
    Tier2TddVerifyResponse: {
      container_cli_args: (string)[];
      duration_ms: number;
      green_tool_runs: (Record<string, unknown>)[];
      green_verified: boolean;
      passed: boolean;
      red_exit_code: number;
      red_reproduced: boolean;
      red_stdout: string;
      trace_id: string;
    };
    ToggleAgentGovernanceRequest: {
      enabled_in_workspace?: boolean | null;
      lifecycle_status?: "DRAFT" | "ACTIVE" | null;
      mcp_exposed?: boolean | null;
      thinking_level?: "simple" | "medium" | "complex" | "auto" | null;
      visibility_scope?: "PRIVATE" | "TEAM" | null;
    };
    TraceEventKind: "group_header" | "thought_delta" | "thought_completed" | "check_executed" | "file_analyzed" | "agent_delegated" | "write_preview_requested" | "answer_token_delta" | "status_working" | "loop_completed" | "loop_cancelled";
    TriggerDispatchResponse: {
      attempts?: number;
      dbos_workflow_id: string;
      dispatched: boolean;
      idempotency_key: string;
      outcome: "DISPATCHED" | "DUPLICATE_SUPPRESSED" | "SELF_TRIGGER_BLOCKED" | "CIRCUIT_OPEN" | "PAUSED" | "FAILED_FUNCTIONAL";
      reason?: string | null;
      run_id?: string | null;
      trace_id: string;
      trigger_id: string;
    };
    TriggerWorkspaceDatasourceSyncResponse: {
      datasource: components["schemas"]["WorkspaceDatasourceItemResponse"];
      trace_id: string;
    };
    TripartiteTraceEdgeSchemaItem: {
      edge_key: string;
      id: string;
      jira_issue_key?: string | null;
      relation_type: "DOCUMENTS" | "SPECIFIES" | "FIXES" | "BLOCKS" | "IMPLEMENTS_ISSUE" | "AFFECTS_CONCEPT";
      source_node_type: "CONFLUENCE_PAGE" | "JIRA_ISSUE" | "GIT_SYMBOL" | "GIT_COMMIT" | "ONTOLOGY_CONCEPT";
      source_uri: string;
      target_node_type: "CONFLUENCE_PAGE" | "JIRA_ISSUE" | "GIT_SYMBOL" | "GIT_COMMIT" | "ONTOLOGY_CONCEPT";
      target_uri: string;
      workspace_id: string;
    };
    TwoPassExtractionRequest: {
      existing_enterprise_terms?: Record<string, string>;
      raw_candidates?: (components["schemas"]["RawGlossaryCandidateInput"])[];
      trigger_type: "git_push" | "mr_pr" | "manual_sync" | "human_gate";
    };
    TwoPassExtractionResponse: {
      active_queue_candidates: (components["schemas"]["GlossaryCandidateSchema"])[];
      llm_calls_count: number;
      pass_1_deterministic_executed: boolean;
      pass_2_llm_batch_executed: boolean;
      purged_expired_ephemeral_count: number;
      top3_in_flow_prechecked: (components["schemas"]["GlossaryCandidateSchema"])[];
      trigger_type: "git_push" | "mr_pr" | "manual_sync" | "human_gate";
    };
    TwoSpeedSearchHitSchemaItem: {
      badge?: string | null;
      deep_link_uri: string;
      family: "FOLDERS_DISCUSSIONS" | "PROCESSES_EXECUTIONS" | "DELIVERABLES_ARTIFACTS" | "SOURCES_SNIPPETS" | "GLOSSARY_RULES" | "AGENTS_SKILLS" | "HELP_ACTIONS";
      highlight_duration_ms?: number;
      item_id: string;
      locked_top: boolean;
      opens_contextual_help_column?: boolean;
      score: number;
      screen_route: string;
      snippet: string;
      speed_tier: 1 | 2;
      title: string;
      workspace_id: string;
    };
    TwoSpeedSearchResponse: {
      hits: (components["schemas"]["TwoSpeedSearchHitSchemaItem"])[];
      query: string;
      scope: "SCREEN" | "WORKSPACE" | "ALL_WORKSPACES";
      speed1_llm_cost_usd: number;
      speed2_cache_hit: boolean;
      speed2_cache_ttl_seconds?: number;
      speed2_executed: boolean;
      speed2_redis_key?: string | null;
      trace_id?: string | null;
    };
    UpdateAgentSkillsRequest: {
      skill_ids?: (string)[];
    };
    UpdateConnectorQuotaRequest: {
      default_unit_name?: string | null;
      display_name?: string | null;
      fixed_cost_per_call_eur?: number;
      max_daily_calls?: number | null;
      max_monthly_cost_eur?: number | null;
      max_reported_cost_per_call_eur?: number;
      scope_id?: string | null;
      scope_type?: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
      service_kind?: string | null;
      unit_tariff_eur?: number;
      valuation_mode?: "NATIVE_TELEMETRY" | "FIXED_SCALE" | "VOLUMETRIC_ONLY";
    };
    UpdatePackDraftRequest: {
      author?: string | null;
      declared_slots?: (components["schemas"]["PackComposerSlotSchema"])[] | null;
      description?: string | null;
      license?: string | null;
      maintainers?: (string)[] | null;
      name?: string | null;
      quick_actions?: (components["schemas"]["PackComposerQuickActionSchema"])[] | null;
      version?: string | null;
    };
    UpdatePlatformAuthSettingsRequest: {
      auth_mode: "LOCAL" | "SSO";
      clear_oidc_client_secret?: boolean;
      oidc_client_id?: string | null;
      oidc_client_secret?: string | null;
      oidc_issuer_url?: string | null;
      oidc_redirect_uri?: string | null;
      oidc_scopes?: string;
      sso_button_label?: string | null;
      two_factor_mode?: "NONE" | "EMAIL_OTP" | "TOTP";
    };
    UpdateScopeBudgetRequest: {
      hard_stop_pct?: number;
      monthly_budget_usd: number;
      scope_id?: string | null;
      scope_type: "GLOBAL" | "BU" | "TEAM" | "WORKSPACE";
      warning_threshold_pct?: number;
    };
    UpdateUserLayerPreferencesRequest: {
      default_hat?: string;
      favorite_format?: "BULLETS_SUMMARY" | "STRUCTURED_SECTIONS" | "STEP_BY_STEP";
      personal_instructions?: string;
      response_tone?: "SYNTHETIC" | "BALANCED" | "DETAILED_CODE";
      workspace_id: string;
    };
    UpdateWorkflowTriggerRequest: {
      auto_help_on_publish?: boolean | null;
      cooldown_window_seconds?: number | null;
      cron_expr?: string | null;
      log_sink_query_text?: string | null;
      log_sink_service?: string | null;
      max_consecutive_failures?: number | null;
      max_daily_cost_usd?: number | null;
      max_runs_per_hour?: number | null;
      outbox_event_filter?: string | null;
      status?: "ACTIVE" | "PAUSED" | null;
      webhook_secret?: components["schemas"]["SecretInputPayload"] | null;
    };
    UpdateWorkspaceDatasourceRequest: {
      alias?: string | null;
      codegraph_auth_mode?: "SERVICE_ACCOUNT" | "WORKSPACE_LEAD_TOKEN" | null;
      codegraph_enabled?: boolean | null;
      codegraph_owner_user_id?: string | null;
      connector_id?: string | null;
      referent_user_id?: string | null;
      service_account_id?: string | null;
      source_nature?: "DOCUMENT_KB" | "WORK_TRACKER" | "SOURCE_CODE" | "RELATIONAL_SCHEMA" | null;
      sync_identity_mode?: "SERVICE_ACCOUNT" | "TEAM_REFERENT_USER" | null;
      sync_mode?: "WEBHOOK_PUSH" | "POLLING_24H" | null;
      target_ref?: string | null;
      target_scope?: string | null;
      uri?: string | null;
    };
    UpdateWorkspaceLayerSettingsRequest: {
      arbitration_policy?: "PAUSE_AND_ESCALATE" | "AUTO_RESOLVE_WITH_TRACE";
      default_checked_sources?: (string)[];
      mcp_expose_assistant?: boolean;
      recommended_agents?: (string)[];
      welcome_suggestions?: (string)[] | null;
      workspace_id: string;
      workspace_instructions: string;
    };
    UpdateWorkspaceLifecycleRequest: {
      lifecycle_phase: "RUN" | "BUILD" | "MIGRATION";
    };
    UpsertAgentRequest: {
      agent_id?: string | null;
      agent_kind?: "LOCAL" | "REMOTE_MCP_A2A" | null;
      allowed_rag_sources?: (string)[] | null;
      dialogue_mechanism?: "questionnaire_prealable" | "pause_par_bloc" | "direct" | null;
      enabled_in_workspace?: boolean | null;
      guardrails?: (string)[] | null;
      human_partner_role?: "PO_PM" | "ARCHITECT" | "TECH_LEAD" | "SECURITY_QA" | "ALL" | null;
      instructions: string;
      invocation_modes?: (string)[] | null;
      lifecycle_status?: "DRAFT" | "ACTIVE" | null;
      llm_model_tier?: "team_default" | "fast" | "deep" | "discovery" | null;
      max_tokens?: number | null;
      mcp_exposed?: boolean | null;
      mcp_tool_permissions?: Record<string, string> | null;
      name: string;
      ontology_views?: (string)[] | null;
      output_contract_format?: "markdown_structure" | "confluence_draft" | "jira_draft" | "gate_risk_json" | null;
      posture?: "PRODUCER" | "EVALUATOR_GATE" | null;
      prompt_ref?: string | null;
      remote_endpoint_url?: string | null;
      role_mission: string;
      skill_ids?: (string)[];
      source_pack_key?: string | null;
      temperature?: number | null;
      thinking_level?: "simple" | "medium" | "complex" | "auto";
      version?: string;
      visibility_scope?: "PRIVATE" | "TEAM" | "PACK" | null;
      write_preview_required?: boolean | null;
    };
    UpsertPassthroughTokenRequest: {
      external_author_login?: string | null;
      secret_value: string;
    };
    UpsertSkillRequest: {
      enabled_in_workspace?: boolean | null;
      expected_output_format?: string;
      input_parameters?: (string)[];
      instructions: string;
      name: string;
      objective: string;
      skill_id?: string | null;
      source_pack_key?: string | null;
      version?: string;
      visibility_scope?: "PRIVATE" | "TEAM" | "PACK" | null;
    };
    UpstreamChallengePreviewRequest: {
      challenge_reason: string;
      challenged_section_key?: string;
      target_profile_archetype?: "PM_BUSINESS" | "ARCHITECT" | "TECH_LEAD" | "DEVELOPER" | "SECOPS" | "EXECUTIVE";
      target_upstream_step_key: string;
    };
    UpstreamChallengePreviewResponse: {
      preview: components["schemas"]["UpstreamChallengePreviewSchemaItem"];
      trace_id: string;
    };
    UpstreamChallengePreviewSchemaItem: {
      challenge_reason: string;
      challenged_section_key: string;
      challenger_step_key: string;
      invalidated_artifact_sections: (string)[];
      invalidated_downstream_step_keys: (string)[];
      invalidated_ontology_axiom_keys: (string)[];
      preserved_upstream_step_keys: (string)[];
      run_id: string;
      target_profile_archetype: "PM_BUSINESS" | "ARCHITECT" | "TECH_LEAD" | "DEVELOPER" | "SECOPS" | "EXECUTIVE";
      target_upstream_step_key: string;
      translated_summary: string;
      upstream_tokens_saved: number;
    };
    UpstreamChallengeSchemaItem: {
      challenge_key: string;
      challenge_reason: string;
      challenged_section_key: string;
      challenger_step_key: string;
      created_by_user_id: string;
      id: string;
      invalidated_artifact_sections: (string)[];
      invalidated_downstream_step_keys: (string)[];
      invalidated_ontology_axiom_keys: (string)[];
      outbox_event_id: string;
      preserved_upstream_step_keys: (string)[];
      revised_artifact_version?: string | null;
      run_id: string;
      status: "OPEN" | "RESOLVED_REVISED" | "REPLAYED";
      target_profile_archetype: "PM_BUSINESS" | "ARCHITECT" | "TECH_LEAD" | "DEVELOPER" | "SECOPS" | "EXECUTIVE";
      target_upstream_step_key: string;
      translated_summary: string;
      workspace_id: string;
    };
    UpstreamChallengeSubmitRequest: {
      challenge_reason: string;
      challenged_section_key?: string;
      proposed_upstream_revision?: string | null;
      target_profile_archetype?: "PM_BUSINESS" | "ARCHITECT" | "TECH_LEAD" | "DEVELOPER" | "SECOPS" | "EXECUTIVE";
      target_upstream_step_key: string;
    };
    UpstreamChallengeSubmitResponse: {
      challenge: components["schemas"]["UpstreamChallengeSchemaItem"];
      preview: components["schemas"]["UpstreamChallengePreviewSchemaItem"];
      trace_id: string;
    };
    UserAccountOrgUnitItemResponse: {
      billing_enabled: boolean;
      id: string;
      is_lead?: boolean;
      name: string;
      slug: string;
      unit_type: string;
    };
    UserAccountProfileResponse: {
      billing_org_units: (components["schemas"]["UserAccountOrgUnitItemResponse"])[];
      display_name: string;
      email: string;
      principal_id: string;
      roles: (string)[];
      teams: (components["schemas"]["UserAccountOrgUnitItemResponse"])[];
      trace_id: string;
    };
    UserLayerPreferencesSchemaItem: {
      default_hat: string;
      favorite_format: "BULLETS_SUMMARY" | "STRUCTURED_SECTIONS" | "STEP_BY_STEP";
      personal_instructions: string;
      response_tone: "SYNTHETIC" | "BALANCED" | "DETAILED_CODE";
      sha256: string;
      user_id: string;
      workspace_id: string;
    };
    UserMeResponse: {
      auth_mode: "OIDC" | "LOCAL" | "HYBRID";
      consolidated_finops_usd: number;
      display_name: string;
      email: string;
      human_profile_archetype: string;
      id: string;
      modules: Record<string, boolean>;
      must_change_password?: boolean;
      org_units: (components["schemas"]["OrgUnitTreeItem"])[];
      platform_role: "PLATFORM_ADMIN" | "SECOPS" | "BU_LEAD" | "BU_DIRECTOR" | "TEAM_LEAD" | "ONTOLOGY_LEAD" | "CONTRIBUTOR" | "GATE_REVIEWER" | "ONTOLOGY_STEWARD_L3" | "OBSERVER";
      primary_org_unit_id: string;
      roles?: (string)[];
      totp_enabled: boolean;
      trace_id: string;
      transverse_groups: (string)[];
      workspaces: (components["schemas"]["WorkspaceSummaryItem"])[];
    };
    UserOnboardingStateItem: {
      assigned_role: "PLATFORM_ADMIN" | "SECOPS" | "BU_LEAD" | "BU_DIRECTOR" | "TEAM_LEAD" | "ONTOLOGY_LEAD" | "CONTRIBUTOR" | "GATE_REVIEWER" | "ONTOLOGY_STEWARD_L3" | "OBSERVER";
      human_profile_archetype: string;
      id: string;
      init_user_completed: boolean;
      invited_by_user_id?: string | null;
      linked_connectors: (string)[];
      org_unit_id: string;
      user_email: string;
      user_id?: string | null;
      workspace_ids: (string)[];
    };
    UserPassthroughConnectorItemResponse: {
      auth_mode: "OAUTH2_PASSTHROUGH" | "PERSONAL_ACCESS_TOKEN" | "OIDC_FEDERATION" | "SERVICE_SECRET" | "SSH_DEPLOY_KEY";
      base_url: string;
      connected: boolean;
      connector_id: string;
      connector_kind: "GITHUB" | "GITLAB" | "JIRA" | "CONFLUENCE" | "OIDC_SSO" | "S3_OBJECT_STORE" | "SMTP_MAIL";
      connector_name: string;
      external_author_login?: string | null;
      secret_status: components["schemas"]["ConnectorSecretStatusResponse"];
    };
    UserPassthroughTokensListResponse: {
      items: (components["schemas"]["UserPassthroughConnectorItemResponse"])[];
      trace_id: string;
    };
    UserPreferencesResponse: {
      assistant_behavior_redirect_uri: string;
      assistant_tone: "balanced" | "concise" | "detailed";
      auto_open_contextual_help: boolean;
      default_assistant_hat: string;
      default_hat: string;
      locale: "fr" | "en";
      notifications_enabled: boolean;
      personal_instructions: string;
      theme: "light" | "dark" | "system";
      trace_id?: string | null;
      user_id: string;
    };
    UserPreferencesUpdateRequest: {
      assistant_tone?: "balanced" | "concise" | "detailed" | null;
      auto_open_contextual_help?: boolean | null;
      default_assistant_hat?: string | null;
      default_hat?: string | null;
      locale?: "fr" | "en" | null;
      notifications_enabled?: boolean | null;
      personal_instructions?: string | null;
      theme?: "light" | "dark" | "system" | null;
    };
    UserProfileSummaryResponse: {
      current_streak_days: number;
      display_name: string;
      email: string;
      handle: string;
      led_business_units?: (string)[];
      led_teams?: (string)[];
      longest_streak_days: number;
      member_teams?: (string)[];
      ontology_business_units?: (string)[];
      peak_daily_tokens: number;
      popular_items?: (components["schemas"]["PopularUsageItemResponse"])[];
      primary_role: string;
      roles?: (string)[];
      total_tokens: number;
      trace_id: string;
      user_id: string;
    };
    ValidateFencedWriteRequest: {
      fencing_token: number;
      payload?: Record<string, unknown>;
      resource_uri: string;
    };
    ValidateFencedWriteResponse: {
      fencing_token: number;
      payload?: Record<string, unknown>;
      resource_class: string;
      resource_uri: string;
      status: "COMMITTED_FENCED";
      trace_id: string;
    };
    ValidateHelpArticleRequest: {
      extra_allowed_routes?: (string)[];
      known_glossary_terms?: (string)[];
      lang?: "fr" | "en";
      markdown_text: string;
    };
    ValidateHelpArticleResponse: {
      article_id: string;
      bound_routes_valid: boolean;
      elapsed_ms: number;
      glossary_and_zero_secret_valid: boolean;
      lang: "fr" | "en";
      passed: boolean;
      ui_components_and_sections_valid: boolean;
      violations: (string)[];
    };
    ValueStreamMapSpec: {
      agents_catalog?: Record<string, Record<string, unknown>>;
      guiding_principle: string;
      id: string;
      knowledge_foundation?: Record<string, string>;
      nodes: (unknown)[];
      opportunities?: Record<string, Record<string, string>>;
      pack_id: string;
      phases: (Record<string, string>)[];
      slug: string;
      source_note: string;
      subtitle: string;
      title: string;
      tools_note?: string;
    };
    VerifyLoginTwoFactorRequest: {
      challenge_token: string;
      code: string;
    };
    VsmListResponse: {
      items: (components["schemas"]["ValueStreamMapSpec"])[];
    };
    VsmPassageNodeSpec: {
      ai_assistable_scope: string;
      approver_rbac_roles?: (string)[];
      delegable_long_term: string;
      description: string;
      human_mandatory_rationale: string;
      id: string;
      node_type?: "passage";
      note?: string | null;
      phase_id: string;
      return_loops?: (components["schemas"]["ReturnLoopSpec"])[];
      short_title: string;
      sla_timeout_hours?: number;
      title: string;
    };
    VsmStepNodeSpec: {
      actor_actuel: string;
      actor_ia: string;
      actor_ia_short?: string | null;
      agent_ref?: string | null;
      badge_label?: string | null;
      controls?: components["schemas"]["StepControlsPipeline"];
      detail_markdown?: string;
      human_co_author?: string | null;
      humans_actuel?: (Record<string, string>)[];
      humans_ia?: (Record<string, string>)[];
      input_actuel: string;
      input_ia: string;
      input_ia_short?: string | null;
      interactions_actuel?: (Record<string, string>)[];
      interactions_ia?: (Record<string, string>)[];
      interactions_note?: string | null;
      linked_workflow_id?: string | null;
      node_type?: "step";
      num: string;
      opportunity_codes?: (string)[];
      output_actuel: string;
      output_ia: string;
      output_ia_short?: string | null;
      phase_id: string;
      platform_badge?: string | null;
      sub_step_ids?: (string)[];
      title: string;
      tools_actuel?: (string)[];
      tools_ia?: (string)[];
      validation_actuel: string;
      validation_ia: string;
      validation_ia_short?: string | null;
    };
    WelcomeSetupFirstAdminRequest: {
      bootstrap_token?: string | null;
      display_name: string;
      email: string;
      orcia_env?: string;
      password: string;
    };
    WelcomeSetupFirstAdminResponse: {
      access_token?: string | null;
      display_name: string;
      email: string;
      must_change_password?: boolean;
      orcia_env: string;
      platform_role: "PLATFORM_ADMIN";
      sql_lock_statement: string;
      trace_id: string;
      user_id: string;
    };
    WhatIfSimulationResponse: {
      canonical_term: string;
      concept_key: string;
      has_immutable_axiom_conflict: boolean;
      impacted_active_run_ids: (string)[];
      impacted_artifact_templates: (string)[];
      impacted_workflow_uris: (string)[];
      proposed_change: string;
      trace_id?: string | null;
      transitively_affected_concepts: (string)[];
    };
    WhatIfWorkspaceImpactItemResponse: {
      active_runs_count: number;
      breaking_norms: (string)[];
      impacted_workflows: (string)[];
      run_locks_untouched: boolean;
      workspace_key: string;
    };
    WizardAdvanceStepRequest: {
      actor_persona?: string;
      secret_input?: components["schemas"]["SecretInputPayload"] | null;
      step_back?: boolean;
      step_index?: number;
      step_payload?: Record<string, unknown>;
    };
    WizardSessionRequest: {
      actor_persona?: string;
      scope_id?: string;
      wizard_type?: "sdlc_tech_lead" | "ops_manager" | "secops_admin";
    };
    WizardSessionResponse: {
      completed_steps: (number)[];
      current_step_index: number;
      dbos_workflow_id: string;
      id: string;
      rag_reciprocity_verified: boolean;
      scope_id: string;
      state_jsonb: Record<string, unknown>;
      status: "IN_PROGRESS" | "COMPLETED" | "ABANDONED";
      total_steps: number;
      user_id: string;
      wizard_type: "sdlc_tech_lead" | "ops_manager" | "secops_admin";
    };
    WizardSessionsListResponse: {
      sessions: (components["schemas"]["WizardSessionResponse"])[];
      trace_id: string;
    };
    WizardStepBackRequest: {
      actor_persona?: string;
      step_index?: number;
      step_payload?: Record<string, unknown>;
    };
    WorkflowAsCodeDefinitionSchemaItem: {
      adaptive_gate_policy: "STRICT" | "STANDARD" | "FAST_TRACK";
      criticality: "LOW_NON_CRITICAL" | "STANDARD" | "HIGH_CRITICAL";
      datasources: (string)[];
      description: string;
      execution_regime: "INTERACTIVE_COACHING" | "BACKGROUND_FAST_PATH" | "AUTONOMOUS_CONTRACT";
      facts: (string)[];
      id: string;
      max_cost_usd: number;
      max_nesting_depth: number;
      mode: string;
      rules: (string)[];
      scalars: Record<string, string | number | boolean>;
      sha256: string;
      steps: (components["schemas"]["WorkflowStepSpecSchemaItem"])[];
      tie_break_policy: "ONTOLOGY_AXIOM_FIRST" | "DEFER_AND_CONTINUE_WITH_ASSUMPTION" | "PAUSE_AND_ESCALATE";
      title: string;
      uri: string;
      version: string;
      workspace_id?: string | null;
    };
    WorkflowBaselineResponse: {
      created_at?: string | null;
      id: string;
      manual_cost_usd: number;
      manual_time_minutes: number;
      scope_id?: string | null;
      target_ttm_reduction_pct?: number;
      workflow_definition_id: string;
    };
    WorkflowCanvasEdgeSpec: {
      id: string;
      source_id: string;
      source_port?: "out" | "error" | "pass" | "fail" | "loop_valid" | "loop_limit";
      target_id: string;
    };
    WorkflowCanvasGraphSpec: {
      edges?: (components["schemas"]["WorkflowCanvasEdgeSpec"])[];
      loop_containers?: (components["schemas"]["WorkflowCanvasLoopSpec"])[];
      nodes?: (components["schemas"]["WorkflowCanvasNodeSpec"])[];
      schema_version?: 1;
    };
    WorkflowCanvasLoopSpec: {
      id: string;
      max_attempts?: number;
      member_ids?: (string)[];
      node_id: string;
      remember_previous_rejections?: boolean;
      strategy?: components["schemas"]["GateExecutionStrategy"];
    };
    WorkflowCanvasNodeSpec: {
      config?: Record<string, unknown>;
      id: string;
      kind: "fixed_action" | "ai_action" | "fixed_rule" | "ai_judge" | "human_action" | "trial_zone";
      label?: string | null;
      source_control_id?: string | null;
      source_sub_step_id?: string | null;
      x?: number;
      y?: number;
    };
    WorkflowCognitiveMetricsSchema: {
      criticality: string;
      has_alert: boolean;
      human_gates_count: number;
      human_passes_count: number;
      median_review_duration_ms: number;
      quick_pass_rate: number;
      quick_passes_count: number;
      uncovered_drift_count: number;
      workflow_id: string;
      workflow_title: string;
    };
    WorkflowContract: {
      output_schema_uri?: string | null;
      parameters?: (components["schemas"]["ContractParameter"])[];
      required_markdown_sections?: (string)[];
    };
    WorkflowDefinitionResponseItem: {
      adaptive_gate_policy: "STRICT" | "STANDARD" | "FAST_TRACK";
      datasources: (string)[];
      description: string;
      facts: (string)[];
      id: string;
      lenses: (components["schemas"]["EvaluationLensItem"])[];
      rules: (string)[];
      scalars: Record<string, string | number | boolean>;
      sha256: string;
      source_format: "ORCIA" | "BMAD_PACK";
      steps: (components["schemas"]["WorkflowStepItem"])[];
      title: string;
      uri: string;
      version: string;
      workspace_id?: string | null;
    };
    WorkflowDefinitionV2: {
      allowed_delegate_agents?: (string)[];
      canvas_graph?: components["schemas"]["WorkflowCanvasGraphSpec"] | null;
      contract?: components["schemas"]["WorkflowContract"];
      controls?: components["schemas"]["StepControlsPipeline"];
      effort?: components["schemas"]["EffortLevel"];
      execution_mode?: components["schemas"]["ExecutionMode"];
      external_completion_event?: string | null;
      external_tool_label?: string | null;
      global_system_prompt_or_ref?: string | null;
      guardrails?: (string)[];
      id: string;
      knowledge_feedback_target_agent?: string | null;
      linked_vsm_step_nums?: (string)[];
      model_override?: string;
      orchestration_type?: components["schemas"]["ProcessOrchestrationType"];
      pack_id: string;
      reflexive_objective?: string | null;
      slug: string;
      status?: components["schemas"]["WorkflowLifecycleStatus"];
      sub_steps?: (components["schemas"]["DeterministicSubStepSpec"])[];
      title: string;
      version?: string;
    };
    WorkflowLifecycleStatus: "draft" | "validated_what_if" | "published" | "archived";
    WorkflowManifestRegisterRequest: {
      raw_manifest: string;
      workspace_id?: string | null;
    };
    WorkflowManifestRegisterResponse: {
      trace_id: string;
      workflow: components["schemas"]["WorkflowAsCodeDefinitionSchemaItem"];
    };
    WorkflowManifestValidateRequest: {
      raw_manifest: string;
      workspace_id?: string | null;
    };
    WorkflowManifestValidateResponse: {
      findings: (components["schemas"]["WorkflowValidationFindingSchemaItem"])[];
      resolved_max_nesting_depth: number;
      topological_order: (string)[];
      trace_id: string;
      valid: boolean;
      workflow?: components["schemas"]["WorkflowAsCodeDefinitionSchemaItem"] | null;
    };
    WorkflowRunInstantiateRequest: {
      execution_identity_mode?: "passthrough" | "service_principal";
      parent_run_id?: string | null;
      parent_step_execution_id?: string | null;
      trigger_id?: string | null;
      trigger_idempotency_key?: string | null;
      workflow_uri: string;
      workspace_id: string;
    };
    WorkflowRunInstantiateResponse: {
      run: components["schemas"]["WorkflowRunSchemaItem"];
      trace_id: string;
    };
    WorkflowRunSchemaItem: {
      budget_max_usd: number;
      criticality: "LOW_NON_CRITICAL" | "STANDARD" | "HIGH_CRITICAL";
      execution_identity_mode: "passthrough" | "service_principal";
      execution_regime: "INTERACTIVE_COACHING" | "BACKGROUND_FAST_PATH" | "AUTONOMOUS_CONTRACT";
      id: string;
      initiated_by_user_id?: string | null;
      nesting_depth: number;
      parent_run_id?: string | null;
      parent_step_execution_id?: string | null;
      root_run_id: string;
      run_key: string;
      run_lock: components["schemas"]["RecursiveRunLockManifestSchemaItem"];
      status: "INITIALIZED" | "RUNNING" | "WAITING_FOR_HUMAN_ARBITRATION" | "WAITING_FOR_HUMAN_GATE" | "PAUSED_CIRCUIT_BREAKER" | "PAUSED_BUDGET_EXCEEDED" | "PAUSED_MAX_RETRIES" | "PAUSED_AUTONOMOUS_ESCALATION" | "COMMITTED_AUTONOMOUS" | "KILL_SWITCH_STOPPED" | "COMPLETED" | "FAILED" | "ROLLED_BACK";
      trigger_id?: string | null;
      trigger_idempotency_key?: string | null;
      workflow_def_id: string;
      workflow_uri: string;
      workspace_id: string;
    };
    WorkflowStepItem: {
      human_authored_required: boolean;
      instructions: string;
      step_key: string;
      title: string;
    };
    WorkflowStepSpecSchemaItem: {
      agent_uri?: string | null;
      declares_intention: boolean;
      depends_on: (string)[];
      feedback_target_step_key?: string | null;
      human_authored_required: boolean;
      input_mapping: Record<string, string>;
      instructions: string;
      kb_uris: (string)[];
      line_number: number;
      max_agent_retries: number;
      output_mapping: Record<string, string>;
      policies?: (string)[];
      requires_human_gate: boolean;
      reverse_doc_from_code: boolean;
      skill_uri?: string | null;
      step_key: string;
      step_type: "AGENT" | "SKILL" | "SUB_WORKFLOW" | "HUMAN_TASK" | "HTTP_ACTION" | "POST_ACTION_VERIFICATION";
      sub_workflow_uri?: string | null;
      tags?: (string)[];
      template_key?: string | null;
      title: string;
      verification_window_seconds?: number | null;
      writes_code: boolean;
    };
    WorkflowTriggerListResponse: {
      items?: (components["schemas"]["WorkflowTriggerResponse"])[];
      trace_id: string;
      workflow_id: string;
      workspace_id: string;
    };
    WorkflowTriggerResponse: {
      auto_help_on_publish?: boolean;
      consecutive_failures?: number;
      contract_id?: string | null;
      cooldown_window_seconds: number;
      cron_expr?: string | null;
      id: string;
      last_fired_at_iso?: string | null;
      log_sink_query_text?: string | null;
      log_sink_service?: string | null;
      max_consecutive_failures: number;
      max_daily_cost_usd: number;
      max_runs_per_hour: number;
      outbox_event_filter?: string | null;
      service_principal_id?: string | null;
      status: "ACTIVE" | "PAUSED" | "CIRCUIT_OPEN";
      trigger_key: string;
      trigger_type: "WEBHOOK" | "LOG_SINK_ALERT" | "CRON" | "OUTBOX_EVENT" | "MANUAL_AUTONOMOUS";
      webhook_secret_status: components["schemas"]["SecretStatusResponse"];
      workflow_id: string;
      workspace_id: string;
    };
    WorkflowV2RunResponse: {
      run: components["schemas"]["BoundedWorkflowRunState"];
    };
    WorkflowValidationFindingSchemaItem: {
      field_path: string;
      line: number;
      message: string;
      rule_code: string;
    };
    WorkflowsV2ListResponse: {
      items: (components["schemas"]["WorkflowDefinitionV2"])[];
    };
    WorkspaceBootstrapInputItem: {
      name: string;
      notification_channel?: string;
      slug: string;
      visibility_mode?: "STANDARD" | "CONFIDENTIAL_RESTRICTED";
      workspace_ontology_terms?: (components["schemas"]["OntologyTermInputItem"])[];
      workspace_override_scalars?: Record<string, string | number | boolean>;
    };
    WorkspaceCreateRequest: {
      lifecycle_phase?: "BUILD" | "RUN" | "MIGRATION";
      name: string;
      owner_org_unit_id?: string | null;
      slug?: string | null;
      visibility_mode?: "STANDARD" | "CONFIDENTIAL_RESTRICTED" | "PRIVATE_USER";
    };
    WorkspaceCreateResponse: {
      access_mode: "CONTRIBUTOR_ACTION_REQUIRED" | "READ_ONLY_OBSERVER";
      access_origin: "DIRECT_TEAM" | "ROLLUP_PARENT" | "PARTNER_INVITE" | "GLOBAL_ADMIN";
      effective_role: "PLATFORM_ADMIN" | "SECOPS" | "BU_LEAD" | "BU_DIRECTOR" | "TEAM_LEAD" | "ONTOLOGY_LEAD" | "CONTRIBUTOR" | "GATE_REVIEWER" | "ONTOLOGY_STEWARD_L3" | "OBSERVER";
      finops_cost_usd?: number;
      id: string;
      lifecycle_phase: "BUILD" | "RUN" | "MIGRATION";
      name: string;
      owner_org_unit_id: string;
      owner_org_unit_name: string;
      slug: string;
      trace_id: string;
      visibility_mode: "STANDARD" | "CONFIDENTIAL_RESTRICTED" | "PRIVATE_USER";
    };
    WorkspaceDatasourceDeleteResponse: {
      datasource_id: string;
      deleted?: boolean;
      trace_id: string;
      workspace_id: string;
    };
    WorkspaceDatasourceItem: {
      alias: string;
      execution_identity: "passthrough" | "service_principal";
      freshness_ttl_days: number;
      id: string;
      role: string;
      scheme: string;
      uri: string;
      workspace_id: string;
    };
    WorkspaceDatasourceItemResponse: {
      alias: string;
      codegraph_auth_mode?: "SERVICE_ACCOUNT" | "WORKSPACE_LEAD_TOKEN";
      codegraph_enabled?: boolean;
      codegraph_head_sha?: string | null;
      codegraph_last_indexed_at_iso?: string | null;
      codegraph_owner_user_id?: string | null;
      codegraph_status?: "DISABLED" | "INDEXING" | "READY" | "PAUSED_REFERENT_RENEWAL_REQUIRED" | "ERROR";
      codegraph_status_reason?: string | null;
      connector_id?: string | null;
      created_at_iso: string;
      fingerprint_hash?: string | null;
      freshness_status?: "SYNCED" | "STALE" | "SYNC_ERROR" | "PENDING_INITIAL_SYNC" | "AWAITING_EMBEDDING_MODEL";
      id: string;
      last_probe_at_iso?: string | null;
      last_sync_at_iso?: string | null;
      referent_user_id?: string | null;
      scheme: string;
      service_account_id?: string | null;
      source_nature?: "DOCUMENT_KB" | "WORK_TRACKER" | "SOURCE_CODE" | "RELATIONAL_SCHEMA";
      ssh_key_fingerprint?: string | null;
      ssh_public_key?: string | null;
      sync_identity_mode?: "SERVICE_ACCOUNT" | "TEAM_REFERENT_USER";
      sync_mode?: "WEBHOOK_PUSH" | "POLLING_24H";
      sync_status?: "ACTIVE" | "PAUSED_REFERENT_RENEWAL_REQUIRED";
      sync_status_reason?: "REFERENT_LEFT_TEAM" | "REFERENT_ACCOUNT_DISABLED" | "REFERENT_TOKEN_MISSING" | null;
      target_ref?: string | null;
      target_scope?: string | null;
      uri: string;
      workspace_id: string;
    };
    WorkspaceDatasourcesListResponse: {
      items: (components["schemas"]["WorkspaceDatasourceItemResponse"])[];
      trace_id: string;
    };
    WorkspaceFiveTabsStateResponse: {
      active_waivers: (components["schemas"]["ExceptionWaiverResponse"])[];
      default_artifact_destination_uri: string;
      local_root_realpath: string | null;
      pending_glossary_candidates_count: number;
      sources: (components["schemas"]["WorkspaceSourceSummarySchema"])[];
      tabs: ("OVERVIEW" | "DOCUMENTS_SOURCES" | "DELIVERABLES_ARTIFACTS" | "GLOSSARY_RULES" | "MEMBERS_TEAM")[];
      workspace_id: string;
      workspace_slug: string;
    };
    WorkspaceGovernanceItemResponse: {
      access_mode: "CONTRIBUTOR_ACTION_REQUIRED" | "READ_ONLY_OBSERVER";
      blackboard_payload_masked?: boolean;
      finops_cost_usd?: number | null;
      lifecycle_phase: "RUN" | "BUILD" | "MIGRATION";
      name: string;
      owner_org_unit_id: string;
      slug: string;
      suggested_workflows: (string)[];
      visibility_mode: "STANDARD" | "CONFIDENTIAL_RESTRICTED";
      workspace_id: string;
    };
    WorkspaceLayerSettingsSchemaItem: {
      arbitration_policy: "PAUSE_AND_ESCALATE" | "AUTO_RESOLVE_WITH_TRACE";
      default_checked_sources: (string)[];
      mcp_endpoint_url: string;
      mcp_expose_assistant: boolean;
      mcp_frozen_by_upper_layer: boolean;
      mcp_frozen_origin?: "PLATFORM" | "TEAM" | null;
      mcp_ide_config_json: string;
      mcp_tool_name: string;
      recommended_agents: (string)[];
      sha256: string;
      welcome_suggestions: (string)[];
      workspace_id: string;
      workspace_instructions: string;
    };
    WorkspacePackItemResponse: {
      activated_at_iso?: string | null;
      activated_by?: string | null;
      archive_sha256: string;
      author?: string | null;
      bundle_id: string;
      bundle_kind: string;
      cas_object_key?: string | null;
      declared_slots?: (components["schemas"]["PackSlotSpec"])[];
      description?: string;
      is_active?: boolean;
      missing_datasource_slots?: (components["schemas"]["MissingDatasourceSlotItem"])[];
      missing_slots?: (string)[];
      name: string;
      pack_id: string;
      priority_order?: number | null;
      readiness_ok?: boolean;
      scope_id: string;
      scope_type: string;
      slot_bindings?: (components["schemas"]["WorkspacePackSlotBindingItemResponse"])[];
      slug: string;
      status: string;
      version: string;
    };
    WorkspacePackSlotBindingInputSchema: {
      connector_scheme?: string | null;
      slot_key: string;
      target_id?: string | null;
      target_kind: "UNBOUND" | "WORKSPACE_DATASOURCE" | "ENTERPRISE_CONNECTOR" | "INTERNAL";
    };
    WorkspacePackSlotBindingItemResponse: {
      bound_at_iso?: string;
      bound_by?: string;
      bound_connector_id?: string | null;
      bound_datasource_id?: string | null;
      connector_scheme?: string | null;
      id?: string;
      is_effective_bound?: boolean;
      pack_bundle_id?: string;
      pack_slug: string;
      slot_key: string;
      target_display_name?: string | null;
      target_enabled?: boolean;
      target_id?: string | null;
      target_kind: "UNBOUND" | "WORKSPACE_DATASOURCE" | "ENTERPRISE_CONNECTOR" | "INTERNAL";
      target_uri?: string | null;
      workspace_id: string;
    };
    WorkspacePacksListResponse: {
      packs: (components["schemas"]["WorkspacePackItemResponse"])[];
      trace_id: string;
      workspace_id: string;
    };
    WorkspacePatchRequest: {
      lifecycle_phase?: "BUILD" | "RUN" | "MIGRATION" | null;
      name?: string | null;
      visibility_mode?: "STANDARD" | "CONFIDENTIAL_RESTRICTED" | "PRIVATE_USER" | null;
    };
    WorkspacePatchResponse: {
      access_mode: "CONTRIBUTOR_ACTION_REQUIRED" | "READ_ONLY_OBSERVER";
      access_origin: "DIRECT_TEAM" | "ROLLUP_PARENT" | "PARTNER_INVITE" | "GLOBAL_ADMIN";
      effective_role: "PLATFORM_ADMIN" | "SECOPS" | "BU_LEAD" | "BU_DIRECTOR" | "TEAM_LEAD" | "ONTOLOGY_LEAD" | "CONTRIBUTOR" | "GATE_REVIEWER" | "ONTOLOGY_STEWARD_L3" | "OBSERVER";
      finops_cost_usd?: number;
      id: string;
      lifecycle_phase: "BUILD" | "RUN" | "MIGRATION";
      name: string;
      owner_org_unit_id: string;
      owner_org_unit_name: string;
      slug: string;
      trace_id: string;
      visibility_mode: "STANDARD" | "CONFIDENTIAL_RESTRICTED" | "PRIVATE_USER";
    };
    WorkspaceSourceSummarySchema: {
      access_mode: "READ_ONLY" | "READ_WRITE_TARGET";
      authority_role: "REFERENCE" | "ACTIVE";
      freshness_status?: "FRESH" | "STALE_WARNING" | "WAIVED";
      source_id: string;
      title: string;
      uri: string;
    };
    WorkspaceSpineBaselineSchemaItem: {
      allowed_dependencies: (string)[];
      content_sha256: string;
      human_anchor_signature: string;
      signed_by_user_id: string;
      spine_markdown: string;
      spine_version: string;
      status: "ADOPTED";
      workspace_id: string;
    };
    WorkspaceSummaryItem: {
      access_mode: "CONTRIBUTOR_ACTION_REQUIRED" | "READ_ONLY_OBSERVER";
      access_origin: "DIRECT_TEAM" | "ROLLUP_PARENT" | "PARTNER_INVITE" | "GLOBAL_ADMIN";
      datasources: (components["schemas"]["WorkspaceDatasourceItem"])[];
      datasources_count?: number;
      effective_role: "PLATFORM_ADMIN" | "SECOPS" | "BU_LEAD" | "BU_DIRECTOR" | "TEAM_LEAD" | "ONTOLOGY_LEAD" | "CONTRIBUTOR" | "GATE_REVIEWER" | "ONTOLOGY_STEWARD_L3" | "OBSERVER";
      finops_cost_usd?: number | null;
      id: string;
      is_personal?: boolean;
      lifecycle_phase?: "BUILD" | "RUN" | "MIGRATION";
      name: string;
      owner_org_unit_id: string;
      slug: string;
      visibility_mode: "STANDARD" | "CONFIDENTIAL_RESTRICTED" | "PRIVATE_USER";
    };
    WorkspacesListResponse: {
      consolidated_finops_usd: number;
      trace_id: string;
      workspaces: (components["schemas"]["WorkspaceSummaryItem"])[];
    };
    WritableScopeOptionItem: {
      label: string;
      level: "1_ENTERPRISE" | "2_DOMAIN" | "3_TEAM" | "3_WORKSPACE" | "4_WORKSPACE" | "4_RUN_EPHEMERAL";
      scope_id: string;
    };
    WritePreviewCard: {
      action_summary: string;
      connector_type: string;
      diff_or_payload_preview: Record<string, unknown>;
      payload_sha256: string;
      preview_id?: string;
      target_resource_uri: string;
    };
    orcia_api__schemas__ontology_and_rag__WhatIfSimulationRequest: {
      concept_key: string;
      proposed_change: string;
    };
    orcia_api__schemas__process_studio_v2__WhatIfSimulationRequest: {
      sample_artifact_markdown?: string | null;
      sample_inputs?: Record<string, unknown>;
    };
  };
}

export interface paths {
  "/api/v1/_e2e/evict-memory-caches": {
    post: {
      responses: {
        200: components["schemas"]["EvictMemoryCachesResponse"];
      };
    };
  };
  "/api/v1/admin/mcp-apps": {
    get: {
      responses: {
        200: components["schemas"]["AdminMcpAppListResponse"];
      };
    };
  };
  "/api/v1/admin/mcp-apps/pin": {
    delete: {
      responses: {
        200: Record<string, unknown>;
      };
    };
    post: {
      responses: {
        200: components["schemas"]["PinnedMcpAppResponse"];
      };
    };
  };
  "/api/v1/admin/outbox/replays": {
    post: {
      responses: {
        200: components["schemas"]["OutboxReplayResponse"];
      };
    };
  };
  "/api/v1/agents-and-skills": {
    get: {
      responses: {
        200: components["schemas"]["AgentsAndSkillsListResponse"];
      };
    };
  };
  "/api/v1/agents-and-skills/agents": {
    post: {
      responses: {
        200: components["schemas"]["AgentItemResponse"];
      };
    };
  };
  "/api/v1/agents-and-skills/agents/{agent_id}": {
    delete: {
      responses: {
        200: components["schemas"]["DeleteSkillOrAgentResponse"];
      };
    };
  };
  "/api/v1/agents-and-skills/agents/{agent_id}/duplicate": {
    post: {
      responses: {
        200: components["schemas"]["AgentItemResponse"];
      };
    };
  };
  "/api/v1/agents-and-skills/agents/{agent_id}/execute": {
    post: {
      responses: {
        200: components["schemas"]["ExecuteAgentResponse"];
      };
    };
  };
  "/api/v1/agents-and-skills/agents/{agent_id}/governance": {
    patch: {
      responses: {
        200: components["schemas"]["AgentItemResponse"];
      };
    };
  };
  "/api/v1/agents-and-skills/agents/{agent_id}/skills": {
    patch: {
      responses: {
        200: components["schemas"]["AgentItemResponse"];
      };
    };
  };
  "/api/v1/agents-and-skills/resolve": {
    get: {
      responses: {
        200: components["schemas"]["ResolveAgentOrSkillResponse"];
      };
    };
  };
  "/api/v1/agents-and-skills/skills": {
    post: {
      responses: {
        200: components["schemas"]["SkillItemResponse"];
      };
    };
  };
  "/api/v1/agents-and-skills/skills/{skill_id}": {
    delete: {
      responses: {
        200: components["schemas"]["DeleteSkillOrAgentResponse"];
      };
    };
  };
  "/api/v1/agents-and-skills/skills/{skill_id}/execute": {
    post: {
      responses: {
        200: components["schemas"]["ExecuteSkillResponse"];
      };
    };
  };
  "/api/v1/assistant/folders": {
    post: {
      responses: {
        200: components["schemas"]["AssistantFolderSchemaItem"];
      };
    };
  };
  "/api/v1/assistant/folders/{folder_id}/launch-process": {
    post: {
      responses: {
        200: components["schemas"]["LaunchProcessFromFolderResponse"];
      };
    };
  };
  "/api/v1/assistant/folders/{folder_id}/share": {
    post: {
      responses: {
        200: components["schemas"]["ConfigureFolderSharingResponse"];
      };
    };
  };
  "/api/v1/assistant/governance": {
    get: {
      responses: {
        200: components["schemas"]["AssistantGovernanceViewResponse"];
      };
    };
  };
  "/api/v1/assistant/governance/mode-a/user": {
    put: {
      responses: {
        200: components["schemas"]["UserLayerPreferencesSchemaItem"];
      };
    };
  };
  "/api/v1/assistant/governance/mode-a/workspace": {
    put: {
      responses: {
        200: components["schemas"]["WorkspaceLayerSettingsSchemaItem"];
      };
    };
  };
  "/api/v1/assistant/threads": {
    post: {
      responses: {
        200: components["schemas"]["AssistantThreadSchemaItem"];
      };
    };
  };
  "/api/v1/assistant/threads/{thread_id}/messages": {
    get: {
      responses: {
        200: components["schemas"]["AssistantThreadMessagesListResponse"];
      };
    };
  };
  "/api/v1/assistant/turns": {
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/assistant/turns/active": {
    get: {
      responses: {
        200: components["schemas"]["AssistantActiveTurnsListResponse"];
      };
    };
  };
  "/api/v1/assistant/turns/{turn_id}/approve": {
    post: {
      responses: {
        200: components["schemas"]["AssistantTurnApproveResponse"];
      };
    };
  };
  "/api/v1/assistant/turns/{turn_id}/feedback": {
    post: {
      responses: {
        200: components["schemas"]["AssistantTurnFeedbackResponse"];
      };
    };
  };
  "/api/v1/assistant/turns/{turn_id}/stop": {
    post: {
      responses: {
        200: components["schemas"]["ActiveBackgroundTurnStatusResponse"];
      };
    };
  };
  "/api/v1/assistant/turns/{turn_id}/stream": {
    get: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/assistant/turns/{turn_id}/synthesize-now": {
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/assistant/workspaces/{workspace_id}/overview": {
    get: {
      responses: {
        200: components["schemas"]["AssistantWorkspaceOverviewResponse"];
      };
    };
  };
  "/api/v1/audit/ledger": {
    get: {
      responses: {
        200: components["schemas"]["AuditLedgerPageResponse"];
      };
    };
  };
  "/api/v1/audit/ledger/{run_id}/export": {
    get: {
      responses: {
        200: components["schemas"]["AuditExportResponse"];
      };
    };
  };
  "/api/v1/audit/ledger/{run_id}/provenance": {
    get: {
      responses: {
        200: components["schemas"]["AuditProvenanceSummaryResponse"];
      };
    };
  };
  "/api/v1/auth/change-password": {
    post: {
      responses: {
        200: components["schemas"]["ChangePasswordResponse"];
      };
    };
  };
  "/api/v1/auth/login/local": {
    post: {
      responses: {
        200: components["schemas"]["AuthTokenResponse"];
      };
    };
  };
  "/api/v1/auth/login/resend-2fa": {
    post: {
      responses: {
        200: components["schemas"]["ResendLoginTwoFactorResponse"];
      };
    };
  };
  "/api/v1/auth/login/verify-2fa": {
    post: {
      responses: {
        200: components["schemas"]["AuthTokenResponse"];
      };
    };
  };
  "/api/v1/auth/logout": {
    post: {
      responses: {
        200: components["schemas"]["LogoutResponse"];
      };
    };
  };
  "/api/v1/auth/me": {
    get: {
      responses: {
        200: components["schemas"]["UserMeResponse"];
      };
    };
  };
  "/api/v1/auth/oidc/authorize": {
    get: {
      responses: {
        200: components["schemas"]["OidcAuthorizeUrlResponse"];
      };
    };
  };
  "/api/v1/auth/oidc/callback": {
    post: {
      responses: {
        200: components["schemas"]["AuthTokenResponse"];
      };
    };
  };
  "/api/v1/auth/passthrough-credentials": {
    post: {
      responses: {
        200: components["schemas"]["PassthroughSecretMetadataResponse"];
      };
    };
  };
  "/api/v1/auth/public-config": {
    get: {
      responses: {
        200: components["schemas"]["PublicAuthConfigResponse"];
      };
    };
  };
  "/api/v1/auth/refresh": {
    post: {
      responses: {
        200: components["schemas"]["AuthTokenResponse"];
      };
    };
  };
  "/api/v1/auth/session": {
    get: {
      responses: {
        200: components["schemas"]["AuthSessionBootstrapResponse"];
      };
    };
  };
  "/api/v1/autonomous-runs": {
    get: {
      responses: {
        200: components["schemas"]["AutonomousRunsListResponse"];
      };
    };
  };
  "/api/v1/bootstrap/accostage-status": {
    get: {
      responses: {
        200: components["schemas"]["AccostageStatusResponse"];
      };
    };
  };
  "/api/v1/bootstrap/init-datasource": {
    post: {
      responses: {
        200: components["schemas"]["InitDatasourceResponse"];
      };
    };
  };
  "/api/v1/bootstrap/init-existing-project": {
    post: {
      responses: {
        200: components["schemas"]["InitExistingProjectResponse"];
      };
    };
  };
  "/api/v1/bootstrap/init-organization": {
    post: {
      responses: {
        200: components["schemas"]["InitOrganizationResponse"];
      };
    };
  };
  "/api/v1/bootstrap/init-skill": {
    post: {
      responses: {
        200: components["schemas"]["InitSkillResponse"];
      };
    };
  };
  "/api/v1/bootstrap/init-user": {
    post: {
      responses: {
        200: components["schemas"]["InitUserResponse"];
      };
    };
  };
  "/api/v1/bootstrap/init-workspace": {
    post: {
      responses: {
        200: components["schemas"]["InitWorkspaceResponse"];
      };
    };
  };
  "/api/v1/bootstrap/platform-setup-state": {
    get: {
      responses: {
        200: components["schemas"]["PlatformSetupStateResponse"] | components["schemas"]["PlatformSetupStatePublicResponse"];
      };
    };
    put: {
      responses: {
        200: components["schemas"]["PlatformSetupStateResponse"];
      };
    };
  };
  "/api/v1/bootstrap/state": {
    get: {
      responses: {
        200: components["schemas"]["SystemBootstrapStateResponse"];
      };
    };
  };
  "/api/v1/bootstrap/welcome-setup/first-admin": {
    post: {
      responses: {
        200: components["schemas"]["WelcomeSetupFirstAdminResponse"];
      };
    };
  };
  "/api/v1/bootstrap/welcome-setup/llm-test": {
    post: {
      responses: {
        200: components["schemas"]["LlmConnectionTestResponse"];
      };
    };
  };
  "/api/v1/bootstrap/welcome-setup/progressive-llm": {
    post: {
      responses: {
        200: components["schemas"]["AccostageStatusResponse"];
      };
    };
  };
  "/api/v1/cas/{sha256}": {
    get: {
      responses: {
        200: components["schemas"]["CasObjectResponse"];
      };
    };
  };
  "/api/v1/catalog/bmad-packs/import": {
    post: {
      responses: {
        200: components["schemas"]["BmadSkillPackImportResponse"];
      };
    };
  };
  "/api/v1/catalog/instructions/{instruction_id}": {
    delete: {
      responses: {
        200: components["schemas"]["GuardedEntityDeleteResponse"];
      };
    };
  };
  "/api/v1/catalog/items": {
    get: {
      responses: {
        200: components["schemas"]["CatalogItemsListResponse"];
      };
    };
  };
  "/api/v1/catalog/items/{resource_id}/promote": {
    post: {
      responses: {
        200: components["schemas"]["CatalogPromoteResponse"];
      };
    };
  };
  "/api/v1/catalog/resolve": {
    post: {
      responses: {
        200: components["schemas"]["CatalogUriResolveResponse"];
      };
    };
  };
  "/api/v1/catalog/resources/{resource_id}/inspect": {
    get: {
      responses: {
        200: components["schemas"]["CatalogResourceInspectionResponse"];
      };
    };
  };
  "/api/v1/catalog/resources/{resource_id}/source": {
    get: {
      responses: {
        200: components["schemas"]["CatalogResourceSourceResponse"];
      };
    };
  };
  "/api/v1/catalog/workflows/resolve-effective": {
    post: {
      responses: {
        200: components["schemas"]["EffectiveWorkflowResolveResponse"];
      };
    };
  };
  "/api/v1/control-center/command-palette": {
    get: {
      responses: {
        200: components["schemas"]["CommandPaletteSearchResponse"];
      };
    };
  };
  "/api/v1/control-center/overview": {
    get: {
      responses: {
        200: components["schemas"]["ControlCenterOverviewResponse"];
      };
    };
  };
  "/api/v1/control-center/runs/{run_id}/steps/{step_id}/mutate-check": {
    post: {
      responses: {
        200: components["schemas"]["RunMutationGuardCheckResponse"];
      };
    };
  };
  "/api/v1/control-center/workspaces/{workspace_id}/lifecycle": {
    patch: {
      responses: {
        200: components["schemas"]["WorkspaceGovernanceItemResponse"];
      };
    };
  };
  "/api/v1/events/stream": {
    get: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/executions/reflexive": {
    post: {
      responses: {
        200: components["schemas"]["ReflexiveExecutionSnapshotResponse"];
      };
    };
  };
  "/api/v1/executions/{execution_id}": {
    get: {
      responses: {
        200: components["schemas"]["ReflexiveExecutionSnapshotResponse"];
      };
    };
  };
  "/api/v1/executions/{execution_id}/approve-write": {
    post: {
      responses: {
        200: components["schemas"]["ReflexiveExecutionSnapshotResponse"];
      };
    };
  };
  "/api/v1/executions/{execution_id}/cancel": {
    post: {
      responses: {
        200: components["schemas"]["ReflexiveExecutionSnapshotResponse"];
      };
    };
  };
  "/api/v1/executions/{execution_id}/synthesize-now": {
    post: {
      responses: {
        200: components["schemas"]["ReflexiveExecutionSnapshotResponse"];
      };
    };
  };
  "/api/v1/executions/{execution_id}/trace-stream": {
    get: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/finops/baselines": {
    put: {
      responses: {
        200: components["schemas"]["WorkflowBaselineResponse"];
      };
    };
  };
  "/api/v1/finops/budgets": {
    put: {
      responses: {
        200: components["schemas"]["ScopeBudgetResponse"];
      };
    };
  };
  "/api/v1/finops/cognitive-impact": {
    get: {
      responses: {
        200: components["schemas"]["CognitiveImpactDashboardResponse"];
      };
    };
  };
  "/api/v1/finops/connectors/{connector_key}/quota": {
    put: {
      responses: {
        200: components["schemas"]["RemoteServiceTelemetryItemResponse"];
      };
    };
  };
  "/api/v1/finops/connectors/{connector_key}/reset-circuit": {
    post: {
      responses: {
        200: components["schemas"]["ResetCircuitBreakerResponse"];
      };
    };
  };
  "/api/v1/finops/dashboard": {
    get: {
      responses: {
        200: components["schemas"]["FinopsBreakdownResponse"];
      };
    };
  };
  "/api/v1/finops/gates/policy-recommendation/{recommendation_id}/apply": {
    post: {
      responses: {
        200: components["schemas"]["ApplyRecommendationResponse"];
      };
    };
  };
  "/api/v1/finops/remote-services": {
    get: {
      responses: {
        200: components["schemas"]["RemoteServicesListResponse"];
      };
    };
  };
  "/api/v1/gates/agentic/evaluate": {
    post: {
      responses: {
        200: components["schemas"]["AgenticGateEvaluateResponse"];
      };
    };
  };
  "/api/v1/gates/deterministic/evaluate": {
    post: {
      responses: {
        200: components["schemas"]["DeterministicGateEvaluateResponse"];
      };
    };
  };
  "/api/v1/gates/evaluations": {
    get: {
      responses: {
        200: components["schemas"]["GateEvaluationsListResponse"];
      };
    };
  };
  "/api/v1/gates/human/evaluate": {
    post: {
      responses: {
        200: components["schemas"]["HumanGateEvaluateResponse"];
      };
    };
  };
  "/api/v1/gates/human/evaluations": {
    get: {
      responses: {
        200: components["schemas"]["HumanGateEvaluationListResponse"];
      };
    };
  };
  "/api/v1/gates/human/{gate_evaluation_id}/chunks/{chunk_key}/decide": {
    post: {
      responses: {
        200: components["schemas"]["HumanGateChunkDecideResponse"];
      };
    };
  };
  "/api/v1/gates/human/{gate_evaluation_id}/finalize": {
    post: {
      responses: {
        200: components["schemas"]["HumanGateFinalizeResponse"];
      };
    };
  };
  "/api/v1/gates/human/{gate_evaluation_id}/inspect-hypotheses": {
    post: {
      responses: {
        200: components["schemas"]["HumanGateEvaluateResponse"];
      };
    };
  };
  "/api/v1/gates/sandbox/deployment-roles": {
    get: {
      responses: {
        200: components["schemas"]["DeploymentRolesListResponse"];
      };
    };
  };
  "/api/v1/gates/sandbox/tier2/tdd-verify": {
    post: {
      responses: {
        200: components["schemas"]["Tier2TddVerifyResponse"];
      };
    };
  };
  "/api/v1/health": {
    get: {
      responses: {
        200: components["schemas"]["HealthResponse"];
      };
    };
  };
  "/api/v1/help/publish": {
    post: {
      responses: {
        200: components["schemas"]["HelpArticleSchemaItem"];
      };
    };
  };
  "/api/v1/help/resolve": {
    get: {
      responses: {
        200: components["schemas"]["ContextualHelpResolveResponse"];
      };
    };
  };
  "/api/v1/help/rollback": {
    post: {
      responses: {
        200: components["schemas"]["HelpArticleSchemaItem"];
      };
    };
  };
  "/api/v1/help/{article_id}": {
    delete: {
      responses: {
        200: components["schemas"]["GuardedEntityDeleteResponse"];
      };
    };
  };
  "/api/v1/inbox/notifications": {
    get: {
      responses: {
        200: components["schemas"]["InboxNotificationListResponse"];
      };
    };
  };
  "/api/v1/jira/actions/commit": {
    post: {
      responses: {
        200: components["schemas"]["CommitStagedJiraActionResponse"];
      };
    };
  };
  "/api/v1/jira/actions/stage": {
    post: {
      responses: {
        200: components["schemas"]["StageJiraActionResponse"];
      };
    };
  };
  "/api/v1/jira/actions/staged": {
    get: {
      responses: {
        200: components["schemas"]["StagedJiraActionListResponse"];
      };
    };
  };
  "/api/v1/jira/jql/search": {
    post: {
      responses: {
        200: components["schemas"]["JiraJqlSearchResponse"];
      };
    };
  };
  "/api/v1/mcp/call": {
    post: {
      responses: {
        200: components["schemas"]["McpToolCallResponse"];
      };
    };
  };
  "/api/v1/mcp/exposure": {
    get: {
      responses: {
        200: components["schemas"]["McpExposureStateResponse"];
      };
    };
    put: {
      responses: {
        200: components["schemas"]["ExposedMcpAgentResponse"];
      };
    };
  };
  "/api/v1/mcp/spaces/{workspace_slug}/invoke": {
    post: {
      responses: {
        200: components["schemas"]["GovernedMcpInvokeResponse"];
      };
    };
  };
  "/api/v1/mcp/tools": {
    get: {
      responses: {
        200: components["schemas"]["McpToolsListResponse"];
      };
    };
  };
  "/api/v1/navigation/shell": {
    get: {
      responses: {
        200: components["schemas"]["ShellNavigationResponse"];
      };
    };
  };
  "/api/v1/ontology-rag/ontology/axioms/{axiom_id}": {
    delete: {
      responses: {
        200: components["schemas"]["GuardedEntityDeleteResponse"];
      };
    };
  };
  "/api/v1/ontology-rag/ontology/concepts": {
    get: {
      responses: {
        200: components["schemas"]["OntologyConceptsListResponse"];
      };
    };
    post: {
      responses: {
        200: components["schemas"]["OntologyConceptSchemaItem"];
      };
    };
  };
  "/api/v1/ontology-rag/ontology/concepts/{concept_id}": {
    delete: {
      responses: {
        200: components["schemas"]["GuardedEntityDeleteResponse"];
      };
    };
  };
  "/api/v1/ontology-rag/ontology/effective": {
    get: {
      responses: {
        200: components["schemas"]["OntologyResolveResponse"];
      };
    };
  };
  "/api/v1/ontology-rag/ontology/promote": {
    post: {
      responses: {
        200: components["schemas"]["OntologyPromotionProposalSchemaItem"];
      };
    };
  };
  "/api/v1/ontology-rag/ontology/promotions": {
    get: {
      responses: {
        200: components["schemas"]["OntologyPromotionsListResponse"];
      };
    };
    post: {
      responses: {
        200: components["schemas"]["OntologyPromotionProposalDetailItem"];
      };
    };
  };
  "/api/v1/ontology-rag/ontology/promotions/{proposal_id}/decide": {
    post: {
      responses: {
        200: components["schemas"]["OntologyPromotionDecideResponse"];
      };
    };
  };
  "/api/v1/ontology-rag/ontology/relations/{relation_id}": {
    delete: {
      responses: {
        200: components["schemas"]["GuardedEntityDeleteResponse"];
      };
    };
  };
  "/api/v1/ontology-rag/ontology/resolve": {
    post: {
      responses: {
        200: components["schemas"]["OntologyResolveResponse"];
      };
    };
  };
  "/api/v1/ontology-rag/ontology/what-if": {
    post: {
      responses: {
        200: components["schemas"]["WhatIfSimulationResponse"];
      };
    };
  };
  "/api/v1/ontology-rag/rag/index-db-ddl": {
    post: {
      responses: {
        200: components["schemas"]["KbDocumentSchemaItem"];
      };
    };
  };
  "/api/v1/ontology-rag/rag/search": {
    post: {
      responses: {
        200: components["schemas"]["HybridRagSearchResponse"];
      };
    };
  };
  "/api/v1/ontology-rag/state": {
    get: {
      responses: {
        200: components["schemas"]["OntologyAndRagStateResponse"];
      };
    };
  };
  "/api/v1/ontology-rag/tripartite/audit-doc-vs-code": {
    post: {
      responses: {
        200: components["schemas"]["DocVsCodeAuditResponse"];
      };
    };
  };
  "/api/v1/orchestration/runs/anchors/sign": {
    post: {
      responses: {
        200: components["schemas"]["HumanAnchorSignResponse"];
      };
    };
  };
  "/api/v1/orchestration/runs/fast-path-audit": {
    post: {
      responses: {
        200: components["schemas"]["BackgroundAuditRunResponse"];
      };
    };
  };
  "/api/v1/orchestration/runs/instantiate": {
    post: {
      responses: {
        200: components["schemas"]["WorkflowRunInstantiateResponse"];
      };
    };
  };
  "/api/v1/orchestration/runs/steps/execute": {
    post: {
      responses: {
        200: components["schemas"]["StepExecuteResponse"];
      };
    };
  };
  "/api/v1/orchestration/runs/steps/hydrate": {
    post: {
      responses: {
        200: components["schemas"]["StepHydrateResponse"];
      };
    };
  };
  "/api/v1/orchestration/runs/{run_id}/blackboard": {
    get: {
      responses: {
        200: components["schemas"]["RunBlackboardStateResponse"];
      };
    };
  };
  "/api/v1/orchestration/runs/{run_id}/steps/{step_key}/arbitration": {
    post: {
      responses: {
        200: components["schemas"]["HumanArbitrationCreateResponse"];
      };
    };
  };
  "/api/v1/orchestration/runs/{run_id}/steps/{step_key}/arbitration/resolve": {
    post: {
      responses: {
        200: components["schemas"]["HumanArbitrationResolveResponse"];
      };
    };
  };
  "/api/v1/orchestration/runs/{run_id}/steps/{step_key}/challenge": {
    post: {
      responses: {
        200: components["schemas"]["UpstreamChallengeSubmitResponse"];
      };
    };
  };
  "/api/v1/orchestration/runs/{run_id}/steps/{step_key}/challenge/preview": {
    post: {
      responses: {
        200: components["schemas"]["UpstreamChallengePreviewResponse"];
      };
    };
  };
  "/api/v1/orchestration/runs/{run_id}/steps/{step_key}/replay": {
    post: {
      responses: {
        200: components["schemas"]["StepReplayResponse"];
      };
    };
  };
  "/api/v1/orchestration/runs/{run_id}/steps/{step_key}/resume": {
    post: {
      responses: {
        200: components["schemas"]["StepExecuteResponse"];
      };
    };
  };
  "/api/v1/orchestration/state": {
    get: {
      responses: {
        200: components["schemas"]["OrchestrationSetupStateResponse"];
      };
    };
  };
  "/api/v1/orchestration/templates/compile": {
    post: {
      responses: {
        200: components["schemas"]["ArtifactTemplateCompileResponse"];
      };
    };
  };
  "/api/v1/orchestration/workflows/register": {
    post: {
      responses: {
        200: components["schemas"]["WorkflowManifestRegisterResponse"];
      };
    };
  };
  "/api/v1/orchestration/workflows/validate": {
    post: {
      responses: {
        200: components["schemas"]["WorkflowManifestValidateResponse"];
      };
    };
  };
  "/api/v1/org-units": {
    get: {
      responses: {
        200: components["schemas"]["OrgUnitsListResponse"];
      };
    };
    post: {
      responses: {
        200: components["schemas"]["OrgUnitResponse"];
      };
    };
  };
  "/api/v1/org-units/invite-user": {
    post: {
      responses: {
        200: components["schemas"]["OrgUnitInviteUserResponse"];
      };
    };
  };
  "/api/v1/org-units/known-users": {
    get: {
      responses: {
        200: components["schemas"]["KnownOrgUsersSearchResponse"];
      };
    };
  };
  "/api/v1/org-units/{org_unit_id}": {
    delete: {
      responses: {
        200: components["schemas"]["OrgUnitDeleteResponse"];
      };
    };
    patch: {
      responses: {
        200: components["schemas"]["OrgUnitResponse"];
      };
    };
  };
  "/api/v1/pack-builder/installed-packs": {
    get: {
      responses: {
        200: components["schemas"]["InstalledBusinessPackListResponse"];
      };
    };
  };
  "/api/v1/pack-builder/manifest": {
    get: {
      responses: {
        200: Record<string, unknown>;
      };
    };
  };
  "/api/v1/pack-builder/processes/certify-tool": {
    post: {
      responses: {
        200: components["schemas"]["CertifyPackToolResponse"];
      };
    };
  };
  "/api/v1/pack-builder/processes/create-pack": {
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/pack-builder/processes/evolve-what-if": {
    post: {
      responses: {
        200: components["schemas"]["EvolveBusinessPackWhatIfResponse"];
      };
    };
  };
  "/api/v1/pack-builder/processes/export-from-workspace": {
    post: {
      responses: {
        200: components["schemas"]["ExportFromWorkspaceToPackResponse"];
      };
    };
  };
  "/api/v1/pack-builder/processes/generate-and-attach-help": {
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/pack-builder/processes/validate-help-article": {
    post: {
      responses: {
        200: components["schemas"]["ValidateHelpArticleResponse"];
      };
    };
  };
  "/api/v1/packs": {
    get: {
      responses: {
        200: components["schemas"]["DeclarativePacksListResponse"];
      };
    };
  };
  "/api/v1/packs/composer": {
    get: {
      responses: {
        200: components["schemas"]["PackDraftListResponse"];
      };
    };
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/packs/composer/dna-mechanisms/{mechanism_id}": {
    delete: {
      responses: {
        200: components["schemas"]["GuardedEntityDeleteResponse"];
      };
    };
  };
  "/api/v1/packs/composer/{draft_id}": {
    delete: {
      responses: {
        200: components["schemas"]["PackDraftDeleteResponse"];
      };
    };
    get: {
      responses: {
        200: components["schemas"]["PackDraftDetailResponse"];
      };
    };
    patch: {
      responses: {
        200: components["schemas"]["PackDraftDetailResponse"];
      };
    };
  };
  "/api/v1/packs/composer/{draft_id}/export": {
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/packs/composer/{draft_id}/members": {
    put: {
      responses: {
        200: components["schemas"]["PackDraftDetailResponse"];
      };
    };
  };
  "/api/v1/packs/composer/{draft_id}/publish": {
    post: {
      responses: {
        200: components["schemas"]["PackDraftDetailResponse"];
      };
    };
  };
  "/api/v1/packs/export/{workspace_id}": {
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/packs/health": {
    get: {
      responses: {
        200: components["schemas"]["PacksConnectorHealthResponse"];
      };
    };
  };
  "/api/v1/packs/import": {
    post: {
      responses: {
        200: components["schemas"]["PackImportResponse"];
      };
    };
  };
  "/api/v1/packs/{bundle_id}": {
    delete: {
      responses: {
        200: components["schemas"]["PackDeleteResponse"];
      };
    };
  };
  "/api/v1/packs/{bundle_id}/export": {
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/permissions/broker/check-access": {
    post: {
      responses: {
        200: components["schemas"]["PermissionCheckResponse"];
      };
    };
  };
  "/api/v1/permissions/broker/policies/import-markdown": {
    post: {
      responses: {
        200: components["schemas"]["PermissionPolicyImportMarkdownResponse"];
      };
    };
  };
  "/api/v1/permissions/broker/policies/{policy_id}": {
    delete: {
      responses: {
        200: components["schemas"]["GuardedEntityDeleteResponse"];
      };
    };
  };
  "/api/v1/permissions/broker/state": {
    get: {
      responses: {
        200: components["schemas"]["PermissionBrokerStateResponse"];
      };
    };
  };
  "/api/v1/permissions/broker/tickets/{ticket_id}/action": {
    post: {
      responses: {
        200: components["schemas"]["PermissionTicketActionResponse"];
      };
    };
  };
  "/api/v1/ready": {
    get: {
      responses: {
        200: components["schemas"]["ReadinessResponse"];
      };
    };
  };
  "/api/v1/resource-leases/acquire": {
    post: {
      responses: {
        200: components["schemas"]["AcquireResourceLeasesResponse"];
      };
    };
  };
  "/api/v1/resource-leases/fenced-write": {
    post: {
      responses: {
        200: components["schemas"]["ValidateFencedWriteResponse"];
      };
    };
  };
  "/api/v1/runs/{run_id}": {
    get: {
      responses: {
        200: components["schemas"]["WorkflowV2RunResponse"];
      };
    };
  };
  "/api/v1/runs/{run_id}/budget-override": {
    post: {
      responses: {
        200: components["schemas"]["BudgetOverrideResponse"];
      };
    };
  };
  "/api/v1/runs/{run_id}/cancel": {
    post: {
      responses: {
        200: components["schemas"]["WorkflowV2RunResponse"];
      };
    };
  };
  "/api/v1/runs/{run_id}/emergency-stop": {
    post: {
      responses: {
        200: components["schemas"]["EmergencyStopResponse"];
      };
    };
  };
  "/api/v1/runs/{run_id}/hitl-signal": {
    post: {
      responses: {
        200: components["schemas"]["WorkflowV2RunResponse"];
      };
    };
  };
  "/api/v1/runs/{run_id}/invalidate-and-restore": {
    post: {
      responses: {
        200: components["schemas"]["InvalidateAndRestoreResponse"];
      };
    };
  };
  "/api/v1/runs/{run_id}/lock": {
    get: {
      responses: {
        200: components["schemas"]["RunLockManifestReadResponse"];
      };
    };
  };
  "/api/v1/runs/{run_id}/metadata": {
    patch: {
      responses: {
        200: components["schemas"]["WorkflowV2RunResponse"];
      };
    };
  };
  "/api/v1/runs/{run_id}/post-hoc-review": {
    post: {
      responses: {
        200: components["schemas"]["PostHocReviewResponse"];
      };
    };
  };
  "/api/v1/runs/{run_id}/steps/{step_id}/claim": {
    post: {
      responses: {
        200: components["schemas"]["ClaimTaskResponse"];
      };
    };
  };
  "/api/v1/search": {
    get: {
      responses: {
        200: components["schemas"]["TwoSpeedSearchResponse"];
      };
    };
  };
  "/api/v1/settings/ai-models/discover": {
    get: {
      responses: {
        200: components["schemas"]["AiModelDiscoveryResponse"];
      };
    };
    post: {
      responses: {
        200: components["schemas"]["AiModelDiscoveryResponse"];
      };
    };
  };
  "/api/v1/settings/ai-models/mappings": {
    get: {
      responses: {
        200: components["schemas"]["AiModelMappingsListResponse"];
      };
    };
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/settings/ai-models/mappings/{mapping_id}": {
    delete: {
      responses: {
        200: components["schemas"]["AiModelDeleteResponse"];
      };
    };
    patch: {
      responses: {
        200: components["schemas"]["AiModelMappingItemResponse"];
      };
    };
  };
  "/api/v1/settings/ai-models/mappings/{mapping_id}/delete-impact": {
    get: {
      responses: {
        200: components["schemas"]["AiModelDeleteImpactResponse"];
      };
    };
  };
  "/api/v1/settings/ai-models/mappings/{mapping_id}/test": {
    post: {
      responses: {
        200: components["schemas"]["AiModelTestResponse"];
      };
    };
  };
  "/api/v1/settings/ai-models/reindex-embeddings": {
    post: {
      responses: {
        200: components["schemas"]["RagReindexTriggerResponse"];
      };
    };
  };
  "/api/v1/settings/ai-models/reindex-status": {
    get: {
      responses: {
        200: components["schemas"]["RagReindexStatusResponse"];
      };
    };
  };
  "/api/v1/settings/ai-models/route": {
    post: {
      responses: {
        200: components["schemas"]["CognitiveRoutingOutcomeResponse"];
      };
    };
  };
  "/api/v1/settings/authentication": {
    get: {
      responses: {
        200: components["schemas"]["PlatformAuthSettingsResponse"];
      };
    };
    put: {
      responses: {
        200: components["schemas"]["PlatformAuthSettingsResponse"];
      };
    };
  };
  "/api/v1/settings/authentication/test-oidc": {
    post: {
      responses: {
        200: components["schemas"]["OidcDiscoveryTestResponse"];
      };
    };
  };
  "/api/v1/settings/connectors": {
    get: {
      responses: {
        200: components["schemas"]["EnterpriseConnectorsListResponse"];
      };
    };
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/settings/connectors/documents/{document_id}/verify-reciprocity": {
    post: {
      responses: {
        200: components["schemas"]["RagReciprocityResponse"];
      };
    };
  };
  "/api/v1/settings/connectors/ingest": {
    post: {
      responses: {
        200: components["schemas"]["DocumentIngestionResponse"];
      };
    };
  };
  "/api/v1/settings/connectors/test-and-discover": {
    post: {
      responses: {
        200: components["schemas"]["RemoteServiceTestAndDiscoverResponse"];
      };
    };
  };
  "/api/v1/settings/connectors/{connector_id}": {
    delete: {
      responses: {
        200: components["schemas"]["EnterpriseConnectorDeleteResponse"];
      };
    };
    patch: {
      responses: {
        200: components["schemas"]["EnterpriseConnectorItemResponse"];
      };
    };
  };
  "/api/v1/settings/connectors/{connector_id}/probe": {
    post: {
      responses: {
        200: components["schemas"]["GitProbeResponse"];
      };
    };
  };
  "/api/v1/settings/connectors/{connector_id}/ssh-key": {
    post: {
      responses: {
        200: components["schemas"]["SshDeployKeyResponse"];
      };
    };
  };
  "/api/v1/settings/connectors/{connector_id}/test-connection": {
    post: {
      responses: {
        200: components["schemas"]["ConnectorTestConnectionResponse"];
      };
    };
  };
  "/api/v1/settings/entries": {
    get: {
      responses: {
        200: (components["schemas"]["PlatformSettingResponse"])[];
      };
    };
    patch: {
      responses: {
        200: components["schemas"]["PlatformSettingResponse"];
      };
    };
  };
  "/api/v1/settings/iam/accounts": {
    get: {
      responses: {
        200: components["schemas"]["IamAccountsListResponse"];
      };
    };
    post: {
      responses: {
        200: components["schemas"]["IamAccountResponse"];
      };
    };
  };
  "/api/v1/settings/iam/accounts/{account_id}": {
    delete: {
      responses: {
        200: components["schemas"]["IamAccountDeleteResponse"];
      };
    };
    patch: {
      responses: {
        200: components["schemas"]["IamAccountResponse"];
      };
    };
  };
  "/api/v1/settings/iam/accounts/{account_id}/temporary-password": {
    post: {
      responses: {
        200: components["schemas"]["TemporaryPasswordProvisionResponse"];
      };
    };
  };
  "/api/v1/settings/iam/evaluate": {
    post: {
      responses: {
        200: components["schemas"]["ResourceDiscoveryResponse"];
      };
    };
  };
  "/api/v1/settings/iam/grants": {
    get: {
      responses: {
        200: (components["schemas"]["RolePermissionGrantResponse"])[];
      };
    };
    post: {
      responses: {
        200: (components["schemas"]["RolePermissionGrantResponse"])[];
      };
    };
  };
  "/api/v1/settings/iam/grants/{grant_id}": {
    delete: {
      responses: {
        200: components["schemas"]["GrantDeleteResponse"];
      };
    };
  };
  "/api/v1/settings/iam/role-matrix": {
    get: {
      responses: {
        200: components["schemas"]["RoleMatrixResponse"];
      };
    };
  };
  "/api/v1/sources/inspect-lines": {
    get: {
      responses: {
        200: components["schemas"]["SurgicalInspectLinesResponse"];
      };
    };
  };
  "/api/v1/sources/surgical-explore": {
    post: {
      responses: {
        200: components["schemas"]["SurgicalExploreResponse"];
      };
    };
  };
  "/api/v1/studio/revisions/{revision_id}/dry-run": {
    post: {
      responses: {
        200: components["schemas"]["StudioDryRunResponse"];
      };
    };
  };
  "/api/v1/tasks/{task_id}/claim": {
    post: {
      responses: {
        200: components["schemas"]["ClaimTaskResponse"];
      };
    };
  };
  "/api/v1/tasks/{task_id}/release": {
    post: {
      responses: {
        200: components["schemas"]["ClaimTaskResponse"];
      };
    };
  };
  "/api/v1/triggers/alerts": {
    post: {
      responses: {
        200: components["schemas"]["TriggerDispatchResponse"];
      };
    };
  };
  "/api/v1/users/me/account-profile": {
    get: {
      responses: {
        200: components["schemas"]["UserAccountProfileResponse"];
      };
    };
  };
  "/api/v1/users/me/mcp-tokens": {
    get: {
      responses: {
        200: components["schemas"]["McpPersonalTokenListResponse"];
      };
    };
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/users/me/mcp-tokens/{token_id}": {
    delete: {
      responses: {
        200: components["schemas"]["McpPersonalTokenMetadataItem"];
      };
    };
  };
  "/api/v1/users/me/passthrough-tokens": {
    get: {
      responses: {
        200: components["schemas"]["UserPassthroughTokensListResponse"];
      };
    };
  };
  "/api/v1/users/me/passthrough-tokens/{connector_id}": {
    delete: {
      responses: {
        200: components["schemas"]["RevokePassthroughTokenResponse"];
      };
    };
    put: {
      responses: {
        200: components["schemas"]["UserPassthroughConnectorItemResponse"];
      };
    };
  };
  "/api/v1/users/me/preferences": {
    get: {
      responses: {
        200: components["schemas"]["UserPreferencesResponse"];
      };
    };
    patch: {
      responses: {
        200: components["schemas"]["UserPreferencesResponse"];
      };
    };
  };
  "/api/v1/users/me/profile-summary": {
    get: {
      responses: {
        200: components["schemas"]["UserProfileSummaryResponse"];
      };
    };
  };
  "/api/v1/vsm": {
    get: {
      responses: {
        200: components["schemas"]["VsmListResponse"];
      };
    };
  };
  "/api/v1/vsm/{vsm_id}": {
    delete: {
      responses: {
        200: components["schemas"]["GuardedEntityDeleteResponse"];
      };
    };
    get: {
      responses: {
        200: components["schemas"]["ValueStreamMapSpec"];
      };
    };
  };
  "/api/v1/webhooks/datasources/{datasource_id}": {
    post: {
      responses: {
        200: components["schemas"]["DatasourceWebhookIngressResponse"];
      };
    };
  };
  "/api/v1/webhooks/jira/issue-updated": {
    post: {
      responses: {
        200: components["schemas"]["JiraIssueUpdatedWebhookResponse"];
      };
    };
  };
  "/api/v1/webhooks/triggers/{trigger_id}": {
    post: {
      responses: {
        200: components["schemas"]["TriggerDispatchResponse"];
      };
    };
  };
  "/api/v1/wizards": {
    get: {
      responses: {
        200: components["schemas"]["WizardSessionsListResponse"];
      };
    };
  };
  "/api/v1/wizards/demo-workspace": {
    post: {
      responses: {
        200: components["schemas"]["DemoWorkspaceProvisionResponse"];
      };
    };
  };
  "/api/v1/wizards/sessions": {
    post: {
      responses: {
        200: components["schemas"]["WizardSessionResponse"];
      };
    };
  };
  "/api/v1/wizards/sessions/{session_id}": {
    get: {
      responses: {
        200: components["schemas"]["WizardSessionResponse"];
      };
    };
  };
  "/api/v1/wizards/sessions/{session_id}/step-back": {
    post: {
      responses: {
        200: components["schemas"]["WizardSessionResponse"];
      };
    };
  };
  "/api/v1/wizards/sessions/{session_id}/steps": {
    post: {
      responses: {
        200: components["schemas"]["WizardSessionResponse"];
      };
    };
  };
  "/api/v1/workflows/v2": {
    get: {
      responses: {
        200: components["schemas"]["WorkflowsV2ListResponse"];
      };
    };
  };
  "/api/v1/workflows/v2/runs": {
    get: {
      responses: {
        200: components["schemas"]["ProcessPendingRunsListResponse"];
      };
    };
  };
  "/api/v1/workflows/v2/{workflow_id}": {
    delete: {
      responses: {
        200: components["schemas"]["GuardedEntityDeleteResponse"];
      };
    };
    get: {
      responses: {
        200: components["schemas"]["WorkflowDefinitionV2"];
      };
    };
    put: {
      responses: {
        200: components["schemas"]["SaveWorkflowV2Response"];
      };
    };
  };
  "/api/v1/workflows/v2/{workflow_id}/runs": {
    post: {
      responses: {
        200: components["schemas"]["WorkflowV2RunResponse"];
      };
    };
  };
  "/api/v1/workflows/v2/{workflow_id}/what-if": {
    post: {
      responses: {
        200: components["schemas"]["ImpactAssessmentResult"];
      };
    };
  };
  "/api/v1/workspaces": {
    get: {
      responses: {
        200: components["schemas"]["WorkspacesListResponse"];
      };
    };
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}": {
    patch: {
      responses: {
        200: components["schemas"]["WorkspacePatchResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/artifacts/external-rebase": {
    post: {
      responses: {
        200: components["schemas"]["ExternalRebaseResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/artifacts/resolve-destination": {
    post: {
      responses: {
        200: components["schemas"]["ResolvedArtifactDestinationResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/assistant/turns/{turn_id}/plugin-tool-call": {
    post: {
      responses: {
        200: components["schemas"]["PluginToolCallResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/autonomous-runs": {
    get: {
      responses: {
        200: components["schemas"]["AutonomousRunsListResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/codegraph/invoke": {
    post: {
      responses: {
        200: components["schemas"]["InvokeCodegraphToolResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/codegraph/tools": {
    get: {
      responses: {
        200: components["schemas"]["CodegraphToolsListResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/datasources": {
    get: {
      responses: {
        200: components["schemas"]["WorkspaceDatasourcesListResponse"];
      };
    };
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/datasources/reconcile-staleness": {
    post: {
      responses: {
        200: components["schemas"]["ReconcileWorkspaceStalenessResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/datasources/{datasource_id}": {
    delete: {
      responses: {
        200: components["schemas"]["WorkspaceDatasourceDeleteResponse"];
      };
    };
    patch: {
      responses: {
        200: components["schemas"]["WorkspaceDatasourceItemResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/datasources/{datasource_id}/probe": {
    post: {
      responses: {
        200: components["schemas"]["GitProbeResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/datasources/{datasource_id}/ssh-key": {
    post: {
      responses: {
        200: components["schemas"]["SshDeployKeyResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/datasources/{datasource_id}/sync": {
    post: {
      responses: {
        200: components["schemas"]["TriggerWorkspaceDatasourceSyncResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/dna-mechanisms": {
    get: {
      responses: {
        200: (components["schemas"]["GeneratedStarlarkMechanismResponse"])[];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/dna-mechanisms/compile": {
    post: {
      responses: {
        200: components["schemas"]["GeneratedStarlarkMechanismResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/dna-mechanisms/{mechanism_id}/activate": {
    post: {
      responses: {
        200: components["schemas"]["GeneratedStarlarkMechanismResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/dna-mechanisms/{mechanism_id}/evaluate": {
    post: {
      responses: {
        200: components["schemas"]["StarlarkEvaluationResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/exception-waivers": {
    get: {
      responses: {
        200: (components["schemas"]["ExceptionWaiverResponse"])[];
      };
    };
    post: {
      responses: {
        200: components["schemas"]["ExceptionWaiverResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/five-tabs": {
    get: {
      responses: {
        200: components["schemas"]["WorkspaceFiveTabsStateResponse"];
      };
    };
    put: {
      responses: {
        200: components["schemas"]["WorkspaceFiveTabsStateResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/glossary/extract-two-pass": {
    post: {
      responses: {
        200: components["schemas"]["TwoPassExtractionResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/glossary/promote-in-flow": {
    post: {
      responses: {
        200: components["schemas"]["InFlowPromotionResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/mcp-apps/resolve": {
    post: {
      responses: {
        200: components["schemas"]["ResolveMcpAppResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/mutations/check": {
    post: {
      responses: {
        200: components["schemas"]["ScopeMutationCheckResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/packs": {
    get: {
      responses: {
        200: components["schemas"]["WorkspacePacksListResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/packs/reorder": {
    put: {
      responses: {
        200: components["schemas"]["ReorderWorkspacePacksResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/packs/{bundle_id}/plugin-assets/{asset_sha256}": {
    get: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/packs/{slug}/activate": {
    post: {
      responses: {
        200: components["schemas"]["ActivateWorkspacePackResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/packs/{slug}/deactivate": {
    delete: {
      responses: {
        200: components["schemas"]["DeactivateWorkspacePackResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/packs/{slug}/slots": {
    put: {
      responses: {
        200: components["schemas"]["BindWorkspacePackSlotsResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/plugin-security-events": {
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/workflows/ticket-to-tech-spec": {
    post: {
      responses: {
        200: components["schemas"]["PilotWorkflowRunResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/autonomy-contract": {
    get: {
      responses: {
        200: components["schemas"]["AutonomyContractStateResponse"];
      };
    };
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/autonomy-contract/revoke": {
    post: {
      responses: {
        200: components["schemas"]["AutonomyContractResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/runs/autonomous": {
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/triggers": {
    get: {
      responses: {
        200: components["schemas"]["WorkflowTriggerListResponse"];
      };
    };
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/triggers/{trigger_id}": {
    delete: {
      responses: {
        200: components["schemas"]["DeleteWorkflowTriggerResponse"];
      };
    };
    patch: {
      responses: {
        200: components["schemas"]["WorkflowTriggerResponse"];
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/triggers/{trigger_id}/fire": {
    post: {
      responses: {
        200: unknown;
      };
    };
  };
  "/api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/triggers/{trigger_id}/reset-circuit": {
    post: {
      responses: {
        200: components["schemas"]["WorkflowTriggerResponse"];
      };
    };
  };
  "/ready": {
    get: {
      responses: {
        200: components["schemas"]["ReadinessResponse"];
      };
    };
  };
}

export type AccostageBlockedPrerequisiteItem = components["schemas"]["AccostageBlockedPrerequisiteItem"];
export type AccostageMilestoneItem = components["schemas"]["AccostageMilestoneItem"];
export type AccostageStatusResponse = components["schemas"]["AccostageStatusResponse"];
export type AcquireResourceLeasesRequest = components["schemas"]["AcquireResourceLeasesRequest"];
export type AcquireResourceLeasesResponse = components["schemas"]["AcquireResourceLeasesResponse"];
export type ActivateWorkspacePackRequest = components["schemas"]["ActivateWorkspacePackRequest"];
export type ActivateWorkspacePackResponse = components["schemas"]["ActivateWorkspacePackResponse"];
export type ActiveBackgroundTurnStatusResponse = components["schemas"]["ActiveBackgroundTurnStatusResponse"];
export type AdminMcpAppListResponse = components["schemas"]["AdminMcpAppListResponse"];
export type AgentItemResponse = components["schemas"]["AgentItemResponse"];
export type AgentTraceEvent = components["schemas"]["AgentTraceEvent"];
export type AgentTraceEventItem = components["schemas"]["AgentTraceEventItem"];
export type AgenticGateEvaluateRequest = components["schemas"]["AgenticGateEvaluateRequest"];
export type AgenticGateEvaluateResponse = components["schemas"]["AgenticGateEvaluateResponse"];
export type AgentsAndSkillsListResponse = components["schemas"]["AgentsAndSkillsListResponse"];
export type AiModelCreateRequest = components["schemas"]["AiModelCreateRequest"];
export type AiModelDeleteImpactResponse = components["schemas"]["AiModelDeleteImpactResponse"];
export type AiModelDeleteResponse = components["schemas"]["AiModelDeleteResponse"];
export type AiModelDiscoverRequest = components["schemas"]["AiModelDiscoverRequest"];
export type AiModelDiscoveryResponse = components["schemas"]["AiModelDiscoveryResponse"];
export type AiModelMappingItemResponse = components["schemas"]["AiModelMappingItemResponse"];
export type AiModelMappingsListResponse = components["schemas"]["AiModelMappingsListResponse"];
export type AiModelPatchRequest = components["schemas"]["AiModelPatchRequest"];
export type AiModelTestResponse = components["schemas"]["AiModelTestResponse"];
export type ApplyRecommendationResponse = components["schemas"]["ApplyRecommendationResponse"];
export type ApproveReflexiveWriteRequest = components["schemas"]["ApproveReflexiveWriteRequest"];
export type ArbitrationOptionSchemaItem = components["schemas"]["ArbitrationOptionSchemaItem"];
export type ArtifactTemplateCompileRequest = components["schemas"]["ArtifactTemplateCompileRequest"];
export type ArtifactTemplateCompileResponse = components["schemas"]["ArtifactTemplateCompileResponse"];
export type AssembledLayerPreviewSchemaItem = components["schemas"]["AssembledLayerPreviewSchemaItem"];
export type AssistantActiveTurnsListResponse = components["schemas"]["AssistantActiveTurnsListResponse"];
export type AssistantFolderSchemaItem = components["schemas"]["AssistantFolderSchemaItem"];
export type AssistantGovernanceViewResponse = components["schemas"]["AssistantGovernanceViewResponse"];
export type AssistantHistorySearchHitSchemaItem = components["schemas"]["AssistantHistorySearchHitSchemaItem"];
export type AssistantThreadMessageSchemaItem = components["schemas"]["AssistantThreadMessageSchemaItem"];
export type AssistantThreadMessagesListResponse = components["schemas"]["AssistantThreadMessagesListResponse"];
export type AssistantThreadSchemaItem = components["schemas"]["AssistantThreadSchemaItem"];
export type AssistantTurnAcceptedResponse = components["schemas"]["AssistantTurnAcceptedResponse"];
export type AssistantTurnApproveRequest = components["schemas"]["AssistantTurnApproveRequest"];
export type AssistantTurnApproveResponse = components["schemas"]["AssistantTurnApproveResponse"];
export type AssistantTurnCreateRequest = components["schemas"]["AssistantTurnCreateRequest"];
export type AssistantTurnFeedbackRequest = components["schemas"]["AssistantTurnFeedbackRequest"];
export type AssistantTurnFeedbackResponse = components["schemas"]["AssistantTurnFeedbackResponse"];
export type AssistantTurnSynthesizeNowResponse = components["schemas"]["AssistantTurnSynthesizeNowResponse"];
export type AssistantWorkspaceOverviewResponse = components["schemas"]["AssistantWorkspaceOverviewResponse"];
export type AttachedWorkspaceRefResponse = components["schemas"]["AttachedWorkspaceRefResponse"];
export type AuditExportResponse = components["schemas"]["AuditExportResponse"];
export type AuditLedgerEntrySchema = components["schemas"]["AuditLedgerEntrySchema"];
export type AuditLedgerPageResponse = components["schemas"]["AuditLedgerPageResponse"];
export type AuditProvenanceSummaryResponse = components["schemas"]["AuditProvenanceSummaryResponse"];
export type AuthSessionBootstrapResponse = components["schemas"]["AuthSessionBootstrapResponse"];
export type AuthTokenResponse = components["schemas"]["AuthTokenResponse"];
export type AutonomousActionInput = components["schemas"]["AutonomousActionInput"];
export type AutonomousGovernanceMetricsSchema = components["schemas"]["AutonomousGovernanceMetricsSchema"];
export type AutonomousRunExecutionResponse = components["schemas"]["AutonomousRunExecutionResponse"];
export type AutonomousRunSupervisionItemSchema = components["schemas"]["AutonomousRunSupervisionItemSchema"];
export type AutonomousRunsListResponse = components["schemas"]["AutonomousRunsListResponse"];
export type AutonomyContractResponse = components["schemas"]["AutonomyContractResponse"];
export type AutonomyContractStateResponse = components["schemas"]["AutonomyContractStateResponse"];
export type BackgroundAuditReportSchemaItem = components["schemas"]["BackgroundAuditReportSchemaItem"];
export type BackgroundAuditRunRequest = components["schemas"]["BackgroundAuditRunRequest"];
export type BackgroundAuditRunResponse = components["schemas"]["BackgroundAuditRunResponse"];
export type BindWorkspacePackSlotsRequest = components["schemas"]["BindWorkspacePackSlotsRequest"];
export type BindWorkspacePackSlotsResponse = components["schemas"]["BindWorkspacePackSlotsResponse"];
export type BlackboardSnapshotSchemaItem = components["schemas"]["BlackboardSnapshotSchemaItem"];
export type BmadSkillPackImportRequest = components["schemas"]["BmadSkillPackImportRequest"];
export type BmadSkillPackImportResponse = components["schemas"]["BmadSkillPackImportResponse"];
export type BmadSkillStepInputItem = components["schemas"]["BmadSkillStepInputItem"];
export type BoundedWorkflowRunState = components["schemas"]["BoundedWorkflowRunState"];
export type BudgetOverrideRequest = components["schemas"]["BudgetOverrideRequest"];
export type BudgetOverrideResponse = components["schemas"]["BudgetOverrideResponse"];
export type CancelWorkflowV2RunRequest = components["schemas"]["CancelWorkflowV2RunRequest"];
export type CasObjectResponse = components["schemas"]["CasObjectResponse"];
export type CatalogItemResponse = components["schemas"]["CatalogItemResponse"];
export type CatalogItemsListResponse = components["schemas"]["CatalogItemsListResponse"];
export type CatalogPromoteRequest = components["schemas"]["CatalogPromoteRequest"];
export type CatalogPromoteResponse = components["schemas"]["CatalogPromoteResponse"];
export type CatalogResourceInspectionResponse = components["schemas"]["CatalogResourceInspectionResponse"];
export type CatalogResourceSourceResponse = components["schemas"]["CatalogResourceSourceResponse"];
export type CatalogUriResolveRequest = components["schemas"]["CatalogUriResolveRequest"];
export type CatalogUriResolveResponse = components["schemas"]["CatalogUriResolveResponse"];
export type CertifyPackToolRequest = components["schemas"]["CertifyPackToolRequest"];
export type CertifyPackToolResponse = components["schemas"]["CertifyPackToolResponse"];
export type ChangePasswordRequest = components["schemas"]["ChangePasswordRequest"];
export type ChangePasswordResponse = components["schemas"]["ChangePasswordResponse"];
export type ChunkApprovalSchemaItem = components["schemas"]["ChunkApprovalSchemaItem"];
export type ClaimCheckPointer = components["schemas"]["ClaimCheckPointer"];
export type ClaimCheckPointerItem = components["schemas"]["ClaimCheckPointerItem"];
export type ClaimTaskRequest = components["schemas"]["ClaimTaskRequest"];
export type ClaimTaskResponse = components["schemas"]["ClaimTaskResponse"];
export type ClosureMissingDependencyResponse = components["schemas"]["ClosureMissingDependencyResponse"];
export type CodegraphActiveRepoResponse = components["schemas"]["CodegraphActiveRepoResponse"];
export type CodegraphToolItemResponse = components["schemas"]["CodegraphToolItemResponse"];
export type CodegraphToolsListResponse = components["schemas"]["CodegraphToolsListResponse"];
export type CognitiveImpactDashboardResponse = components["schemas"]["CognitiveImpactDashboardResponse"];
export type CognitiveRoutingOutcomeResponse = components["schemas"]["CognitiveRoutingOutcomeResponse"];
export type CommandPaletteEntryResponse = components["schemas"]["CommandPaletteEntryResponse"];
export type CommandPaletteSearchResponse = components["schemas"]["CommandPaletteSearchResponse"];
export type CommitStagedJiraActionRequest = components["schemas"]["CommitStagedJiraActionRequest"];
export type CommitStagedJiraActionResponse = components["schemas"]["CommitStagedJiraActionResponse"];
export type CompileStarlarkMechanismRequest = components["schemas"]["CompileStarlarkMechanismRequest"];
export type CompiledArtifactTemplateSchemaItem = components["schemas"]["CompiledArtifactTemplateSchemaItem"];
export type CompiledMarkdownChunkSchemaItem = components["schemas"]["CompiledMarkdownChunkSchemaItem"];
export type ConfigureAgentMcpExposureRequest = components["schemas"]["ConfigureAgentMcpExposureRequest"];
export type ConfigureFolderSharingRequest = components["schemas"]["ConfigureFolderSharingRequest"];
export type ConfigureFolderSharingResponse = components["schemas"]["ConfigureFolderSharingResponse"];
export type ConfigureWorkspaceTabsRequest = components["schemas"]["ConfigureWorkspaceTabsRequest"];
export type ConnectorHealthStatus = components["schemas"]["ConnectorHealthStatus"];
export type ConnectorRequirementHealthItemResponse = components["schemas"]["ConnectorRequirementHealthItemResponse"];
export type ConnectorSecretStatusResponse = components["schemas"]["ConnectorSecretStatusResponse"];
export type ConnectorTestConnectionResponse = components["schemas"]["ConnectorTestConnectionResponse"];
export type ContextualHelpPublishRequest = components["schemas"]["ContextualHelpPublishRequest"];
export type ContextualHelpResolveResponse = components["schemas"]["ContextualHelpResolveResponse"];
export type ContextualHelpRollbackRequest = components["schemas"]["ContextualHelpRollbackRequest"];
export type ContractParameter = components["schemas"]["ContractParameter"];
export type ControlCenterOverviewResponse = components["schemas"]["ControlCenterOverviewResponse"];
export type ControlMaturityStatus = components["schemas"]["ControlMaturityStatus"];
export type ConversationTurnMessageItem = components["schemas"]["ConversationTurnMessageItem"];
export type CreateAssistantThreadRequest = components["schemas"]["CreateAssistantThreadRequest"];
export type CreateBusinessPackRequest = components["schemas"]["CreateBusinessPackRequest"];
export type CreateBusinessPackResponse = components["schemas"]["CreateBusinessPackResponse"];
export type CreateOrUpdateAssistantFolderRequest = components["schemas"]["CreateOrUpdateAssistantFolderRequest"];
export type CreatePackDraftRequest = components["schemas"]["CreatePackDraftRequest"];
export type CreateWorkflowTriggerRequest = components["schemas"]["CreateWorkflowTriggerRequest"];
export type CreateWorkspaceDatasourceRequest = components["schemas"]["CreateWorkspaceDatasourceRequest"];
export type DatasourceWebhookIngressResponse = components["schemas"]["DatasourceWebhookIngressResponse"];
export type DbDdlIndexRequest = components["schemas"]["DbDdlIndexRequest"];
export type DeactivateWorkspacePackResponse = components["schemas"]["DeactivateWorkspacePackResponse"];
export type DeclarativeOverrideLayerResponse = components["schemas"]["DeclarativeOverrideLayerResponse"];
export type DeclarativePackSummaryResponse = components["schemas"]["DeclarativePackSummaryResponse"];
export type DeclarativePacksListResponse = components["schemas"]["DeclarativePacksListResponse"];
export type DelegateGrantRequest = components["schemas"]["DelegateGrantRequest"];
export type DeleteSkillOrAgentResponse = components["schemas"]["DeleteSkillOrAgentResponse"];
export type DeleteWorkflowTriggerResponse = components["schemas"]["DeleteWorkflowTriggerResponse"];
export type DemoWorkspaceProvisionResponse = components["schemas"]["DemoWorkspaceProvisionResponse"];
export type DeploymentRoleSchemaItem = components["schemas"]["DeploymentRoleSchemaItem"];
export type DeploymentRolesListResponse = components["schemas"]["DeploymentRolesListResponse"];
export type DeterministicControlExecutionRecord = components["schemas"]["DeterministicControlExecutionRecord"];
export type DeterministicControlSpec = components["schemas"]["DeterministicControlSpec"];
export type DeterministicGateEvaluateRequest = components["schemas"]["DeterministicGateEvaluateRequest"];
export type DeterministicGateEvaluateResponse = components["schemas"]["DeterministicGateEvaluateResponse"];
export type DeterministicSubStepSpec = components["schemas"]["DeterministicSubStepSpec"];
export type DiscoveredModelItem = components["schemas"]["DiscoveredModelItem"];
export type DiscoveredRemoteCapabilitySchema = components["schemas"]["DiscoveredRemoteCapabilitySchema"];
export type DnaChainNodeSchema = components["schemas"]["DnaChainNodeSchema"];
export type DnaChainPackSeedItemRequest = components["schemas"]["DnaChainPackSeedItemRequest"];
export type DocVsCodeAuditRequest = components["schemas"]["DocVsCodeAuditRequest"];
export type DocVsCodeAuditResponse = components["schemas"]["DocVsCodeAuditResponse"];
export type DocumentIngestionRequest = components["schemas"]["DocumentIngestionRequest"];
export type DocumentIngestionResponse = components["schemas"]["DocumentIngestionResponse"];
export type DuplicateAgentRequest = components["schemas"]["DuplicateAgentRequest"];
export type EffectiveWorkflowResolveRequest = components["schemas"]["EffectiveWorkflowResolveRequest"];
export type EffectiveWorkflowResolveResponse = components["schemas"]["EffectiveWorkflowResolveResponse"];
export type EffortLevel = components["schemas"]["EffortLevel"];
export type EligibleServicePrincipalItem = components["schemas"]["EligibleServicePrincipalItem"];
export type EmergencyStopRequest = components["schemas"]["EmergencyStopRequest"];
export type EmergencyStopResponse = components["schemas"]["EmergencyStopResponse"];
export type EnterpriseConnectorCreateRequest = components["schemas"]["EnterpriseConnectorCreateRequest"];
export type EnterpriseConnectorDeleteResponse = components["schemas"]["EnterpriseConnectorDeleteResponse"];
export type EnterpriseConnectorItemResponse = components["schemas"]["EnterpriseConnectorItemResponse"];
export type EnterpriseConnectorUpdateRequest = components["schemas"]["EnterpriseConnectorUpdateRequest"];
export type EnterpriseConnectorsListResponse = components["schemas"]["EnterpriseConnectorsListResponse"];
export type EvaluateResourceAccessRequest = components["schemas"]["EvaluateResourceAccessRequest"];
export type EvaluateStarlarkMechanismRequest = components["schemas"]["EvaluateStarlarkMechanismRequest"];
export type EvaluationLensItem = components["schemas"]["EvaluationLensItem"];
export type EvictMemoryCachesResponse = components["schemas"]["EvictMemoryCachesResponse"];
export type EvolveBusinessPackWhatIfRequest = components["schemas"]["EvolveBusinessPackWhatIfRequest"];
export type EvolveBusinessPackWhatIfResponse = components["schemas"]["EvolveBusinessPackWhatIfResponse"];
export type ExceptionWaiverResponse = components["schemas"]["ExceptionWaiverResponse"];
export type ExecuteAgentRequest = components["schemas"]["ExecuteAgentRequest"];
export type ExecuteAgentResponse = components["schemas"]["ExecuteAgentResponse"];
export type ExecuteSkillRequest = components["schemas"]["ExecuteSkillRequest"];
export type ExecuteSkillResponse = components["schemas"]["ExecuteSkillResponse"];
export type ExecuteTierRoutingRequest = components["schemas"]["ExecuteTierRoutingRequest"];
export type ExecutionMode = components["schemas"]["ExecutionMode"];
export type ExportFromWorkspaceToPackRequest = components["schemas"]["ExportFromWorkspaceToPackRequest"];
export type ExportFromWorkspaceToPackResponse = components["schemas"]["ExportFromWorkspaceToPackResponse"];
export type ExposedMcpAgentResponse = components["schemas"]["ExposedMcpAgentResponse"];
export type ExternalRebaseResponse = components["schemas"]["ExternalRebaseResponse"];
export type FinopsBreakdownResponse = components["schemas"]["FinopsBreakdownResponse"];
export type FinopsOverviewResponse = components["schemas"]["FinopsOverviewResponse"];
export type FinopsProcessItemResponse = components["schemas"]["FinopsProcessItemResponse"];
export type FinopsTierEffortItemResponse = components["schemas"]["FinopsTierEffortItemResponse"];
export type FireManualTriggerRequest = components["schemas"]["FireManualTriggerRequest"];
export type FolderShareGrantSchemaItem = components["schemas"]["FolderShareGrantSchemaItem"];
export type GateEvaluationSchemaItem = components["schemas"]["GateEvaluationSchemaItem"];
export type GateEvaluationsListResponse = components["schemas"]["GateEvaluationsListResponse"];
export type GateExecutionStrategy = components["schemas"]["GateExecutionStrategy"];
export type GatePipelineExecutionReport = components["schemas"]["GatePipelineExecutionReport"];
export type GatePolicyRecommendationSchema = components["schemas"]["GatePolicyRecommendationSchema"];
export type GenerateAndAttachHelpRequest = components["schemas"]["GenerateAndAttachHelpRequest"];
export type GenerateAndAttachHelpResponse = components["schemas"]["GenerateAndAttachHelpResponse"];
export type GeneratedStarlarkMechanismResponse = components["schemas"]["GeneratedStarlarkMechanismResponse"];
export type GitProbeRequest = components["schemas"]["GitProbeRequest"];
export type GitProbeResponse = components["schemas"]["GitProbeResponse"];
export type GlossaryCandidateSchema = components["schemas"]["GlossaryCandidateSchema"];
export type GovernedMcpInvokeRequest = components["schemas"]["GovernedMcpInvokeRequest"];
export type GovernedMcpInvokeResponse = components["schemas"]["GovernedMcpInvokeResponse"];
export type GrantDeleteResponse = components["schemas"]["GrantDeleteResponse"];
export type GuardedEntityDeleteResponse = components["schemas"]["GuardedEntityDeleteResponse"];
export type GuidanceStepItemResponse = components["schemas"]["GuidanceStepItemResponse"];
export type HealthResponse = components["schemas"]["HealthResponse"];
export type HelpArticleSchemaItem = components["schemas"]["HelpArticleSchemaItem"];
export type HitlSignalRequest = components["schemas"]["HitlSignalRequest"];
export type HumanAnchorSignRequest = components["schemas"]["HumanAnchorSignRequest"];
export type HumanAnchorSignResponse = components["schemas"]["HumanAnchorSignResponse"];
export type HumanAnchorSignatureSchemaItem = components["schemas"]["HumanAnchorSignatureSchemaItem"];
export type HumanArbitrationCreateRequest = components["schemas"]["HumanArbitrationCreateRequest"];
export type HumanArbitrationCreateResponse = components["schemas"]["HumanArbitrationCreateResponse"];
export type HumanArbitrationRequestSchemaItem = components["schemas"]["HumanArbitrationRequestSchemaItem"];
export type HumanArbitrationResolveRequest = components["schemas"]["HumanArbitrationResolveRequest"];
export type HumanArbitrationResolveResponse = components["schemas"]["HumanArbitrationResolveResponse"];
export type HumanGateChunkDecideRequest = components["schemas"]["HumanGateChunkDecideRequest"];
export type HumanGateChunkDecideResponse = components["schemas"]["HumanGateChunkDecideResponse"];
export type HumanGateEvaluateRequest = components["schemas"]["HumanGateEvaluateRequest"];
export type HumanGateEvaluateResponse = components["schemas"]["HumanGateEvaluateResponse"];
export type HumanGateEvaluationListResponse = components["schemas"]["HumanGateEvaluationListResponse"];
export type HumanGateEvaluationSchemaItem = components["schemas"]["HumanGateEvaluationSchemaItem"];
export type HumanGateFinalizeRequest = components["schemas"]["HumanGateFinalizeRequest"];
export type HumanGateFinalizeResponse = components["schemas"]["HumanGateFinalizeResponse"];
export type HumanProfileBadge = components["schemas"]["HumanProfileBadge"];
export type HybridRagHitSchemaItem = components["schemas"]["HybridRagHitSchemaItem"];
export type HybridRagSearchRequest = components["schemas"]["HybridRagSearchRequest"];
export type HybridRagSearchResponse = components["schemas"]["HybridRagSearchResponse"];
export type HydratedStepContextSchemaItem = components["schemas"]["HydratedStepContextSchemaItem"];
export type IamAccountCreateRequest = components["schemas"]["IamAccountCreateRequest"];
export type IamAccountDeleteResponse = components["schemas"]["IamAccountDeleteResponse"];
export type IamAccountPatchRequest = components["schemas"]["IamAccountPatchRequest"];
export type IamAccountResponse = components["schemas"]["IamAccountResponse"];
export type IamAccountsListResponse = components["schemas"]["IamAccountsListResponse"];
export type ImpactAssessmentResult = components["schemas"]["ImpactAssessmentResult"];
export type InFlowPromotionRequest = components["schemas"]["InFlowPromotionRequest"];
export type InFlowPromotionResponse = components["schemas"]["InFlowPromotionResponse"];
export type InboxNotificationListResponse = components["schemas"]["InboxNotificationListResponse"];
export type InferenceAttemptResponse = components["schemas"]["InferenceAttemptResponse"];
export type InitDatasourceRequest = components["schemas"]["InitDatasourceRequest"];
export type InitDatasourceResponse = components["schemas"]["InitDatasourceResponse"];
export type InitExistingProjectRequest = components["schemas"]["InitExistingProjectRequest"];
export type InitExistingProjectResponse = components["schemas"]["InitExistingProjectResponse"];
export type InitOrganizationRequest = components["schemas"]["InitOrganizationRequest"];
export type InitOrganizationResponse = components["schemas"]["InitOrganizationResponse"];
export type InitSkillRequest = components["schemas"]["InitSkillRequest"];
export type InitSkillResponse = components["schemas"]["InitSkillResponse"];
export type InitUserPassthroughSecretItem = components["schemas"]["InitUserPassthroughSecretItem"];
export type InitUserRequest = components["schemas"]["InitUserRequest"];
export type InitUserResponse = components["schemas"]["InitUserResponse"];
export type InitWorkspaceRequest = components["schemas"]["InitWorkspaceRequest"];
export type InitWorkspaceResponse = components["schemas"]["InitWorkspaceResponse"];
export type InstalledBusinessPackItemResponse = components["schemas"]["InstalledBusinessPackItemResponse"];
export type InstalledBusinessPackListResponse = components["schemas"]["InstalledBusinessPackListResponse"];
export type InvalidateAndRestoreRequest = components["schemas"]["InvalidateAndRestoreRequest"];
export type InvalidateAndRestoreResponse = components["schemas"]["InvalidateAndRestoreResponse"];
export type InvokeCodegraphToolRequest = components["schemas"]["InvokeCodegraphToolRequest"];
export type InvokeCodegraphToolResponse = components["schemas"]["InvokeCodegraphToolResponse"];
export type InvokedSkillTraceResponseItem = components["schemas"]["InvokedSkillTraceResponseItem"];
export type JiraIssueUpdatedWebhookRequest = components["schemas"]["JiraIssueUpdatedWebhookRequest"];
export type JiraIssueUpdatedWebhookResponse = components["schemas"]["JiraIssueUpdatedWebhookResponse"];
export type JiraJqlSearchRequest = components["schemas"]["JiraJqlSearchRequest"];
export type JiraJqlSearchResponse = components["schemas"]["JiraJqlSearchResponse"];
export type KbDocumentSchemaItem = components["schemas"]["KbDocumentSchemaItem"];
export type KbStaleAlertSchemaItem = components["schemas"]["KbStaleAlertSchemaItem"];
export type KnownOrgUserResponse = components["schemas"]["KnownOrgUserResponse"];
export type KnownOrgUsersSearchResponse = components["schemas"]["KnownOrgUsersSearchResponse"];
export type LaunchProcessFromFolderRequest = components["schemas"]["LaunchProcessFromFolderRequest"];
export type LaunchProcessFromFolderResponse = components["schemas"]["LaunchProcessFromFolderResponse"];
export type LlmConnectionTestRequest = components["schemas"]["LlmConnectionTestRequest"];
export type LlmConnectionTestResponse = components["schemas"]["LlmConnectionTestResponse"];
export type LlmModelEndpointItem = components["schemas"]["LlmModelEndpointItem"];
export type LocalLoginRequest = components["schemas"]["LocalLoginRequest"];
export type LogoutResponse = components["schemas"]["LogoutResponse"];
export type McpExposureStateResponse = components["schemas"]["McpExposureStateResponse"];
export type McpPersonalTokenCreateRequest = components["schemas"]["McpPersonalTokenCreateRequest"];
export type McpPersonalTokenIssuedResponse = components["schemas"]["McpPersonalTokenIssuedResponse"];
export type McpPersonalTokenListResponse = components["schemas"]["McpPersonalTokenListResponse"];
export type McpPersonalTokenMetadataItem = components["schemas"]["McpPersonalTokenMetadataItem"];
export type McpToolCallRequest = components["schemas"]["McpToolCallRequest"];
export type McpToolCallResponse = components["schemas"]["McpToolCallResponse"];
export type McpToolDescriptorSchema = components["schemas"]["McpToolDescriptorSchema"];
export type McpToolsListResponse = components["schemas"]["McpToolsListResponse"];
export type MemberInvitationInputItem = components["schemas"]["MemberInvitationInputItem"];
export type MissingDatasourceSlotItem = components["schemas"]["MissingDatasourceSlotItem"];
export type NonDeterministicControlSpec = components["schemas"]["NonDeterministicControlSpec"];
export type OidcAuthorizeUrlResponse = components["schemas"]["OidcAuthorizeUrlResponse"];
export type OidcCallbackExchangeRequest = components["schemas"]["OidcCallbackExchangeRequest"];
export type OidcDiscoveryTestRequest = components["schemas"]["OidcDiscoveryTestRequest"];
export type OidcDiscoveryTestResponse = components["schemas"]["OidcDiscoveryTestResponse"];
export type OntologyAndRagStateResponse = components["schemas"]["OntologyAndRagStateResponse"];
export type OntologyAxiomRuleInputItem = components["schemas"]["OntologyAxiomRuleInputItem"];
export type OntologyConceptSchemaItem = components["schemas"]["OntologyConceptSchemaItem"];
export type OntologyConceptWithPermissionsItem = components["schemas"]["OntologyConceptWithPermissionsItem"];
export type OntologyConceptsListResponse = components["schemas"]["OntologyConceptsListResponse"];
export type OntologyPromoteRequest = components["schemas"]["OntologyPromoteRequest"];
export type OntologyPromotionCreateRequest = components["schemas"]["OntologyPromotionCreateRequest"];
export type OntologyPromotionDecideRequest = components["schemas"]["OntologyPromotionDecideRequest"];
export type OntologyPromotionDecideResponse = components["schemas"]["OntologyPromotionDecideResponse"];
export type OntologyPromotionProposalDetailItem = components["schemas"]["OntologyPromotionProposalDetailItem"];
export type OntologyPromotionProposalSchemaItem = components["schemas"]["OntologyPromotionProposalSchemaItem"];
export type OntologyPromotionsListResponse = components["schemas"]["OntologyPromotionsListResponse"];
export type OntologyRelationSchemaItem = components["schemas"]["OntologyRelationSchemaItem"];
export type OntologyResolveRequest = components["schemas"]["OntologyResolveRequest"];
export type OntologyResolveResponse = components["schemas"]["OntologyResolveResponse"];
export type OntologyTermInputItem = components["schemas"]["OntologyTermInputItem"];
export type OntologyUpsertConceptRequest = components["schemas"]["OntologyUpsertConceptRequest"];
export type OrchestrationSetupStateResponse = components["schemas"]["OrchestrationSetupStateResponse"];
export type OrgUnitCreateRequest = components["schemas"]["OrgUnitCreateRequest"];
export type OrgUnitDeleteResponse = components["schemas"]["OrgUnitDeleteResponse"];
export type OrgUnitInviteUserRequest = components["schemas"]["OrgUnitInviteUserRequest"];
export type OrgUnitInviteUserResponse = components["schemas"]["OrgUnitInviteUserResponse"];
export type OrgUnitPatchRequest = components["schemas"]["OrgUnitPatchRequest"];
export type OrgUnitResponse = components["schemas"]["OrgUnitResponse"];
export type OrgUnitSummaryResponse = components["schemas"]["OrgUnitSummaryResponse"];
export type OrgUnitTreeItem = components["schemas"]["OrgUnitTreeItem"];
export type OrgUnitsListResponse = components["schemas"]["OrgUnitsListResponse"];
export type OutboxReplayRequest = components["schemas"]["OutboxReplayRequest"];
export type OutboxReplayResponse = components["schemas"]["OutboxReplayResponse"];
export type PackClosureReportResponse = components["schemas"]["PackClosureReportResponse"];
export type PackComposerQuickActionSchema = components["schemas"]["PackComposerQuickActionSchema"];
export type PackComposerSlotSchema = components["schemas"]["PackComposerSlotSchema"];
export type PackDeleteResponse = components["schemas"]["PackDeleteResponse"];
export type PackDraftDeleteResponse = components["schemas"]["PackDraftDeleteResponse"];
export type PackDraftDetailResponse = components["schemas"]["PackDraftDetailResponse"];
export type PackDraftListResponse = components["schemas"]["PackDraftListResponse"];
export type PackDraftMemberInputSchema = components["schemas"]["PackDraftMemberInputSchema"];
export type PackDraftMemberResponse = components["schemas"]["PackDraftMemberResponse"];
export type PackExportRequest = components["schemas"]["PackExportRequest"];
export type PackImportEntityCountsResponse = components["schemas"]["PackImportEntityCountsResponse"];
export type PackImportRequest = components["schemas"]["PackImportRequest"];
export type PackImportResponse = components["schemas"]["PackImportResponse"];
export type PackPublishRequest = components["schemas"]["PackPublishRequest"];
export type PackSlotSpec = components["schemas"]["PackSlotSpec"];
export type PacksConnectorHealthResponse = components["schemas"]["PacksConnectorHealthResponse"];
export type PassthroughSecretMetadataResponse = components["schemas"]["PassthroughSecretMetadataResponse"];
export type PassthroughSecretStoreRequest = components["schemas"]["PassthroughSecretStoreRequest"];
export type PatchPlatformSettingRequest = components["schemas"]["PatchPlatformSettingRequest"];
export type PatternDriftFindingSchemaItem = components["schemas"]["PatternDriftFindingSchemaItem"];
export type PendingWritePreviewItem = components["schemas"]["PendingWritePreviewItem"];
export type PermissionBrokerPolicyItem = components["schemas"]["PermissionBrokerPolicyItem"];
export type PermissionBrokerStateResponse = components["schemas"]["PermissionBrokerStateResponse"];
export type PermissionBrokerTicketItem = components["schemas"]["PermissionBrokerTicketItem"];
export type PermissionCheckRequest = components["schemas"]["PermissionCheckRequest"];
export type PermissionCheckResponse = components["schemas"]["PermissionCheckResponse"];
export type PermissionPolicyImportMarkdownRequest = components["schemas"]["PermissionPolicyImportMarkdownRequest"];
export type PermissionPolicyImportMarkdownResponse = components["schemas"]["PermissionPolicyImportMarkdownResponse"];
export type PermissionTicketActionRequest = components["schemas"]["PermissionTicketActionRequest"];
export type PermissionTicketActionResponse = components["schemas"]["PermissionTicketActionResponse"];
export type PilotWorkflowRunResponse = components["schemas"]["PilotWorkflowRunResponse"];
export type PinMcpAppRequest = components["schemas"]["PinMcpAppRequest"];
export type PinnedMcpAppResponse = components["schemas"]["PinnedMcpAppResponse"];
export type PinnedPackManifestSchema = components["schemas"]["PinnedPackManifestSchema"];
export type PlatformAuthSettingsResponse = components["schemas"]["PlatformAuthSettingsResponse"];
export type PlatformSettingResponse = components["schemas"]["PlatformSettingResponse"];
export type PlatformSetupStatePublicResponse = components["schemas"]["PlatformSetupStatePublicResponse"];
export type PlatformSetupStatePutRequest = components["schemas"]["PlatformSetupStatePutRequest"];
export type PlatformSetupStateResponse = components["schemas"]["PlatformSetupStateResponse"];
export type PluginSecurityEventRequest = components["schemas"]["PluginSecurityEventRequest"];
export type PluginSecurityEventResponse = components["schemas"]["PluginSecurityEventResponse"];
export type PluginToolCallRequest = components["schemas"]["PluginToolCallRequest"];
export type PluginToolCallResponse = components["schemas"]["PluginToolCallResponse"];
export type PopularUsageItemResponse = components["schemas"]["PopularUsageItemResponse"];
export type PostHocAuditSampleSchema = components["schemas"]["PostHocAuditSampleSchema"];
export type PostHocReviewRequest = components["schemas"]["PostHocReviewRequest"];
export type PostHocReviewResponse = components["schemas"]["PostHocReviewResponse"];
export type ProbabilisticControlExecutionRecord = components["schemas"]["ProbabilisticControlExecutionRecord"];
export type ProblemDetails = components["schemas"]["ProblemDetails"];
export type ProcessLaunchMetadataSpec = components["schemas"]["ProcessLaunchMetadataSpec"];
export type ProcessLaunchMilestoneSpec = components["schemas"]["ProcessLaunchMilestoneSpec"];
export type ProcessOrchestrationType = components["schemas"]["ProcessOrchestrationType"];
export type ProcessPendingRunItemResponse = components["schemas"]["ProcessPendingRunItemResponse"];
export type ProcessPendingRunsListResponse = components["schemas"]["ProcessPendingRunsListResponse"];
export type ProgressiveLlmEndpointRequest = components["schemas"]["ProgressiveLlmEndpointRequest"];
export type ProseLintWarningResponse = components["schemas"]["ProseLintWarningResponse"];
export type PublicAuthConfigResponse = components["schemas"]["PublicAuthConfigResponse"];
export type QuickActionSpec = components["schemas"]["QuickActionSpec"];
export type RagReciprocityResponse = components["schemas"]["RagReciprocityResponse"];
export type RagReindexStatusResponse = components["schemas"]["RagReindexStatusResponse"];
export type RagReindexTriggerResponse = components["schemas"]["RagReindexTriggerResponse"];
export type RawGlossaryCandidateInput = components["schemas"]["RawGlossaryCandidateInput"];
export type ReadinessResponse = components["schemas"]["ReadinessResponse"];
export type RebaseExternalArtifactEditsRequest = components["schemas"]["RebaseExternalArtifactEditsRequest"];
export type RebasedSectionChunkSchema = components["schemas"]["RebasedSectionChunkSchema"];
export type ReconcileWorkspaceStalenessItem = components["schemas"]["ReconcileWorkspaceStalenessItem"];
export type ReconcileWorkspaceStalenessResponse = components["schemas"]["ReconcileWorkspaceStalenessResponse"];
export type RecursiveRunLockManifestSchemaItem = components["schemas"]["RecursiveRunLockManifestSchemaItem"];
export type ReflexiveExecutionSnapshotResponse = components["schemas"]["ReflexiveExecutionSnapshotResponse"];
export type ReflexiveScratchpadItem = components["schemas"]["ReflexiveScratchpadItem"];
export type RegisterExceptionWaiverRequest = components["schemas"]["RegisterExceptionWaiverRequest"];
export type ReleaseTaskClaimRequest = components["schemas"]["ReleaseTaskClaimRequest"];
export type RemoteServiceTelemetryItemResponse = components["schemas"]["RemoteServiceTelemetryItemResponse"];
export type RemoteServiceTestAndDiscoverRequest = components["schemas"]["RemoteServiceTestAndDiscoverRequest"];
export type RemoteServiceTestAndDiscoverResponse = components["schemas"]["RemoteServiceTestAndDiscoverResponse"];
export type RemoteServicesListResponse = components["schemas"]["RemoteServicesListResponse"];
export type ReorderWorkspacePacksRequest = components["schemas"]["ReorderWorkspacePacksRequest"];
export type ReorderWorkspacePacksResponse = components["schemas"]["ReorderWorkspacePacksResponse"];
export type ReorderedWorkspacePackItemResponse = components["schemas"]["ReorderedWorkspacePackItemResponse"];
export type RequestedWritePreviewInput = components["schemas"]["RequestedWritePreviewInput"];
export type RequiredConnectorSpec = components["schemas"]["RequiredConnectorSpec"];
export type ResendLoginTwoFactorRequest = components["schemas"]["ResendLoginTwoFactorRequest"];
export type ResendLoginTwoFactorResponse = components["schemas"]["ResendLoginTwoFactorResponse"];
export type ResetCircuitBreakerRequest = components["schemas"]["ResetCircuitBreakerRequest"];
export type ResetCircuitBreakerResponse = components["schemas"]["ResetCircuitBreakerResponse"];
export type ResolveAgentOrSkillResponse = components["schemas"]["ResolveAgentOrSkillResponse"];
export type ResolveArtifactDestinationRequest = components["schemas"]["ResolveArtifactDestinationRequest"];
export type ResolveMcpAppRequest = components["schemas"]["ResolveMcpAppRequest"];
export type ResolveMcpAppResponse = components["schemas"]["ResolveMcpAppResponse"];
export type ResolvedArtifactDestinationResponse = components["schemas"]["ResolvedArtifactDestinationResponse"];
export type ResolvedPackSlotSchema = components["schemas"]["ResolvedPackSlotSchema"];
export type ResourceDiscoveryResponse = components["schemas"]["ResourceDiscoveryResponse"];
export type ResourceLeaseItemResponse = components["schemas"]["ResourceLeaseItemResponse"];
export type ReturnLoopSpec = components["schemas"]["ReturnLoopSpec"];
export type RevokeAutonomyContractRequest = components["schemas"]["RevokeAutonomyContractRequest"];
export type RevokePassthroughTokenResponse = components["schemas"]["RevokePassthroughTokenResponse"];
export type RoleMatrixEntryResponse = components["schemas"]["RoleMatrixEntryResponse"];
export type RoleMatrixResponse = components["schemas"]["RoleMatrixResponse"];
export type RolePermissionGrantResponse = components["schemas"]["RolePermissionGrantResponse"];
export type RunBlackboardStateResponse = components["schemas"]["RunBlackboardStateResponse"];
export type RunLockManifestItem = components["schemas"]["RunLockManifestItem"];
export type RunLockManifestReadResponse = components["schemas"]["RunLockManifestReadResponse"];
export type RunLockSourceTripletItem = components["schemas"]["RunLockSourceTripletItem"];
export type RunMutationGuardCheckRequest = components["schemas"]["RunMutationGuardCheckRequest"];
export type RunMutationGuardCheckResponse = components["schemas"]["RunMutationGuardCheckResponse"];
export type RunPilotTicketToTechSpecRequest = components["schemas"]["RunPilotTicketToTechSpecRequest"];
export type SaveWorkflowV2Request = components["schemas"]["SaveWorkflowV2Request"];
export type SaveWorkflowV2Response = components["schemas"]["SaveWorkflowV2Response"];
export type ScopeBudgetResponse = components["schemas"]["ScopeBudgetResponse"];
export type ScopeMutationCheckResponse = components["schemas"]["ScopeMutationCheckResponse"];
export type ScopeNode = components["schemas"]["ScopeNode"];
export type SecretInputPayload = components["schemas"]["SecretInputPayload"];
export type SecretStatusResponse = components["schemas"]["SecretStatusResponse"];
export type SetPackDraftMembersRequest = components["schemas"]["SetPackDraftMembersRequest"];
export type SetWorkflowBaselineRequest = components["schemas"]["SetWorkflowBaselineRequest"];
export type ShellModuleItem = components["schemas"]["ShellModuleItem"];
export type ShellNavigationResponse = components["schemas"]["ShellNavigationResponse"];
export type SignAutonomyContractRequest = components["schemas"]["SignAutonomyContractRequest"];
export type SignedApprovalToken = components["schemas"]["SignedApprovalToken"];
export type SignedApprovalTokenInput = components["schemas"]["SignedApprovalTokenInput"];
export type SkillItemResponse = components["schemas"]["SkillItemResponse"];
export type SseEventEnvelopeResponse = components["schemas"]["SseEventEnvelopeResponse"];
export type SshDeployKeyResponse = components["schemas"]["SshDeployKeyResponse"];
export type StageJiraActionRequest = components["schemas"]["StageJiraActionRequest"];
export type StageJiraActionResponse = components["schemas"]["StageJiraActionResponse"];
export type StagedJiraActionItemSchema = components["schemas"]["StagedJiraActionItemSchema"];
export type StagedJiraActionListResponse = components["schemas"]["StagedJiraActionListResponse"];
export type StarlarkEvaluationResponse = components["schemas"]["StarlarkEvaluationResponse"];
export type StarlarkStagedEffectSchema = components["schemas"]["StarlarkStagedEffectSchema"];
export type StarlarkVerdictSchema = components["schemas"]["StarlarkVerdictSchema"];
export type StartAutonomousRunRequest = components["schemas"]["StartAutonomousRunRequest"];
export type StartReflexiveExecutionRequest = components["schemas"]["StartReflexiveExecutionRequest"];
export type StartWorkflowV2RunRequest = components["schemas"]["StartWorkflowV2RunRequest"];
export type StepControlsPipeline = components["schemas"]["StepControlsPipeline"];
export type StepExecuteRequest = components["schemas"]["StepExecuteRequest"];
export type StepExecuteResponse = components["schemas"]["StepExecuteResponse"];
export type StepExecutionSchemaItem = components["schemas"]["StepExecutionSchemaItem"];
export type StepHumanResumeRequest = components["schemas"]["StepHumanResumeRequest"];
export type StepHydrateRequest = components["schemas"]["StepHydrateRequest"];
export type StepHydrateResponse = components["schemas"]["StepHydrateResponse"];
export type StepMemlogSchemaItem = components["schemas"]["StepMemlogSchemaItem"];
export type StepReplayRequest = components["schemas"]["StepReplayRequest"];
export type StepReplayResponse = components["schemas"]["StepReplayResponse"];
export type StepReplayResultSchemaItem = components["schemas"]["StepReplayResultSchemaItem"];
export type StudioDryRunRequest = components["schemas"]["StudioDryRunRequest"];
export type StudioDryRunResponse = components["schemas"]["StudioDryRunResponse"];
export type SubStepExecutionRecord = components["schemas"]["SubStepExecutionRecord"];
export type SubWorkflowLockSchemaItem = components["schemas"]["SubWorkflowLockSchemaItem"];
export type SupervisedDatasourceItemResponse = components["schemas"]["SupervisedDatasourceItemResponse"];
export type SupervisedRunItemResponse = components["schemas"]["SupervisedRunItemResponse"];
export type SurgicalExploreRequest = components["schemas"]["SurgicalExploreRequest"];
export type SurgicalExploreResponse = components["schemas"]["SurgicalExploreResponse"];
export type SurgicalInspectLinesResponse = components["schemas"]["SurgicalInspectLinesResponse"];
export type SurgicalLineEntryItem = components["schemas"]["SurgicalLineEntryItem"];
export type SurgicalOutlineNodeItem = components["schemas"]["SurgicalOutlineNodeItem"];
export type SurgicalPrimitiveName = components["schemas"]["SurgicalPrimitiveName"];
export type SurgicalSnippetMatchItem = components["schemas"]["SurgicalSnippetMatchItem"];
export type SystemBootstrapRunItem = components["schemas"]["SystemBootstrapRunItem"];
export type SystemBootstrapStateResponse = components["schemas"]["SystemBootstrapStateResponse"];
export type SystemBootstrapWorkflowItem = components["schemas"]["SystemBootstrapWorkflowItem"];
export type TaskNotificationItemResponse = components["schemas"]["TaskNotificationItemResponse"];
export type TemporaryPasswordProvisionResponse = components["schemas"]["TemporaryPasswordProvisionResponse"];
export type TestBenchStepResultSchema = components["schemas"]["TestBenchStepResultSchema"];
export type Tier2TddVerifyRequest = components["schemas"]["Tier2TddVerifyRequest"];
export type Tier2TddVerifyResponse = components["schemas"]["Tier2TddVerifyResponse"];
export type ToggleAgentGovernanceRequest = components["schemas"]["ToggleAgentGovernanceRequest"];
export type TraceEventKind = components["schemas"]["TraceEventKind"];
export type TriggerDispatchResponse = components["schemas"]["TriggerDispatchResponse"];
export type TriggerWorkspaceDatasourceSyncResponse = components["schemas"]["TriggerWorkspaceDatasourceSyncResponse"];
export type TripartiteTraceEdgeSchemaItem = components["schemas"]["TripartiteTraceEdgeSchemaItem"];
export type TwoPassExtractionRequest = components["schemas"]["TwoPassExtractionRequest"];
export type TwoPassExtractionResponse = components["schemas"]["TwoPassExtractionResponse"];
export type TwoSpeedSearchHitSchemaItem = components["schemas"]["TwoSpeedSearchHitSchemaItem"];
export type TwoSpeedSearchResponse = components["schemas"]["TwoSpeedSearchResponse"];
export type UpdateAgentSkillsRequest = components["schemas"]["UpdateAgentSkillsRequest"];
export type UpdateConnectorQuotaRequest = components["schemas"]["UpdateConnectorQuotaRequest"];
export type UpdatePackDraftRequest = components["schemas"]["UpdatePackDraftRequest"];
export type UpdatePlatformAuthSettingsRequest = components["schemas"]["UpdatePlatformAuthSettingsRequest"];
export type UpdateScopeBudgetRequest = components["schemas"]["UpdateScopeBudgetRequest"];
export type UpdateUserLayerPreferencesRequest = components["schemas"]["UpdateUserLayerPreferencesRequest"];
export type UpdateWorkflowTriggerRequest = components["schemas"]["UpdateWorkflowTriggerRequest"];
export type UpdateWorkspaceDatasourceRequest = components["schemas"]["UpdateWorkspaceDatasourceRequest"];
export type UpdateWorkspaceLayerSettingsRequest = components["schemas"]["UpdateWorkspaceLayerSettingsRequest"];
export type UpdateWorkspaceLifecycleRequest = components["schemas"]["UpdateWorkspaceLifecycleRequest"];
export type UpsertAgentRequest = components["schemas"]["UpsertAgentRequest"];
export type UpsertPassthroughTokenRequest = components["schemas"]["UpsertPassthroughTokenRequest"];
export type UpsertSkillRequest = components["schemas"]["UpsertSkillRequest"];
export type UpstreamChallengePreviewRequest = components["schemas"]["UpstreamChallengePreviewRequest"];
export type UpstreamChallengePreviewResponse = components["schemas"]["UpstreamChallengePreviewResponse"];
export type UpstreamChallengePreviewSchemaItem = components["schemas"]["UpstreamChallengePreviewSchemaItem"];
export type UpstreamChallengeSchemaItem = components["schemas"]["UpstreamChallengeSchemaItem"];
export type UpstreamChallengeSubmitRequest = components["schemas"]["UpstreamChallengeSubmitRequest"];
export type UpstreamChallengeSubmitResponse = components["schemas"]["UpstreamChallengeSubmitResponse"];
export type UserAccountOrgUnitItemResponse = components["schemas"]["UserAccountOrgUnitItemResponse"];
export type UserAccountProfileResponse = components["schemas"]["UserAccountProfileResponse"];
export type UserLayerPreferencesSchemaItem = components["schemas"]["UserLayerPreferencesSchemaItem"];
export type UserMeResponse = components["schemas"]["UserMeResponse"];
export type UserOnboardingStateItem = components["schemas"]["UserOnboardingStateItem"];
export type UserPassthroughConnectorItemResponse = components["schemas"]["UserPassthroughConnectorItemResponse"];
export type UserPassthroughTokensListResponse = components["schemas"]["UserPassthroughTokensListResponse"];
export type UserPreferencesResponse = components["schemas"]["UserPreferencesResponse"];
export type UserPreferencesUpdateRequest = components["schemas"]["UserPreferencesUpdateRequest"];
export type UserProfileSummaryResponse = components["schemas"]["UserProfileSummaryResponse"];
export type ValidateFencedWriteRequest = components["schemas"]["ValidateFencedWriteRequest"];
export type ValidateFencedWriteResponse = components["schemas"]["ValidateFencedWriteResponse"];
export type ValidateHelpArticleRequest = components["schemas"]["ValidateHelpArticleRequest"];
export type ValidateHelpArticleResponse = components["schemas"]["ValidateHelpArticleResponse"];
export type ValueStreamMapSpec = components["schemas"]["ValueStreamMapSpec"];
export type VerifyLoginTwoFactorRequest = components["schemas"]["VerifyLoginTwoFactorRequest"];
export type VsmListResponse = components["schemas"]["VsmListResponse"];
export type VsmPassageNodeSpec = components["schemas"]["VsmPassageNodeSpec"];
export type VsmStepNodeSpec = components["schemas"]["VsmStepNodeSpec"];
export type WelcomeSetupFirstAdminRequest = components["schemas"]["WelcomeSetupFirstAdminRequest"];
export type WelcomeSetupFirstAdminResponse = components["schemas"]["WelcomeSetupFirstAdminResponse"];
export type WhatIfSimulationResponse = components["schemas"]["WhatIfSimulationResponse"];
export type WhatIfWorkspaceImpactItemResponse = components["schemas"]["WhatIfWorkspaceImpactItemResponse"];
export type WizardAdvanceStepRequest = components["schemas"]["WizardAdvanceStepRequest"];
export type WizardSessionRequest = components["schemas"]["WizardSessionRequest"];
export type WizardSessionResponse = components["schemas"]["WizardSessionResponse"];
export type WizardSessionsListResponse = components["schemas"]["WizardSessionsListResponse"];
export type WizardStepBackRequest = components["schemas"]["WizardStepBackRequest"];
export type WorkflowAsCodeDefinitionSchemaItem = components["schemas"]["WorkflowAsCodeDefinitionSchemaItem"];
export type WorkflowBaselineResponse = components["schemas"]["WorkflowBaselineResponse"];
export type WorkflowCanvasEdgeSpec = components["schemas"]["WorkflowCanvasEdgeSpec"];
export type WorkflowCanvasGraphSpec = components["schemas"]["WorkflowCanvasGraphSpec"];
export type WorkflowCanvasLoopSpec = components["schemas"]["WorkflowCanvasLoopSpec"];
export type WorkflowCanvasNodeSpec = components["schemas"]["WorkflowCanvasNodeSpec"];
export type WorkflowCognitiveMetricsSchema = components["schemas"]["WorkflowCognitiveMetricsSchema"];
export type WorkflowContract = components["schemas"]["WorkflowContract"];
export type WorkflowDefinitionResponseItem = components["schemas"]["WorkflowDefinitionResponseItem"];
export type WorkflowDefinitionV2 = components["schemas"]["WorkflowDefinitionV2"];
export type WorkflowLifecycleStatus = components["schemas"]["WorkflowLifecycleStatus"];
export type WorkflowManifestRegisterRequest = components["schemas"]["WorkflowManifestRegisterRequest"];
export type WorkflowManifestRegisterResponse = components["schemas"]["WorkflowManifestRegisterResponse"];
export type WorkflowManifestValidateRequest = components["schemas"]["WorkflowManifestValidateRequest"];
export type WorkflowManifestValidateResponse = components["schemas"]["WorkflowManifestValidateResponse"];
export type WorkflowRunInstantiateRequest = components["schemas"]["WorkflowRunInstantiateRequest"];
export type WorkflowRunInstantiateResponse = components["schemas"]["WorkflowRunInstantiateResponse"];
export type WorkflowRunSchemaItem = components["schemas"]["WorkflowRunSchemaItem"];
export type WorkflowStepItem = components["schemas"]["WorkflowStepItem"];
export type WorkflowStepSpecSchemaItem = components["schemas"]["WorkflowStepSpecSchemaItem"];
export type WorkflowTriggerListResponse = components["schemas"]["WorkflowTriggerListResponse"];
export type WorkflowTriggerResponse = components["schemas"]["WorkflowTriggerResponse"];
export type WorkflowV2RunResponse = components["schemas"]["WorkflowV2RunResponse"];
export type WorkflowValidationFindingSchemaItem = components["schemas"]["WorkflowValidationFindingSchemaItem"];
export type WorkflowsV2ListResponse = components["schemas"]["WorkflowsV2ListResponse"];
export type WorkspaceBootstrapInputItem = components["schemas"]["WorkspaceBootstrapInputItem"];
export type WorkspaceCreateRequest = components["schemas"]["WorkspaceCreateRequest"];
export type WorkspaceCreateResponse = components["schemas"]["WorkspaceCreateResponse"];
export type WorkspaceDatasourceDeleteResponse = components["schemas"]["WorkspaceDatasourceDeleteResponse"];
export type WorkspaceDatasourceItem = components["schemas"]["WorkspaceDatasourceItem"];
export type WorkspaceDatasourceItemResponse = components["schemas"]["WorkspaceDatasourceItemResponse"];
export type WorkspaceDatasourcesListResponse = components["schemas"]["WorkspaceDatasourcesListResponse"];
export type WorkspaceFiveTabsStateResponse = components["schemas"]["WorkspaceFiveTabsStateResponse"];
export type WorkspaceGovernanceItemResponse = components["schemas"]["WorkspaceGovernanceItemResponse"];
export type WorkspaceLayerSettingsSchemaItem = components["schemas"]["WorkspaceLayerSettingsSchemaItem"];
export type WorkspacePackItemResponse = components["schemas"]["WorkspacePackItemResponse"];
export type WorkspacePackSlotBindingInputSchema = components["schemas"]["WorkspacePackSlotBindingInputSchema"];
export type WorkspacePackSlotBindingItemResponse = components["schemas"]["WorkspacePackSlotBindingItemResponse"];
export type WorkspacePacksListResponse = components["schemas"]["WorkspacePacksListResponse"];
export type WorkspacePatchRequest = components["schemas"]["WorkspacePatchRequest"];
export type WorkspacePatchResponse = components["schemas"]["WorkspacePatchResponse"];
export type WorkspaceSourceSummarySchema = components["schemas"]["WorkspaceSourceSummarySchema"];
export type WorkspaceSpineBaselineSchemaItem = components["schemas"]["WorkspaceSpineBaselineSchemaItem"];
export type WorkspaceSummaryItem = components["schemas"]["WorkspaceSummaryItem"];
export type WorkspacesListResponse = components["schemas"]["WorkspacesListResponse"];
export type WritableScopeOptionItem = components["schemas"]["WritableScopeOptionItem"];
export type WritePreviewCard = components["schemas"]["WritePreviewCard"];
export type orcia_api__schemas__ontology_and_rag__WhatIfSimulationRequest = components["schemas"]["orcia_api__schemas__ontology_and_rag__WhatIfSimulationRequest"];
export type orcia_api__schemas__process_studio_v2__WhatIfSimulationRequest = components["schemas"]["orcia_api__schemas__process_studio_v2__WhatIfSimulationRequest"];
