import { OrciaIcon } from "@orcia/ui";
import React from "react";

export interface WorkspaceSourcesColdStartBannerProps {
  readonly bannerText: string;
  readonly ctaLabel: string;
  readonly onOpenMyAccount: () => void;
}

export function WorkspaceSourcesColdStartBanner({
  bannerText,
  ctaLabel,
  onOpenMyAccount,
}: WorkspaceSourcesColdStartBannerProps): React.ReactElement {
  return (
    <div
      data-testid="rag-passthrough-cold-start-banner"
      className="flex flex-col gap-2.5 rounded-xl border border-[var(--color-badge-cobalt-border)] bg-[var(--color-badge-cobalt-bg)] px-4 py-2.5 text-xs text-[var(--color-foreground)] sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="flex items-center gap-2">
        <OrciaIcon name="plug" size={15} className="shrink-0 text-[var(--color-primary-cobalt)]" />
        <span>{bannerText}</span>
      </div>
      <button
        type="button"
        data-testid="open-my-account-passthrough-cta"
        onClick={onOpenMyAccount}
        className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm shrink-0 whitespace-nowrap"
      >
        {ctaLabel}
      </button>
    </div>
  );
}
