import { defineConfig } from "@playwright/test"
import { fileURLToPath } from "node:url"

const root = fileURLToPath(new URL("..", import.meta.url))
const deployedUrl = process.env.GOCRACKIT_BASE_URL

export default defineConfig({
  testDir: "./tests",
  workers: 1,
  reporter: "list",
  use: {
    baseURL: deployedUrl ?? "http://127.0.0.1:5173",
    channel: process.env.GOCRACKIT_BROWSER_CHANNEL,
    viewport: { width: 1360, height: 1000 },
  },
  webServer: deployedUrl ? undefined : [
    {
      command: "python -m uvicorn server.app:app --host 127.0.0.1 --port 8000",
      cwd: root,
      url: "http://127.0.0.1:8000/api/sessions",
      reuseExistingServer: true,
    },
    {
      command: "npm run dev",
      url: "http://127.0.0.1:5173",
      reuseExistingServer: true,
    },
  ],
})
