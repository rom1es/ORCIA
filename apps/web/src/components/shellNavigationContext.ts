import { createContext, useContext } from "react";
import type { EightFixedMenuKey, UiModuleKey } from "@orcia/ui";

export interface ShellNavigationContextValue {
  readonly activeModuleKey: UiModuleKey;
  readonly activeMenuKey: EightFixedMenuKey | null;
  readonly activeScopeId: string;
  readonly setActiveScopeId?: (scopeId: string) => void;
  readonly activeSpacePacksCount?: number;
  readonly setActiveSpacePacksCount?: (workspaceId: string, count: number | undefined) => void;
  readonly activeSpaceSourcesCount?: number;
  readonly setActiveSpaceSourcesCount?: (workspaceId: string, count: number | undefined) => void;
  readonly openNewSpaceModal?: () => void;
  readonly openCommandPalette?: () => void;
  readonly helpColumnOpen: boolean;
  readonly toggleHelpColumn?: () => void;
  readonly activeHelpSectionId: string | null;
  readonly disabledMenuKeys?: Partial<Record<EightFixedMenuKey, string>>;
  readonly navigateToRoute: (href: string) => void;
  readonly openHelpSection: (sectionId: string) => void;
}

export const ShellNavigationContext = createContext<ShellNavigationContextValue>({
  activeModuleKey: "cockpit",
  activeMenuKey: "cockpit",
  activeScopeId: "",
  setActiveScopeId: () => undefined,
  activeSpacePacksCount: undefined,
  setActiveSpacePacksCount: () => undefined,
  activeSpaceSourcesCount: undefined,
  setActiveSpaceSourcesCount: () => undefined,
  openNewSpaceModal: () => undefined,
  openCommandPalette: () => undefined,
  helpColumnOpen: true,
  toggleHelpColumn: () => undefined,
  activeHelpSectionId: null,
  navigateToRoute: () => undefined,
  openHelpSection: () => undefined,
});

export function useShellNavigation(): ShellNavigationContextValue {
  return useContext(ShellNavigationContext);
}
