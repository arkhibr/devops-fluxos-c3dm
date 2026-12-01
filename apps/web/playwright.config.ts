import { defineConfig, devices } from '@playwright/test'

// Testes ponta a ponta do cenário 19. Eles não sobem a aplicação: esperam a web
// e a API já em execução, por exemplo com cenarios/19-integracao-ponta-a-ponta/compose.yml.
export default defineConfig({
  testDir: './e2e',
  forbidOnly: !!process.env.CI,
  retries: 0,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }], ['json', { outputFile: 'resultado-e2e.json' }]] : 'list',
  use: {
    baseURL: process.env.WEB_URL ?? 'http://localhost:8081',
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
})
