import { OrciaButton, OrciaDataCard } from "@orcia/ui";
import React, { useState } from "react";
import { formatI18nTemplate, useI18n } from "../../i18n";

export interface SpaceNoActivePacksEmptyStateProps {
  readonly domain: "agents" | "processes";
  readonly workspaceId: string;
  readonly workspaceName?: string;
  readonly canManagePacks: boolean;
  readonly onNavigateToPacks: (route: string) => void;
  readonly testId?: string;
}

export function SpaceNoActivePacksEmptyState({
  domain,
  workspaceId,
  workspaceName,
  canManagePacks,
  onNavigateToPacks,
  testId = "space-no-active-packs-empty-state",
}: SpaceNoActivePacksEmptyStateProps): React.ReactElement {
  const { dictionary } = useI18n();
  const copy = dictionary.spaceScopedCapabilities.emptyPacks;
  const [copiedFeedback, setCopiedFeedback] = useState<string | null>(null);

  const title = domain === "agents" ? copy.agentsTitle : copy.processesTitle;
  const description = canManagePacks
    ? domain === "agents"
      ? copy.agentsDescriptionManager
      : copy.processesDescriptionManager
    : domain === "agents"
      ? copy.agentsDescriptionNonManager
      : copy.processesDescriptionNonManager;

  const packsRoute = `/spaces/${encodeURIComponent(workspaceId)}/packs`;

  const handleCopyRequest = () => {
    const requestText = formatI18nTemplate(copy.copyRequestTemplate, {
      spaceName: (workspaceName ?? workspaceId).trim() || workspaceId,
    });
    if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
      void navigator.clipboard.writeText(requestText).catch((err: unknown) => {
        console.warn("[space_empty_packs.copy_request] clipboard write failed:", err);
      });
    }
    setCopiedFeedback(copy.copiedRequestFeedback);
  };

  return (
    <OrciaDataCard
      testId={testId}
      icon={domain === "agents" ? "agents" : "processes"}
      title={title}
      subtitle={description}
    >
      <div className="flex flex-wrap items-center gap-3">
        {canManagePacks ? (
          <OrciaButton
            variant="primary"
            size="sm"
            testId="space-empty-packs-activate-btn"
            onClick={() => onNavigateToPacks(packsRoute)}
          >
            {copy.activatePacksCta}
          </OrciaButton>
        ) : (
          <>
            <OrciaButton
              variant="secondary"
              size="sm"
              testId="space-empty-packs-copy-request-btn"
              onClick={handleCopyRequest}
            >
              {copy.copyRequestCta}
            </OrciaButton>
            {copiedFeedback ? (
              <span
                role="status"
                data-testid="space-empty-packs-copied-feedback"
                className="text-xs font-medium"
                style={{ color: "var(--color-gate-emerald)" }}
              >
                {copiedFeedback}
              </span>
            ) : null}
          </>
        )}
      </div>
    </OrciaDataCard>
  );
}
