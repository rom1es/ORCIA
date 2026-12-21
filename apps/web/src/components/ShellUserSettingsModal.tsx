import {
  UserSettingsModalDialog,
  type UiLocalePreference,
  type UiUserSettingsTabKey,
} from "@orcia/ui";
import React, { useEffect, useState } from "react";
import { frDictionary } from "../i18n/locales/fr";
import type { TranslationDictionary } from "../i18n/types";
import { useAuthSessionStore } from "../stores/authSessionStore";
import { useSidebarAccountSettings } from "./useSidebarAccountSettings";

export type SidebarAccountSettingsController = ReturnType<typeof useSidebarAccountSettings>;

export interface ShellUserSettingsModalProps {
  readonly userEmail: string;
  readonly userRole: string;
  readonly locale: UiLocalePreference;
  readonly labels?: TranslationDictionary["userAccountAndSettings"];
  readonly onLocaleChange: (locale: UiLocalePreference) => void;
  readonly onNavigate: (href: string) => void;
  readonly settings?: SidebarAccountSettingsController;
  readonly activeTab?: UiUserSettingsTabKey;
  readonly onSelectTab?: (tab: UiUserSettingsTabKey) => void;
}

function ShellUserSettingsModalView({
  userEmail,
  userRole,
  locale,
  labels = frDictionary.userAccountAndSettings,
  onNavigate,
  settings,
  activeTab,
  onSelectTab,
}: ShellUserSettingsModalProps & {
  readonly settings: SidebarAccountSettingsController;
  readonly activeTab: UiUserSettingsTabKey;
  readonly onSelectTab: (tab: UiUserSettingsTabKey) => void;
}): React.ReactElement {
  const modalOpen = useAuthSessionStore((s) => s.userSettingsModalOpen);
  const modalInitialTab = useAuthSessionStore((s) => s.userSettingsModalInitialTab);
  const setModalOpen = useAuthSessionStore((s) => s.setUserSettingsModalOpen);
  const mustChangePassword = useAuthSessionStore((s) => s.mustChangePassword);

  useEffect(() => {
    if (modalInitialTab) {
      onSelectTab(modalInitialTab);
    }
  }, [modalInitialTab, onSelectTab]);

  return (
    <UserSettingsModalDialog
      open={modalOpen}
      onOpenChange={setModalOpen}
      activeTab={activeTab}
      onSelectTab={onSelectTab}
      userEmail={userEmail}
      userRole={userRole}
      theme={settings.theme}
      locale={locale}
      defaultAssistantHat={settings.defaultAssistantHat}
      assistantTone={settings.assistantTone}
      personalInstructions={settings.personalInstructions}
      autoOpenHelp={settings.autoOpenHelp}
      notificationsEnabled={settings.notificationsEnabled}
      twoFactorMode={settings.twoFactorMode}
      mcpTokens={settings.mcpTokens}
      lastIssuedPlaintext={settings.lastIssuedPlaintext}
      isSavingPreferences={settings.isSavingPrefs}
      preferencesError={settings.prefsError}
      preferencesSavedMessage={settings.prefsSavedMsg}
      isSubmittingMcp={settings.isSubmittingMcp}
      mcpError={settings.mcpError}
      labels={labels}
      accountProfile={settings.accountProfile}
      passthroughConnectors={settings.passthroughConnectors}
      mustChangePassword={mustChangePassword}
      onUpdatePreferences={settings.handleUpdatePreferences}
      onNavigateAssistantBehavior={(uri) => {
        setModalOpen(false);
        onNavigate(uri);
      }}
      onSavePassthroughToken={settings.handleSavePassthrough}
      onRevokePassthroughToken={settings.handleRevokePassthrough}
      onChangePassword={settings.handleChangePassword}
      onCreateMcpToken={settings.handleCreateMcpToken}
      onRevokeMcpToken={settings.handleRevokeMcpToken}
    />
  );
}

function ShellUserSettingsModalStandalone(
  props: ShellUserSettingsModalProps,
): React.ReactElement {
  const { locale, labels = frDictionary.userAccountAndSettings, onLocaleChange } = props;
  const modalOpen = useAuthSessionStore((s) => s.userSettingsModalOpen);
  const [activeTab, setActiveTab] = useState<UiUserSettingsTabKey>("GENERAL");
  const settings = useSidebarAccountSettings({
    locale,
    modalOpen,
    activeTab,
    labels,
    onLocaleChange,
  });

  return (
    <ShellUserSettingsModalView
      {...props}
      settings={settings}
      activeTab={activeTab}
      onSelectTab={setActiveTab}
    />
  );
}

export function ShellUserSettingsModal(props: ShellUserSettingsModalProps): React.ReactElement {
  if (props.settings && props.activeTab && props.onSelectTab) {
    return (
      <ShellUserSettingsModalView
        {...props}
        settings={props.settings}
        activeTab={props.activeTab}
        onSelectTab={props.onSelectTab}
      />
    );
  }
  return <ShellUserSettingsModalStandalone {...props} />;
}
