import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    environment: "jsdom",
    coverage: {
      provider: "v8",
      thresholds: { lines: 75, branches: 80 },
      include: ["app/**/*.tsx"],
      reporter: ["text", "json-summary"],
    },
  },
});
