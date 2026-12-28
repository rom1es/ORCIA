import type { EightFixedMenuKey, UiModuleKey } from "@orcia/ui";
import React from "react";
import type { TranslationDictionary } from "../i18n/types";
import { writeAssistantPrefillPrompt } from "./agentsAndSkillsBridgeStore";
import { buildContextualHelpArticle } from "./contextualHelpCatalog";
import { ShellContextualHelpColumn } from "./ShellContextualHelpColumn";

function resolveHelpTitleFallback(params: {
  readonly pathname: string | undefined;
  readonly activeMenuKey: EightFixedMenuKey | null;
  readonly safeModuleKey: UiModuleKey;
  readonly dictionary: TranslationDictionary;
}): string {
  const { pathname, activeMenuKey, safeModuleKey, dictionary } = params;
  const fallbacks = dictionary.contextualHelp.routeTitleFallbacks;
  if (pathname?.startsWith("/inbox")) {
    return fallbacks.inbox;
  }
  if (pathname?.startsWith("/showcase")) {
    return fallbacks.showcase;
  }
  if (pathname?.startsWith("/organization")) {
    return dictionary.fourZoneShell.organizationMenuLabel ?? fallbacks.organization;
  }
  return activeMenuKey
    ? (dictionary.fourZoneShell.menuEntries[activeMenuKey] ??
      dictionary.fourZoneShell.organizationMenuLabel ??
      dictionary.modulePages[safeModuleKey].subtitle)
    : dictionary.modulePages[safeModuleKey].subtitle;
}

export function renderShellZone4HelpColumn(params: {
  readonly isHelpCenterRoute: boolean;
  readonly pathname: string | undefined;
  readonly locale: "fr" | "en";
  readonly activeMenuKey: EightFixedMenuKey | null;
  readonly safeModuleKey: UiModuleKey;
  readonly activeHelpSectionId: string | null;
  readonly assistantDisabled: boolean;
  readonly fallbackWorkspaceId?: string;
  readonly dictionary: TranslationDictionary;
  readonly hasOnNavigateProp: boolean;
  readonly onSelectModuleAndNavigate: (
    menuKey: EightFixedMenuKey | null,
    moduleKey: UiModuleKey,
    route: string,
  ) => void;
  readonly onDispatchNavigation: (href: string) => void;
}): React.ReactNode {
  const {
    isHelpCenterRoute,
    pathname,
    locale,
    activeMenuKey,
    safeModuleKey,
    activeHelpSectionId,
    assistantDisabled,
    fallbackWorkspaceId,
    dictionary,
    hasOnNavigateProp,
    onSelectModuleAndNavigate,
    onDispatchNavigation,
  } = params;

  if (isHelpCenterRoute) {
    return undefined;
  }

  const helpTitleFallback = resolveHelpTitleFallback({
    pathname,
    activeMenuKey,
    safeModuleKey,
    dictionary,
  });

  const contextualHelpArticle = buildContextualHelpArticle({
    activeMenuKey: activeMenuKey ?? "cockpit",
    pathname,
    locale,
    title: helpTitleFallback,
    defaultSummary: dictionary.modulePages[safeModuleKey].description,
  });

  return (
    <ShellContextualHelpColumn
      pathname={pathname}
      locale={locale}
      contextualHelpArticle={contextualHelpArticle}
      activeHelpSectionId={activeHelpSectionId}
      labels={dictionary.contextualHelpHybrid}
      autonomousBadgeLabels={dictionary.autonomousSupervision.badge}
      onAskAssistant={(_route, prefillPrompt) => {
        if (assistantDisabled) return;
        if (prefillPrompt?.trim()) {
          writeAssistantPrefillPrompt(prefillPrompt.trim());
        }
        const target = fallbackWorkspaceId
          ? `/spaces/${encodeURIComponent(fallbackWorkspaceId)}/assistant`
          : "/cockpit";
        if (hasOnNavigateProp) {
          onSelectModuleAndNavigate("assistant", "inbox", target);
        } else {
          onDispatchNavigation(target);
        }
      }}
    />
  );
}
