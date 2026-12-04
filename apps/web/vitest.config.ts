import path from "node:path";
import { coverageConfigDefaults, defineConfig } from "vitest/config";

const isCoverageRun = process.argv.includes("--coverage");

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
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/__tests__/vitest.setup.ts"],
    include: ["src/__tests__/**/*.test.{ts,tsx}"],
    maxWorkers: resolveVitestMaxWorkers(),
    ...(isCoverageRun ? { testTimeout: 15000 } : {}),
    coverage: {
      provider: "v8",
      reporter: ["text", "json-summary"],
      include: ["src/**/*.{ts,tsx}"],
      exclude: [
        ...coverageConfigDefaults.exclude,
        "**/packages/api-client/src/generated/**",
        "src/__tests__/**",
      ],
    },
  },
});
