import { createOrciaApiClient } from "@orcia/api-client";
import {
  AdminMcpTestBenchCard,
  OrciaAlertBanner,
  type ControlCenterDatasourceItem,
  type UiDiscoveredCapabilityItem,
  type UiTestBenchStepItem,
} from "@orcia/ui";
import React, { useEffect, useState } from "react";
import { formatI18nTemplate, resolveDictionaryForFlag, resolveLocaleForFlag } from "../../../i18n";
import { formatRfc9457ErrorToBanner } from "../../../lib/formatRfc9457ErrorToBanner";
import { resolveWebApiBaseUrl } from "../../../stores/authSessionStore";
import { normalizeAlertFeedback, type AlertFeedback } from "../../shared/alertFeedback";
import { AdminMcpAppPinningPanel } from "./AdminMcpAppPinningPanel";

export interface AdminConnectorsMcpBenchSectionProps {
  readonly isFr: boolean;
  readonly datasources?: readonly ControlCenterDatasourceItem[];
  readonly canMutate: boolean;
}

export function AdminConnectorsMcpBenchSection({
  isFr,
  datasources = [],
  canMutate,
}: AdminConnectorsMcpBenchSectionProps): React.ReactElement {
  const resolvedLocale = resolveLocaleForFlag(isFr);
  const dict = resolveDictionaryForFlag(isFr, resolvedLocale);
  const catCopy = dict.featureAdminCatalogSettings.catalog;
  const lot2Copy = dict.spaceScopedCapabilities.lot2;

  const [isTesting, setIsTesting] = useState(false);
  const [steps, setSteps] = useState<readonly UiTestBenchStepItem[]>([]);
  const [discoveredCapabilities, setDiscoveredCapabilities] = useState<
    readonly UiDiscoveredCapabilityItem[]
  >([]);
  const [canActivate, setCanActivate] = useState(false);
  const [feedback, setFeedback] = useState<AlertFeedback | null>(null);

  const defaultDatasourceUrl = datasources[0]?.uri ?? "";
  const [endpointUrl, setEndpointUrl] = useState<string>(defaultDatasourceUrl);
  const [hasEditedUrl, setHasEditedUrl] = useState<boolean>(false);

  useEffect(() => {
    if (!hasEditedUrl && !endpointUrl && defaultDatasourceUrl) {
      setEndpointUrl(defaultDatasourceUrl);
    }
  }, [defaultDatasourceUrl, endpointUrl, hasEditedUrl]);

  const trimmedEndpointUrl = endpointUrl.trim();

  const handleRunTestBench = async () => {
    if (!trimmedEndpointUrl) return;
    setIsTesting(true);
    setSteps([]);
    setDiscoveredCapabilities([]);
    setCanActivate(false);
    setFeedback(
      normalizeAlertFeedback(
        formatI18nTemplate(catCopy.testingConnectionTemplate, { url: trimmedEndpointUrl }),
      ),
    );

    const client = createOrciaApiClient({
      baseUrl: resolveWebApiBaseUrl(),
      locale: resolvedLocale,
    });
    try {
      const res = await client.runRemoteServiceTestBench({
        protocol: "MCP_STREAMABLE_HTTP_SSE",
        endpoint_url: trimmedEndpointUrl,
        identity_mode: "SECRET_REF",
        has_user_personal_token: true,
        secret_ref_valid: true,
        allow_private_network: true,
        raw_tool_names: ["search_documents", "propose_draft_update"],
        simulated_dry_run_elapsed_ms: 42,
        simulated_dry_run_bytes: 512,
      });

      const nextSteps: UiTestBenchStepItem[] = Array.isArray(res.steps)
        ? res.steps.map((s) => ({
            stepNumber: (s.step_number ?? 1) as 1 | 2 | 3 | 4,
            stepCode: s.step_code as UiTestBenchStepItem["stepCode"],
            status: s.status as UiTestBenchStepItem["status"],
            detailFr: s.detail_fr,
          }))
        : [];
      setSteps(nextSteps);

      const nextCaps: UiDiscoveredCapabilityItem[] = Array.isArray(res.discovered_capabilities)
        ? res.discovered_capabilities.map((c) => ({
            toolName: c.tool_name,
            qualification: c.qualification as UiDiscoveredCapabilityItem["qualification"],
            badgeFr: c.badge_fr,
          }))
        : [];
      setDiscoveredCapabilities(nextCaps);

      const nextCanActivate = Boolean(res.can_activate);
      setCanActivate(nextCanActivate);
      setFeedback({
        tone: nextCanActivate ? "emerald" : "crimson",
        message: formatI18nTemplate(
          nextCanActivate ? catCopy.testBenchVerifiedTemplate : catCopy.testBenchIncompleteTemplate,
          { url: trimmedEndpointUrl },
        ),
      });
    } catch (err: unknown) {
      setCanActivate(false);
      setFeedback({
        tone: "crimson",
        message: formatRfc9457ErrorToBanner(err, resolvedLocale, catCopy.testBenchErrorContext)
          .fullText,
      });
    } finally {
      setIsTesting(false);
    }
  };

  const handleActivateService = () => {
    if (!canMutate || !canActivate) return;
    setFeedback({
      tone: "emerald",
      message: lot2Copy.adminMcpActivatedBanner,
    });
  };

  return (
    <div data-testid="admin-connectors-mcp-bench-section" className="flex flex-col gap-3">
      {feedback ? (
        <OrciaAlertBanner
          testId="admin-mcp-test-bench-feedback"
          tone={feedback.tone}
          role={feedback.tone === "crimson" ? "alert" : "status"}
        >
          {feedback.message}
        </OrciaAlertBanner>
      ) : null}

      <div className="flex flex-col gap-1.5">
        <label
          htmlFor="admin-mcp-endpoint-url-input"
          className="text-xs font-medium text-[var(--orcia-text-secondary)]"
        >
          {catCopy.mcpEndpointUrlLabel}
        </label>
        <input
          id="admin-mcp-endpoint-url-input"
          data-testid="admin-mcp-endpoint-url-input"
          type="url"
          autoComplete="off"
          data-lpignore="true"
          data-1p-ignore="true"
          data-bwignore="true"
          data-form-type="other"
          value={endpointUrl}
          onChange={(e) => {
            setHasEditedUrl(true);
            setEndpointUrl(e.target.value);
          }}
          placeholder={catCopy.mcpEndpointUrlPlaceholder}
          disabled={!canMutate || isTesting}
          className="rounded border border-[var(--orcia-border-subtle)] bg-[var(--orcia-surface-card)] px-2.5 py-1.5 text-xs text-[var(--orcia-text-primary)]"
        />
        {!trimmedEndpointUrl && (
          <p
            data-testid="admin-mcp-endpoint-empty-hint"
            className="text-[11px] text-[var(--orcia-text-secondary)]"
          >
            {catCopy.mcpEndpointUrlRequiredHint}
          </p>
        )}
      </div>

      <AdminMcpTestBenchCard
        endpointUrl={trimmedEndpointUrl}
        steps={steps}
        discoveredCapabilities={discoveredCapabilities}
        canActivate={canMutate && canActivate}
        isTesting={isTesting}
        labels={dict.remoteServiceTestBench}
        onRunTestBench={
          canMutate
            ? () => {
                void handleRunTestBench();
              }
            : undefined
        }
        onActivateService={handleActivateService}
      />

      <AdminMcpAppPinningPanel isFr={isFr} canMutate={canMutate} />
    </div>
  );
}
