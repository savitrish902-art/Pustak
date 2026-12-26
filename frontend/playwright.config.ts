import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  timeout: 120_000,
  use: {
    baseURL: 'http://127.0.0.1:5174',
    browserName: 'chromium',
    channel: process.env.PLAYWRIGHT_BROWSER_CHANNEL || undefined,
    trace: 'retain-on-failure',
  },
  webServer: [
    {
      command: 'python ../backend/e2e_server.py',
      url: 'http://127.0.0.1:8765/ready',
      reuseExistingServer: false,
      timeout: 300_000,
    },
    {
      command: 'npm run build && npm run preview -- --host 127.0.0.1 --port 5174 --strictPort',
      url: 'http://127.0.0.1:5174',
      env: { VITE_API_URL: 'http://127.0.0.1:8765/api/v1' },
      reuseExistingServer: false,
      timeout: 300_000,
    },
  ],
});
