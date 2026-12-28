import { coverageConfigDefaults, defineConfig } from "vitest/config";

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
  test: {
    environment: "jsdom",
    globals: true,
    include: ["src/__tests__/**/*.test.{ts,tsx}"],
    maxWorkers: resolveVitestMaxWorkers(),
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
