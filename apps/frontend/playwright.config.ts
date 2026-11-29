import { defineConfig, devices } from '@playwright/test'

/**
 * End-to-end tests run against the full Docker Compose stack (nginx + API + PostgreSQL):
 *   docker compose up -d --build
 *   docker compose exec api python -m src.cli seed   # creates the demo.admin account
 *   npm run test:e2e
 * Tests create their own data through the API, so they can run against any seeded stack.
 */
export default defineConfig({
  testDir: './e2e',
  testMatch: '**/*.e2e.ts',
  // One worker: the login rate limit is per client IP, and every test signs in.
  workers: 1,
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  timeout: 60_000,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://localhost:8080',
    locale: 'uk-UA',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
})
