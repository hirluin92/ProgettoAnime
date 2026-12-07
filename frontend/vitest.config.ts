import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

export default defineConfig({
  // stesso alias «@/» di tsconfig, per provare i moduli che leggono i testi da i18n
  resolve: { alias: { "@": fileURLToPath(new URL(".", import.meta.url)) } },
  test: { exclude: ["e2e/**", "node_modules/**"] },
});
