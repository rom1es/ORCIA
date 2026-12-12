import path from "node:path";
import { coverageConfigDefaults, defineConfig } from "vitest/config";

const isCoverageRun = process.argv.includes("--coverage");
const DEBUG_PRINT_LIMIT = process.env.DEBUG_PRINT_LIMIT ?? "1000";
process.env.DEBUG_PRINT_LIMIT = DEBUG_PRINT_LIMIT;

const PURE_NODE_TEST_FILES: string[] = [
  "src/__tests__/anti-jargon-and-secrets-ui-audit.test.ts",
  "src/__tests__/client-error-code-contract-audit.test.ts",
  "src/__tests__/css-class-integrity-audit.test.ts",
  "src/__tests__/e2e-openapi-helper-audit.test.ts",
  "src/__tests__/e2e-testids-sync-audit.test.ts",
  "src/__tests__/i18n-dictionary-parity-and-jargon-audit.test.ts",
  "src/__tests__/i18n-hardcoded-locale-ast-audit.test.ts",
  "src/__tests__/no-direct-fetch-or-eventsource-audit.test.ts",
  "src/__tests__/no-hidden-legacy-panels-audit.test.ts",
  "src/__tests__/client-error-code-resolution.test.ts",
  "src/__tests__/e2e-campaign-dir.test.ts",
  "src/__tests__/gemini-protocol-mode-resolution.test.ts",
  "src/__tests__/scope-switcher-and-org-sync.test.tsx",
  "src/__tests__/story-31-3-autocomplete-collision.test.ts",
];

const ISOLATED_JSDOM_TEST_FILES: string[] = [
  "src/__tests__/story-29-4-canonical-header-and-visual-grammar.test.tsx",
  "src/__tests__/auth-logout-incognito-and-temp-password.test.tsx",
  "src/__tests__/story-25-2-shell-9-items-org-admin-and-unified-scope.test.tsx",
  "src/__tests__/story-28-1-single-workspace-header-and-zero-uuid.test.tsx",
  "src/__tests__/action-item-32-4-studio-prehydration-guard.test.tsx",
  "src/__tests__/story-16-4-reflexive-trace-wiring-and-f5.test.tsx",
  "src/__tests__/story-31-6-composer-unlink-and-autocomplete.test.tsx",
  "src/__tests__/story-7-1-studio-autonomy-contract-modal-and-f5.test.tsx",
];

function resolveVitestMaxWorkers(): number {
  const raw = process.env.VITEST_MAX_WORKERS;
  if (raw !== undefined) {
    const trimmed = raw.trim();
    const parsed = Number.parseInt(trimmed, 10);
    if (Number.isInteger(parsed) && parsed > 0 && String(parsed) === trimmed) {
      return parsed;
    }
  }
  return 4;
}

export default defineConfig({
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
      "@orcia/ui": path.resolve(__dirname, "../../packages/ui/src/index.ts"),
    },
  },
  test: {
    globals: true,
    env: {
      DEBUG_PRINT_LIMIT,
    },
    maxWorkers: resolveVitestMaxWorkers(),
    poolOptions: {
      forks: { isolate: false },
      threads: { isolate: true },
    },
    ...(isCoverageRun ? { testTimeout: 15000 } : {}),
    coverage: {
      provider: "v8",
      reporter: ["text", "json-summary"],
      include: ["src/**/*.{ts,tsx}"],
      exclude: [
        ...coverageConfigDefaults.exclude,
        "**/packages/api-client/src/generated/**",
        "src/__tests__/**",
        // Pure browser entrypoint: mounts React root on #root and imports virtual:orcia-tailwind.css
        "src/main.tsx",
      ],
    },
    projects: [
      {
        extends: true,
        test: {
          name: "node",
          pool: "forks",
          environment: "node",
          setupFiles: [],
          include: PURE_NODE_TEST_FILES,
        },
      },
      {
        extends: true,
        test: {
          name: "jsdom-isolated",
          pool: "threads",
          environment: "jsdom",
          setupFiles: ["./src/__tests__/vitest.setup.ts"],
          include: ISOLATED_JSDOM_TEST_FILES,
        },
      },
      {
        extends: true,
        test: {
          name: "jsdom",
          pool: "forks",
          environment: "jsdom",
          setupFiles: ["./src/__tests__/vitest.setup.ts"],
          include: ["src/__tests__/**/*.test.{ts,tsx}"],
          exclude: [...PURE_NODE_TEST_FILES, ...ISOLATED_JSDOM_TEST_FILES],
        },
      },
    ],
  },
});
