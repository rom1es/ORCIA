import type {
  CatalogResourceInspectionResponse, CatalogResourceSourceResponse,
  KnownOrgUsersSearchResponse, OrgUnitCreateRequest, OrgUnitDeleteResponse,
  OrgUnitInviteUserRequest, OrgUnitInviteUserResponse,
  OrgUnitPatchRequest, OrgUnitResponse, OrgUnitsListResponse,
} from "../generated/auth_and_org";
import type {
  BmadSkillPackImportRequest, BmadSkillPackImportResponse, CasObjectResponse,
  CatalogItemsListResponse, CatalogPromoteRequest, CatalogPromoteResponse,
  CatalogUriResolveRequest, CatalogUriResolveResponse,
  EffectiveWorkflowResolveRequest, EffectiveWorkflowResolveResponse,
} from "../generated/catalog";
import type {
  IamAccountCreateRequest, IamAccountDeleteResponse, IamAccountPatchRequest,
  IamAccountResponse, IamAccountsListResponse, RoleMatrixResponse,
} from "../generated/iam_accounts";
import type {
  OidcDiscoveryTestRequest,
  OidcDiscoveryTestResponse,
  PlatformAuthSettingsResponse,
  UpdatePlatformAuthSettingsRequest,
} from "../generated/auth_policy";
import type { TemporaryPasswordProvisionResponse } from "../generated/iam_password_models";
import type {
  ReconcileWorkspaceStalenessResponse,
} from "../generated/datasource_webhooks";
import type {
  CreateWorkspaceDatasourceRequest, EnterpriseConnectorCreateRequest,
  EnterpriseConnectorDeleteResponse, EnterpriseConnectorItemResponse,
  EnterpriseConnectorUpdateRequest, EnterpriseConnectorsListResponse,
  GitProbeRequest, GitProbeResponse,
  RevokePassthroughTokenResponse, SshDeployKeyResponse,
  TriggerWorkspaceDatasourceSyncResponse,
  UpdateWorkspaceDatasourceRequest, UpsertPassthroughTokenRequest,
  UserAccountProfileResponse, UserPassthroughConnectorItemResponse,
  UserPassthroughTokensListResponse, WorkspaceDatasourceDeleteResponse,
  WorkspaceDatasourceItemResponse, WorkspaceDatasourcesListResponse,
} from "../generated/enterprise_connectors";
import type {
  PermissionBrokerStateResponse, PermissionCheckRequest,
  PermissionCheckResponse, PermissionPolicyImportMarkdownRequest,
  PermissionPolicyImportMarkdownResponse, PermissionTicketActionRequest,
  PermissionTicketActionResponse,
} from "../generated/permission_broker";
import type { components } from "../generated/schema";
import {
  buildKnownOrgUsersQuery, buildOrgUnitsQuery, buildPersonaQuery,
  type createRequestJson, type ListKnownOrgUsersParams, type ListOrgUnitsParams,
} from "../helpers";

type RequestJsonFn = ReturnType<typeof createRequestJson>;
type DelegateGrantRequest = components["schemas"]["DelegateGrantRequest"];
type RolePermissionGrantResponse = components["schemas"]["RolePermissionGrantResponse"];
type GrantDeleteResponse = components["schemas"]["GrantDeleteResponse"];

