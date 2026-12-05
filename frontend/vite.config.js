import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
  // `npm test` runs tests/*.test.* against a RUNNING API (see README). They call Reset, so use a dev database.
  test: { include: ["tests/**/*.test.{js,jsx}"], testTimeout: 60000, fileParallelism: false },
});
