import React from "react";
import { OrciaIcon, type OrciaIconName } from "../components/icons";

export interface OrciaIntegratedPageHeaderProps {
  /** Primary page title rendered inside the semantic `<h1>` heading. */
  readonly title: string;
  /** Optional concise single-line intent subtitle rendered below the title. */
  readonly subtitle?: string;
  /** Optional monochrome icon key from `ORCIA_ICONS`. */
  readonly icon?: OrciaIconName;
  /** Optional status or scope badge rendered inline beside the `<h1>`. */
  readonly contextBadge?: React.ReactNode;
  /** Optional secondary actions aligned to the left of the primary CTA. */
  readonly secondaryActions?: React.ReactNode;
  /** Optional additional right-aligned action group. */
  readonly actions?: React.ReactNode;
  /** Optional right-aligned primary Cobalt CTA (at most one per header). */
  readonly primaryAction?: React.ReactNode;
  /** Optional underline tab strip (`<OrciaTabStrip variant="underline" />`) flush with the header bottom hairline. */
  readonly tabs?: React.ReactNode;
  /** Optional scope switcher or contextual filter bar placed in Tier-2. */
  readonly scopeBar?: React.ReactNode;
  /** Optional page-level alert banner rendered strictly beneath the `<header>`. */
  readonly alertSlot?: React.ReactNode;
  /** Compact vertical rhythm (e.g. Assistant view) maximizing main content height. */
  readonly compact?: boolean;
  /** Optional `data-testid` applied to the flush `<header>` element. */
  readonly testId?: string;
  /** Optional override for the `<h1>` element's `data-testid` (defaults to `${testId}-title`). */
  readonly titleTestId?: string;
  /** Optional override for the `<p>` subtitle element's `data-testid` (defaults to `${testId}-subtitle`). */
  readonly subtitleTestId?: string;
  /** Optional extra CSS class names on the `<header>` element. */
  readonly className?: string;
}

/**
 * Full-width integrated Direction C page header without detached floating card chrome.
 * Reuses `.orcia-ds-page-header-*` typography and icon anatomy, aligns underline tabs
 * flush with the bottom hairline, and renders page-level alerts directly beneath `<header>`.
 */
export function OrciaIntegratedPageHeader({
  title,
  subtitle,
  icon,
  contextBadge,
  secondaryActions,
  actions,
  primaryAction,
  tabs,
  scopeBar,
  alertSlot,
  compact = false,
  testId,
  titleTestId,
  subtitleTestId,
  className,
}: OrciaIntegratedPageHeaderProps): React.ReactElement {
  const hasActions = Boolean(secondaryActions || actions || primaryAction);
  const hasTabs = Boolean(tabs);
  const hasTier2 = Boolean(tabs || scopeBar);

  const headerClassName = [
    "orcia-ds-page-header",
    "orcia-ds-integrated-page-header",
    compact ? "orcia-ds-integrated-page-header--compact" : "",
    hasTabs ? "orcia-ds-integrated-page-header--with-tabs" : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div
      className="orcia-ds-integrated-page-header-region"
      data-testid={testId ? `${testId}-region` : undefined}
    >
      <header data-testid={testId} className={headerClassName}>
        <div className="orcia-ds-page-header-tier1">
          <div className="orcia-ds-page-header-identity">
            {icon ? (
              <span className="orcia-ds-page-header-icon" aria-hidden="true">
                <OrciaIcon name={icon} size={20} />
              </span>
            ) : null}
            <div className="orcia-ds-page-header-copy">
              <div className="orcia-ds-page-header-title-row">
                <h1
                  data-testid={titleTestId ?? (testId ? `${testId}-title` : undefined)}
                  className="orcia-ds-page-header-title"
                >
                  {title}
                </h1>
                {contextBadge}
              </div>
              {subtitle ? (
                <p
                  data-testid={subtitleTestId ?? (testId ? `${testId}-subtitle` : undefined)}
                  className="orcia-ds-page-header-subtitle"
                >
                  {subtitle}
                </p>
              ) : null}
            </div>
          </div>

          {hasActions ? (
            <div
              data-testid={testId ? `${testId}-actions` : undefined}
              className="orcia-ds-page-header-actions"
            >
              {secondaryActions}
              {actions}
              {primaryAction}
            </div>
          ) : null}
        </div>

        {hasTier2 ? (
          <div
            data-testid={testId ? `${testId}-tier2` : undefined}
            className="orcia-ds-integrated-page-header-tier2"
          >
            {tabs ? (
              <div className="orcia-ds-integrated-page-header-tabs">{tabs}</div>
            ) : null}
            {scopeBar ? (
              <div className="orcia-ds-integrated-page-header-scope">{scopeBar}</div>
            ) : null}
          </div>
        ) : null}
      </header>

      {alertSlot ? (
        <div
          data-testid={testId ? `${testId}-alert-slot` : undefined}
          className="orcia-ds-integrated-page-header-alert-slot"
        >
          {alertSlot}
        </div>
      ) : null}
    </div>
  );
}
