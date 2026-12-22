import { defineConfig, devices } from '@playwright/test'

const STORYBOOK = 'http://127.0.0.1:6007'
const APP = 'http://127.0.0.1:4173'

// Slow level: visual regression against references rendered in CI, and end-to-end flows.
// Both serve the built outputs: run "pnpm run build" and "pnpm run build-storybook" first.
export default defineConfig({
  testDir: 'tests',
  snapshotPathTemplate: 'ui/visual/{arg}{ext}',
  updateSnapshots: 'none',
  forbidOnly: true,
  reporter: [['list']],
  use: { ...devices['Desktop Chrome'], colorScheme: 'light' },
  projects: [
    { name: 'visual', testDir: 'tests/visual', use: { baseURL: STORYBOOK } },
    { name: 'e2e', testDir: 'tests/e2e', use: { baseURL: APP } },
  ],
  webServer: [
    {
      command: 'pnpm exec vite preview --outDir storybook-static --port 6007 --strictPort --host 127.0.0.1 --bypass-lock',
      url: `${STORYBOOK}/index.json`,
      reuseExistingServer: false,
    },
    {
      command: 'pnpm exec vite preview --port 4173 --strictPort --host 127.0.0.1 --bypass-lock',
      url: APP,
      reuseExistingServer: false,
    },
  ],
})
