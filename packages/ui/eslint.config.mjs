import tseslint from "typescript-eslint";
import reactHooks from "eslint-plugin-react-hooks";

export default [
  {
    ignores: ["dist/**"],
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
      "src/components/AgentStudioCardItem.tsx",
      "src/components/FormattedMarkdownContent.tsx",
      "src/components/SkillStudioCardItem.tsx",
      "src/components/latexMathRenderer.ts",
      "src/components/markdownPluginRegistry.ts",
      "src/components/pluginWebviewProtocol.ts",
      "src/components/plugins/mermaidRuntimeLoader.ts",
      "src/primitives/AssistantResponseFooterActionsAndCitations.tsx",
      "src/primitives/LoginTwoFactorStepPanel.tsx",
      "src/primitives/UserSettingsPassthroughTab.tsx",
      "src/shell/PermissionBrokerCard.tsx",
    ],
    rules: {
      "no-console": ["error", { allow: ["warn", "error", "debug"] }],
    },
  },
  // Legacy ratchet allowlist (burn-down tracked in epic-agent-guardrails-hardening TLR)
  {
    files: [
      "src/components/PluginWebviewFrame.tsx",
      "src/components/plugins/mermaidPlugin.tsx",
      "src/primitives/ContextualHelpColumnView.tsx",
      "src/primitives/OrciaSearchableSelect.tsx",
      "src/primitives/OrciaToastContainer.tsx",
      "src/shell/AppShell.tsx",
    ],
    rules: {
      "react-hooks/exhaustive-deps": "off",
    },
  },
];
