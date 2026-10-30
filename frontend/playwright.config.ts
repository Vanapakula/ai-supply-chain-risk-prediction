import { defineConfig, devices } from '@playwright/test'

// E2E runs against the real FastAPI app serving the production build (run `npm run build` first;
// `make e2e` does this). The server uses its own SQLite file and artifacts folder, freshly reset.
const ENV = 'DATABASE_URL=sqlite:///./data/e2e.db ARTIFACTS_DIR=./artifacts-e2e'

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: 'http://127.0.0.1:8765',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: {
    command:
      `cd ../backend && ${ENV} APP_ENV=demo uv run alembic upgrade head && ` +
      `${ENV} uv run python -m scripts.reset_demo && ` +
      `${ENV} APP_ENV=demo uv run uvicorn app.main:app --host 127.0.0.1 --port 8765`,
    url: 'http://127.0.0.1:8765/api/ready',
    reuseExistingServer: false,
    timeout: 120_000,
    stdout: 'ignore',
    stderr: 'pipe',
  },
})
