import { expect, test } from '@playwright/test'

// A versão e o ambiente que a API em execução deve informar. O compose do
// cenário 19 define os dois valores; fora dele, informe-os pelas variáveis.
const versao = process.env.VERSAO_ESPERADA ?? 'integracao'
const ambiente = process.env.AMBIENTE_ESPERADO ?? 'integracao'

test('a página mostra a versão informada pela API real', async ({ page }) => {
  const respostaDaApi = page.waitForResponse('**/api/v1/versao')
  await page.goto('/')

  const resposta = await respostaDaApi
  expect(resposta.status(), 'status da consulta /api/v1/versao feita pela página').toBe(200)
  await expect(page.getByRole('heading', { name: 'Aplicação de exemplo' })).toBeVisible()
  await expect(page.getByText(`Versão ${versao} (${ambiente})`)).toBeVisible()
})

test('uma rota desconhecida do front-end cai na página inicial', async ({ page }) => {
  await page.goto('/rota-que-nao-existe')

  await expect(page.getByRole('heading', { name: 'Aplicação de exemplo' })).toBeVisible()
})