export function createCatalogAndPermissionsDomainClient(requestJson: RequestJsonFn) {
  return {
    listOrgUnits(params?: ListOrgUnitsParams | string): Promise<OrgUnitsListResponse> {
      return requestJson<OrgUnitsListResponse>(`/api/v1/org-units${buildOrgUnitsQuery(params)}`);
    },
    searchKnownOrgUsers(
      params?: ListKnownOrgUsersParams | string,
    ): Promise<KnownOrgUsersSearchResponse> {
      return requestJson<KnownOrgUsersSearchResponse>(
        `/api/v1/org-units/known-users${buildKnownOrgUsersQuery(params)}`,
      );
    },
    createOrgUnit(payload: OrgUnitCreateRequest, personaKey?: string): Promise<OrgUnitResponse> {
      return requestJson<OrgUnitResponse>(`/api/v1/org-units${buildPersonaQuery(personaKey)}`, "POST", payload);
    },
    updateOrgUnit(orgUnitId: string, payload: OrgUnitPatchRequest, personaKey?: string): Promise<OrgUnitResponse> {
      return requestJson<OrgUnitResponse>(`/api/v1/org-units/${encodeURIComponent(orgUnitId)}${buildPersonaQuery(personaKey)}`, "PATCH", payload);
    },
    deleteOrgUnit(orgUnitId: string, personaKey?: string): Promise<OrgUnitDeleteResponse> {
      return requestJson<OrgUnitDeleteResponse>(`/api/v1/org-units/${encodeURIComponent(orgUnitId)}${buildPersonaQuery(personaKey)}`, "DELETE");
    },
    inviteOrgUnitUser(payload: OrgUnitInviteUserRequest, personaKey?: string): Promise<OrgUnitInviteUserResponse> {
      return requestJson<OrgUnitInviteUserResponse>(`/api/v1/org-units/invite-user${buildPersonaQuery(personaKey)}`, "POST", payload);
    },
    getIamRoleMatrix(): Promise<RoleMatrixResponse> {
      return requestJson<RoleMatrixResponse>("/api/v1/settings/iam/role-matrix");
    },
    listIamAccounts(personaKey?: string): Promise<IamAccountsListResponse> {
      return requestJson<IamAccountsListResponse>(`/api/v1/settings/iam/accounts${buildPersonaQuery(personaKey)}`);
    },
    createIamAccount(payload: IamAccountCreateRequest, personaKey?: string): Promise<IamAccountResponse> {
      return requestJson<IamAccountResponse>(`/api/v1/settings/iam/accounts${buildPersonaQuery(personaKey)}`, "POST", payload);
    },
    updateIamAccount(accountId: string, payload: IamAccountPatchRequest, personaKey?: string): Promise<IamAccountResponse> {
      return requestJson<IamAccountResponse>(`/api/v1/settings/iam/accounts/${encodeURIComponent(accountId)}${buildPersonaQuery(personaKey)}`, "PATCH", payload);
    },
    deleteIamAccount(accountId: string, personaKey?: string): Promise<IamAccountDeleteResponse> {
      return requestJson<IamAccountDeleteResponse>(`/api/v1/settings/iam/accounts/${encodeURIComponent(accountId)}${buildPersonaQuery(personaKey)}`, "DELETE");
    },
    resetIamAccountTemporaryPassword(accountId: string, personaKey?: string): Promise<TemporaryPasswordProvisionResponse> {
      return requestJson<TemporaryPasswordProvisionResponse>(`/api/v1/settings/iam/accounts/${encodeURIComponent(accountId)}/temporary-password${buildPersonaQuery(personaKey)}`, "POST");
    },
    listIamGrants(scopePath?: string): Promise<RolePermissionGrantResponse[]> {
      const qs = scopePath ? `?scope_path=${encodeURIComponent(scopePath)}` : "";
      return requestJson<RolePermissionGrantResponse[]>(`/api/v1/settings/iam/grants${qs}`);
    },
    createIamGrant(payload: DelegateGrantRequest): Promise<RolePermissionGrantResponse[]> {
      return requestJson<RolePermissionGrantResponse[]>(
        "/api/v1/settings/iam/grants",
        "POST",
        payload,
      );
    },
    deleteIamGrant(grantId: string, actorPersona?: string): Promise<GrantDeleteResponse> {
      const qs = actorPersona ? `?actor_persona=${encodeURIComponent(actorPersona)}` : "";
      return requestJson<GrantDeleteResponse>(
        `/api/v1/settings/iam/grants/${encodeURIComponent(grantId)}${qs}`,
        "DELETE",
      );
    },
    inspectCatalogResource(
      resourceId: string,
      personaKey?: string,
    ): Promise<CatalogResourceInspectionResponse> {
      return requestJson<CatalogResourceInspectionResponse>(
        `/api/v1/catalog/resources/${encodeURIComponent(resourceId)}/inspect${buildPersonaQuery(personaKey)}`,
      );
    },
    getCatalogResourceSource(
      resourceId: string,
      personaKey?: string,
    ): Promise<CatalogResourceSourceResponse> {
      return requestJson<CatalogResourceSourceResponse>(
        `/api/v1/catalog/resources/${encodeURIComponent(resourceId)}/source${buildPersonaQuery(personaKey)}`,
      );
    },
    listCatalogItems(personaKey?: string): Promise<CatalogItemsListResponse> {
      return requestJson<CatalogItemsListResponse>(
        `/api/v1/catalog/items${buildPersonaQuery(personaKey)}`,
      );
    },
    promoteCatalogItem(
      resourceId: string,
      payload: CatalogPromoteRequest,
      personaKey?: string,
    ): Promise<CatalogPromoteResponse> {
      return requestJson<CatalogPromoteResponse>(
        `/api/v1/catalog/items/${encodeURIComponent(resourceId)}/promote${buildPersonaQuery(personaKey)}`,
        "POST",
        payload,
      );
    },
    resolveFederatedUri(
      payload: CatalogUriResolveRequest,
      personaKey?: string,
    ): Promise<CatalogUriResolveResponse> {
      return requestJson<CatalogUriResolveResponse>(
        `/api/v1/catalog/resolve${buildPersonaQuery(personaKey)}`,
        "POST",
        payload,
      );
    },
    getCasObject(sha256: string, personaKey?: string): Promise<CasObjectResponse> {
      return requestJson<CasObjectResponse>(
        `/api/v1/cas/${encodeURIComponent(sha256)}${buildPersonaQuery(personaKey)}`,
      );
    },
    resolveEffectiveWorkflow(
      payload: EffectiveWorkflowResolveRequest,
      personaKey?: string,
    ): Promise<EffectiveWorkflowResolveResponse> {
      return requestJson<EffectiveWorkflowResolveResponse>(
        `/api/v1/catalog/workflows/resolve-effective${buildPersonaQuery(personaKey)}`,
        "POST",
        payload,
      );
    },
    importBmadSkillPack(
      payload: BmadSkillPackImportRequest,
      personaKey?: string,
    ): Promise<BmadSkillPackImportResponse> {
      return requestJson<BmadSkillPackImportResponse>(
        `/api/v1/catalog/bmad-packs/import${buildPersonaQuery(personaKey)}`,
        "POST",
        payload,
      );
    },
    getPermissionBrokerState(
      personaKey?: string,
      workspaceId?: string,
    ): Promise<PermissionBrokerStateResponse> {
      const params = new URLSearchParams();
      if (personaKey) params.set("persona_key", personaKey);
      if (workspaceId) params.set("workspace_id", workspaceId);
      const qs = params.toString();
      return requestJson<PermissionBrokerStateResponse>(
        `/api/v1/permissions/broker/state${qs ? `?${qs}` : ""}`,
      );
    },
    importPermissionPolicyMarkdown(
      payload: PermissionPolicyImportMarkdownRequest,
      personaKey?: string,
    ): Promise<PermissionPolicyImportMarkdownResponse> {
      return requestJson<PermissionPolicyImportMarkdownResponse>(
        `/api/v1/permissions/broker/policies/import-markdown${buildPersonaQuery(personaKey)}`,
        "POST",
        payload,
      );
    },
    checkConnectorAccess(
      payload: PermissionCheckRequest,
      personaKey?: string,
    ): Promise<PermissionCheckResponse> {
      return requestJson<PermissionCheckResponse>(
        `/api/v1/permissions/broker/check-access${buildPersonaQuery(personaKey)}`,
        "POST",
        payload,
      );
    },
    applyPermissionTicketAction(
      ticketId: string,
      payload: PermissionTicketActionRequest,
      personaKey?: string,
    ): Promise<PermissionTicketActionResponse> {
      return requestJson<PermissionTicketActionResponse>(
        `/api/v1/permissions/broker/tickets/${encodeURIComponent(ticketId)}/action${buildPersonaQuery(personaKey)}`,
        "POST",
        payload,
      );
    },
    listEnterpriseConnectors(personaKey?: string): Promise<EnterpriseConnectorsListResponse> {
      return requestJson<EnterpriseConnectorsListResponse>(
        `/api/v1/settings/connectors${buildPersonaQuery(personaKey)}`,
      );
    },
    createEnterpriseConnector(
      payload: EnterpriseConnectorCreateRequest,
      personaKey?: string,
    ): Promise<EnterpriseConnectorItemResponse> {
      return requestJson<EnterpriseConnectorItemResponse>(
        `/api/v1/settings/connectors${buildPersonaQuery(personaKey)}`,
        "POST",
        payload,
      );
    },
    updateEnterpriseConnector(
      connectorId: string,
      payload: EnterpriseConnectorUpdateRequest,
      personaKey?: string,
    ): Promise<EnterpriseConnectorItemResponse> {
      return requestJson<EnterpriseConnectorItemResponse>(
        `/api/v1/settings/connectors/${encodeURIComponent(connectorId)}${buildPersonaQuery(personaKey)}`,
        "PATCH",
        payload,
      );
    },
    deleteEnterpriseConnector(
      connectorId: string,
      personaKey?: string,
    ): Promise<EnterpriseConnectorDeleteResponse> {
      return requestJson<EnterpriseConnectorDeleteResponse>(
        `/api/v1/settings/connectors/${encodeURIComponent(connectorId)}${buildPersonaQuery(personaKey)}`,
        "DELETE",
      );
    },
    generateEnterpriseConnectorSshKey(
      connectorId: string,
      personaKey?: string,
    ): Promise<SshDeployKeyResponse> {
      return requestJson<SshDeployKeyResponse>(
        `/api/v1/settings/connectors/${encodeURIComponent(connectorId)}/ssh-key${buildPersonaQuery(personaKey)}`,
        "POST",
      );
    },
    probeEnterpriseConnectorGit(
      connectorId: string,
      payload?: GitProbeRequest,
      personaKey?: string,
    ): Promise<GitProbeResponse> {
      return requestJson<GitProbeResponse>(
        `/api/v1/settings/connectors/${encodeURIComponent(connectorId)}/probe${buildPersonaQuery(personaKey)}`,
        "POST",
        payload ?? {},
      );
    },
    getUserAccountProfile(personaKey?: string): Promise<UserAccountProfileResponse> {
      return requestJson<UserAccountProfileResponse>(
        `/api/v1/users/me/account-profile${buildPersonaQuery(personaKey)}`,
      );
    },
    listUserPassthroughTokens(personaKey?: string): Promise<UserPassthroughTokensListResponse> {
      return requestJson<UserPassthroughTokensListResponse>(
        `/api/v1/users/me/passthrough-tokens${buildPersonaQuery(personaKey)}`,
      );
    },
    upsertUserPassthroughToken(
      connectorId: string,
      payload: UpsertPassthroughTokenRequest,
      personaKey?: string,
    ): Promise<UserPassthroughConnectorItemResponse> {
      return requestJson<UserPassthroughConnectorItemResponse>(
        `/api/v1/users/me/passthrough-tokens/${encodeURIComponent(connectorId)}${buildPersonaQuery(personaKey)}`,
        "PUT",
        payload,
      );
    },
    revokeUserPassthroughToken(
      connectorId: string,
      personaKey?: string,
    ): Promise<RevokePassthroughTokenResponse> {
      return requestJson<RevokePassthroughTokenResponse>(
        `/api/v1/users/me/passthrough-tokens/${encodeURIComponent(connectorId)}${buildPersonaQuery(personaKey)}`,
        "DELETE",
      );
    },
    listWorkspaceDatasources(
      workspaceId: string,
      personaKey?: string,
    ): Promise<WorkspaceDatasourcesListResponse> {
      return requestJson<WorkspaceDatasourcesListResponse>(
        `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/datasources${buildPersonaQuery(personaKey)}`,
      );
    },
    createWorkspaceDatasource(
      workspaceId: string,
      payload: CreateWorkspaceDatasourceRequest,
      personaKey?: string,
    ): Promise<WorkspaceDatasourceItemResponse> {
      return requestJson<WorkspaceDatasourceItemResponse>(
        `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/datasources${buildPersonaQuery(personaKey)}`,
        "POST",
        payload,
      );
    },
    updateWorkspaceDatasource(
      workspaceId: string,
      datasourceId: string,
      payload: UpdateWorkspaceDatasourceRequest,
      personaKey?: string,
    ): Promise<WorkspaceDatasourceItemResponse> {
      return requestJson<WorkspaceDatasourceItemResponse>(
        `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/datasources/${encodeURIComponent(datasourceId)}${buildPersonaQuery(personaKey)}`,
        "PATCH",
        payload,
      );
    },
    deleteWorkspaceDatasource(
      workspaceId: string,
      datasourceId: string,
      personaKey?: string,
    ): Promise<WorkspaceDatasourceDeleteResponse> {
      return requestJson<WorkspaceDatasourceDeleteResponse>(
        `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/datasources/${encodeURIComponent(datasourceId)}${buildPersonaQuery(personaKey)}`,
        "DELETE",
      );
    },
    triggerWorkspaceDatasourceSync(
      workspaceId: string,
      datasourceId: string,
      personaKey?: string,
    ): Promise<TriggerWorkspaceDatasourceSyncResponse> {
      return requestJson<TriggerWorkspaceDatasourceSyncResponse>(
        `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/datasources/${encodeURIComponent(datasourceId)}/sync${buildPersonaQuery(personaKey)}`,
        "POST",
      );
    },
    generateWorkspaceDatasourceSshKey(
      workspaceId: string,
      datasourceId: string,
      personaKey?: string,
    ): Promise<SshDeployKeyResponse> {
      return requestJson<SshDeployKeyResponse>(
        `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/datasources/${encodeURIComponent(datasourceId)}/ssh-key${buildPersonaQuery(personaKey)}`,
        "POST",
      );
    },
    probeWorkspaceDatasourceGit(
      workspaceId: string,
      datasourceId: string,
      payload?: GitProbeRequest,
      personaKey?: string,
    ): Promise<GitProbeResponse> {
      return requestJson<GitProbeResponse>(
        `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/datasources/${encodeURIComponent(datasourceId)}/probe${buildPersonaQuery(personaKey)}`,
        "POST",
        payload ?? {},
      );
    },
    reconcileWorkspaceStaleness(
      workspaceId: string,
      personaKey?: string,
    ): Promise<ReconcileWorkspaceStalenessResponse> {
      return requestJson<ReconcileWorkspaceStalenessResponse>(
        `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/datasources/reconcile-staleness${buildPersonaQuery(personaKey)}`,
        "POST",
      );
    },
    getPlatformAuthSettings(personaKey?: string): Promise<PlatformAuthSettingsResponse> {
      return requestJson<PlatformAuthSettingsResponse>(
        `/api/v1/settings/authentication${buildPersonaQuery(personaKey)}`,
      );
    },
    updatePlatformAuthSettings(
      payload: UpdatePlatformAuthSettingsRequest,
      personaKey?: string,
    ): Promise<PlatformAuthSettingsResponse> {
      return requestJson<PlatformAuthSettingsResponse>(
        `/api/v1/settings/authentication${buildPersonaQuery(personaKey)}`,
        "PUT",
        payload,
      );
    },
    testOidcDiscovery(
      payload: OidcDiscoveryTestRequest,
      personaKey?: string,
    ): Promise<OidcDiscoveryTestResponse> {
      return requestJson<OidcDiscoveryTestResponse>(
        `/api/v1/settings/authentication/test-oidc${buildPersonaQuery(personaKey)}`,
        "POST",
        payload,
      );
    },
  };
}
