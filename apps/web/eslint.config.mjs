import tseslint from "typescript-eslint";
import reactHooks from "eslint-plugin-react-hooks";

export default [
  {
    ignores: ["src/generated/**", "dist/**"],
  },
  {
    files: ["src/**/*.{ts,tsx}"],
    languageOptions: {
      parser: tseslint.parser,
      parserOptions: {
        ecmaVersion: "latest",
        sourceType: "module",
        ecmaFeatures: { jsx: true },
      },
    },
    plugins: {
      "@typescript-eslint": tseslint.plugin,
      "react-hooks": reactHooks,
    },
    rules: {
      "@typescript-eslint/no-explicit-any": "error",
      "react-hooks/rules-of-hooks": "error",
      "react-hooks/exhaustive-deps": "error",
      "no-console": ["error", { allow: ["warn", "error"] }],
      "no-restricted-syntax": [
        "error",
        {
          selector: "JSXAttribute[name.name='dangerouslySetInnerHTML']",
          message:
            "dangerouslySetInnerHTML is forbidden; use safe React rendering or approved sanitizers.",
        },
      ],
    },
  },
  // Legacy ratchet allowlist (burn-down tracked in epic-agent-guardrails-hardening TLR)
  {
    files: [
      "src/components/usePlatformSetupHydrationEffect.ts",
      "src/components/useShellContainerState.ts",
      "src/features/admin/connectors/useEnterpriseConnectorsController.ts",
      "src/features/admin/organization/CreateOrgUnitModal.tsx",
      "src/features/admin/organization/EditOrgUnitModal.tsx",
      "src/features/inbox/useInboxPanelController.ts",
      "src/features/inbox/useServerAssistantThreads.ts",
      "src/features/processes/ProcessesHubPage.tsx",
      "src/features/processes/studio/WorkflowFiveBlocksCanvas.tsx",
      "src/features/spaces/useSpaceActivePacks.ts",
      "src/features/workspaces/WorkspaceGlossaryAndOntologyTab.tsx",
      "src/routes/useOrgUnitsBlockActions.ts",
    ],
    rules: {
      "react-hooks/exhaustive-deps": "off",
    },
  },
];
