import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  use: {
    baseURL: 'http://127.0.0.1:4300',
    browserName: 'chromium',
  },
  webServer: {
    command: 'make start-e2e',
    url: 'http://127.0.0.1:4300/',
    reuseExistingServer: false,
    timeout: 180_000,
  },
});
