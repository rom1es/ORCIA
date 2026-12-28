import { createOrciaApiClient } from "@orcia/api-client";
import {
  ContextualHelpColumnAndCenter,
  OrciaDataCard,
  OrciaIcon,
  OrciaIntegratedPageHeader,
  type UiContextualHelpArticleView,
  type UiHelpArticleLayer,
} from "@orcia/ui";
import { createRoute } from "@tanstack/react-router";
import React, { useEffect, useMemo, useState } from "react";
import { useOrciaToast } from "../components/OrciaToastProvider";
import { useShellNavigation } from "../components/ShellContainer";
import { useI18n } from "../i18n";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { Route as rootRoute } from "./__root";
import { validateOrciaRouteSearch } from "./searchSchema";

export function HelpCenterRouteView(): React.ReactElement {
  const { dictionary, locale } = useI18n();
  const {
    navigateToRoute,
    helpColumnOpen,
    toggleHelpColumn,
    openCommandPalette,
  } = useShellNavigation();
  const { showToast } = useOrciaToast();
  const isAuthenticated = useAuthSessionStore((s) => s.isAuthenticated);
  const roles = useAuthSessionStore((s) => s.roles);
  const readOnlyObserver = useAuthSessionStore((s) => s.readOnlyObserver);
  const isAdmin =
    !readOnlyObserver &&
    roles.some((r) => r === "PLATFORM_ADMIN" || r === "ARCHITECT" || r === "TEAM_LEAD");
  const showTechnicalMetadata = !readOnlyObserver && roles.includes("PLATFORM_ADMIN");

  const copy = dictionary.ontologyGlossary;
  const apiClient = useMemo(() => createOrciaApiClient({ baseUrl: "" }), []);

  const fallbackArticle: UiContextualHelpArticleView = useMemo(
    () => ({
      resourceId: `help-base-help-${locale}`,
      uri: `orcia://system/help/help/${locale}`,
      title: copy.helpCenterOverviewTitle,
      version: "",
      lang: locale,
      layer: "BASE",
      packName: "core",
      boundRoutes: ["/help"],
      summaryWhatFor: copy.helpCenterOverviewSummary,
      stepByStepItems: [copy.helpCenterStep1, copy.helpCenterStep2],
      keyTermsItems: [copy.helpCenterKeyTerm1, copy.helpCenterKeyTerm2, copy.helpCenterKeyTerm3],
      faqItems: [copy.helpCenterFaq1],
      realExampleText: copy.helpCenterRealExample,
      commonPitfallsItems: [copy.helpCenterCommonPitfall1],
      casKey: "cas/help-center-overview",
      sha256: "sha256-help-center",
      previousVersion: null,
    }),
    [copy, locale],
  );

  const [resolvedArticle, setResolvedArticle] = useState<UiContextualHelpArticleView | null>(null);
  const [resolvedLayers, setResolvedLayers] = useState<readonly UiHelpArticleLayer[]>([]);
  const [resolvedCacheKey, setResolvedCacheKey] = useState<string>(
    `help:route:/help:core:${locale}`,
  );
  const [resolvedPrefill, setResolvedPrefill] = useState<string | null>(null);
  const [rollbackAvailable, setRollbackAvailable] = useState<boolean>(false);

  useEffect(() => {
    if (!isAuthenticated) {
      setResolvedArticle(null);
      return;
    }
    let cancelled = false;
    void apiClient
      .resolveContextualHelp("/help", locale, "core")
      .then((res) => {
        if (cancelled || !res?.active_article) return;
        const art = res.active_article;
        setResolvedArticle({
          resourceId: art.resource_id,
          uri: art.uri,
          title: art.title,
          version: art.version,
          lang: art.lang,
          layer: art.layer,
          packName: art.pack_name ?? null,
          boundRoutes: art.bound_routes,
          summaryWhatFor: art.summary_what_for,
          stepByStepItems:
            art.step_by_step_items.length > 0
              ? art.step_by_step_items
              : fallbackArticle.stepByStepItems,
          keyTermsItems:
            art.key_terms_items.length > 0
              ? art.key_terms_items
              : fallbackArticle.keyTermsItems,
          faqItems: art.faq_items.length > 0 ? art.faq_items : fallbackArticle.faqItems,
          realExampleText: art.real_example_text ?? fallbackArticle.realExampleText,
          commonPitfallsItems:
            art.common_pitfalls_items && art.common_pitfalls_items.length > 0
              ? art.common_pitfalls_items
              : fallbackArticle.commonPitfallsItems,
          casKey: art.cas_key,
          sha256: art.sha256,
          previousVersion: art.previous_version ?? null,
        });
        setResolvedLayers(res.merged_layers);
        setResolvedCacheKey(res.redis_cache_key);
        setResolvedPrefill(res.ask_assistant_prefill || null);
        setRollbackAvailable(
          Boolean(res.previous_version_available ?? res.rollback_available),
        );
      })
      .catch((err: unknown) => {
        console.warn("[help-center] fallback to localized overview:", err);
      });
    return () => {
      cancelled = true;
    };
  }, [apiClient, fallbackArticle, isAuthenticated, locale]);

  const handleToggleHelpDrawer = (): void => {
    const nextOpen = !helpColumnOpen;
    toggleHelpColumn?.();
    showToast(
      nextOpen ? copy.helpCenterDrawerToggledOpenMsg : copy.helpCenterDrawerToggledClosedMsg,
      "info",
    );
  };

  return (
    <div
      data-testid="help-menu-center-view"
      className="flex h-full min-h-0 flex-1 flex-col bg-[var(--color-surface-bg)]"
    >
      <OrciaIntegratedPageHeader
        testId="help-page-header"
        icon="help"
        title={copy.helpCenterPageTitle}
        subtitle={copy.helpCenterPageSubtitle}
        secondaryActions={
          <>
            <button
              type="button"
              data-testid="open-orcia-showcase-site-btn"
              onClick={() => navigateToRoute("/showcase")}
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
            >
              <OrciaIcon name="globe" size={14} />
              <span>{copy.helpCenterShowcaseBtnLabel}</span>
            </button>
            <button
              type="button"
              data-testid="help-toggle-drawer-btn"
              aria-pressed={helpColumnOpen}
              onClick={handleToggleHelpDrawer}
              className="orcia-ds-btn orcia-ds-btn-secondary orcia-ds-btn-sm"
            >
              <OrciaIcon name="help" size={14} />
              <span>{copy.helpCenterToggleDrawerBtnLabel}</span>
            </button>
          </>
        }
        primaryAction={
          <button
            type="button"
            data-testid="help-open-command-palette-btn"
            onClick={() => openCommandPalette?.()}
            className="orcia-ds-btn orcia-ds-btn-primary orcia-ds-btn-sm"
          >
            <OrciaIcon name="search" size={14} />
            <span>{copy.helpCenterCommandPaletteBtnLabel}</span>
          </button>
        }
      />

      <div className="min-h-0 flex-1 overflow-y-auto px-6 py-5">
        <div className="mx-auto max-w-7xl space-y-5">
          <div
            data-testid="help-quick-reference-grid"
            className="grid grid-cols-1 gap-4 md:grid-cols-2"
          >
            <section
              data-testid="help-quick-reference-card"
              className="space-y-2.5 rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] p-5 shadow-[var(--shadow-card)]"
            >
              <div className="flex items-center gap-2 text-sm font-semibold text-[var(--color-foreground)]">
                <OrciaIcon name="help" size={16} className="text-[var(--color-primary-cobalt)]" />
                <h2>{copy.helpCenterSidebarCardTitle}</h2>
              </div>
              <p className="text-xs leading-relaxed text-[var(--color-muted-foreground)]">
                {copy.helpCenterSidebarCardBodyBefore}
                <strong>{copy.helpCenterSidebarCardPlatformTerm}</strong>
                {copy.helpCenterSidebarCardBodyMid}
                <strong>{copy.helpCenterSidebarCardSpaceTerm}</strong>
                {copy.helpCenterSidebarCardBodyAfter}
              </p>
            </section>

            <section
              data-testid="help-keyboard-shortcuts-card"
              className="space-y-2.5 rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-card)] p-5 shadow-[var(--shadow-card)]"
            >
              <div className="flex items-center gap-2 text-sm font-semibold text-[var(--color-foreground)]">
                <OrciaIcon
                  name="cmdkShortcut"
                  size={16}
                  className="text-[var(--color-primary-cobalt)]"
                />
                <h2>{copy.helpCenterShortcutsCardTitle}</h2>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-xs">
                  <tbody className="divide-y divide-[var(--color-border)]">
                    <tr>
                      <td className="py-2 text-[var(--color-muted-foreground)]">
                        {copy.helpCenterShortcutSidebarLabel}
                      </td>
                      <td className="py-2 text-right">
                        <kbd className="rounded border border-[var(--color-border)] bg-[var(--color-surface-base)] px-2 py-0.5 font-mono text-[11px]">
                          [
                        </kbd>
                      </td>
                    </tr>
                    <tr>
                      <td className="py-2 text-[var(--color-muted-foreground)]">
                        {copy.helpCenterShortcutSearchLabel}
                      </td>
                      <td className="py-2 text-right">
                        <kbd className="rounded border border-[var(--color-border)] bg-[var(--color-surface-base)] px-2 py-0.5 font-mono text-[11px]">
                          ⌘K
                        </kbd>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </section>
          </div>

          <ContextualHelpColumnAndCenter
            mode="HELP_MENU_CENTER"
            route="/help"
            pack="core"
            redisCacheKey={resolvedCacheKey}
            mergedLayers={resolvedLayers}
            article={resolvedArticle ?? fallbackArticle}
            rollbackAvailable={rollbackAvailable}
            isAdmin={isAdmin}
            showTechnicalMetadata={showTechnicalMetadata}
            askAssistantPrefill={resolvedPrefill ?? undefined}
            labels={dictionary.contextualHelpHybrid}
          />

          <OrciaDataCard
            testId="help-showcase-site-banner"
            icon="globe"
            title={copy.helpCenterShowcaseTitle}
          >
            <p className="m-0 text-[13px] text-[var(--color-muted-foreground)]">
              {copy.helpCenterShowcaseDesc}
            </p>
          </OrciaDataCard>
        </div>
      </div>
    </div>
  );
}

export const Route = createRoute({
  getParentRoute: () => rootRoute,
  path: "/help",
  validateSearch: validateOrciaRouteSearch,
  component: HelpCenterRouteView,
});
