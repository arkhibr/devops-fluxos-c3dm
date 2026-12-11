# Testes de integração e ponta a ponta na esteira

## Problema que a prática resolve

Os cenários 03 e 04 testam a API e a aplicação web cada uma por conta própria. Os testes da API sobem o serviço em memória com `WebApplicationFactory`, enquanto os testes da web trocam a chamada HTTP por uma resposta simulada. Os dois passam mesmo quando as peças não se encaixam, porque alguns defeitos só aparecem com o sistema montado, como os da lista a seguir.

- O NGINX da imagem web repassa `/api/` para um serviço com outro nome.
- O `Dockerfile` da API deixa de copiar um arquivo.
- A variável de ambiente que define a versão não chega ao contêiner.
- A página chama uma rota que a API não oferece mais.

O teste de integração exercita vários componentes juntos, já em execução. O teste ponta a ponta, chamado de *end-to-end* ou E2E, abre a aplicação em um navegador real e age como o usuário. Do outro lado está a API de verdade, sem simulação. O cenário sobe as duas imagens construídas a partir do próprio *commit* e roda as duas categorias de teste a cada *pull request*, de modo que uma falha em qualquer uma das suítes reprova o *job* `integracao-e2e`. O *job* aparece entre as verificações do *pull request*, embora não esteja na lista de verificações obrigatórias do *ruleset* do cenário 02.

## Workflow do cenário

O *workflow* `19-integracao.yml` roda em *pull request* e em *push* para o `main` quando mudam `apps/api/`, `apps/web/`, a pasta do cenário ou o próprio arquivo. Ele declara apenas a permissão `contents: read` e não usa segredo nem conta externa. O ambiente é descartável porque existe só no executor do GitHub Actions durante o *job*. O *job* `integracao-e2e` roda as duas suítes de teste, enquanto o *job* `e2e-deve-reprovar` confirma que o teste ponta a ponta detecta a API parada.

![Passos do job integracao-e2e, da subida do ambiente ao Playwright. O job reprova quando o ambiente não responde em 60 segundos ou quando uma suíte falha. Na falha de uma suíte, ele publica o relatório e os logs. O job é aprovado quando as duas suítes passam.](../../docs/assets/images/c19-integracao-e2e.svg)

*Figura 1 — Job integracao-e2e com o ambiente descartável e as duas suítes. Fonte: elaboração própria.*

### O ambiente descartável

O arquivo `compose.yml` do cenário constrói a API e a web a partir das pastas `apps/api` e `apps/web`. Assim, o teste roda contra o que este *commit* produz, sem depender de uma imagem publicada antes. O serviço da API se chama `api` porque é esse o nome que o `nginx.conf` da web usa em `proxy_pass`. As portas ficam presas a `127.0.0.1`, de modo que só o próprio executor alcança o ambiente.

```yaml
services:
  api:
    build: ../../apps/api
    environment:
      APP_VERSION: ${APP_VERSION:-integracao}
      APP_ENV: integracao
    ports:
      - "127.0.0.1:8080:8080"
  web:
    build: ../../apps/web
    depends_on:
      - api
    ports:
      - "127.0.0.1:8081:8080"
```

O *workflow* define `APP_VERSION` com o SHA do *commit* e informa o mesmo valor aos testes em `VERSAO_ESPERADA`. Os testes conferem que a versão exibida é a deste *commit*, o que prova que a configuração chegou ao contêiner. Antes de rodar qualquer teste, um passo consulta `/health` da API e `/api/v1/versao` pela web uma vez por segundo durante até 60 segundos. Se o ambiente não ficar pronto, o passo imprime os logs dos contêineres e falha. Esse passo separa um ambiente que não subiu de um teste que encontrou defeito.

### Testes de integração da API

O projeto `apps/api/Api.IntegrationTests` usa xUnit, como os testes do cenário 03. Diferentemente deles, o projeto não sobe a API em memória e fala por HTTP com os endereços recebidos em `API_URL` e `WEB_URL`.

| Classe | O que verifica |
| --- | --- |
| `ApiEmExecucaoTests` | A imagem da API responde `/health`, devolve a versão e o ambiente definidos no compose, mantém os cabeçalhos de segurança e responde 404 a uma rota inexistente. |
| `WebComApiTests` | A web entrega a página inicial e repassa `/api/v1/versao` à API com a mesma resposta da chamada direta. |

O teste `Web_repassa_a_consulta_de_versao_para_a_api` só passa com os dois contêineres na mesma rede e com o *proxy* configurado do jeito certo. Se `API_URL` ou `WEB_URL` não estiverem definidas, o teste falha com uma mensagem que explica como subir o ambiente. Ele não é pulado, porque um teste de integração que não encontra o sistema não pode terminar verde.

O projeto fica fora de `Api.slnx` e da imagem da API, pelo `.dockerignore`. Por isso o cenário 03 continua rodando só os testes que dispensam contêiner, com a mesma cobertura mínima de antes.

### Teste ponta a ponta com Playwright

O Playwright é uma ferramenta de código aberto que controla navegadores reais por código. A configuração fica em `apps/web/playwright.config.ts` e os testes, em `apps/web/e2e/`. O Vitest do cenário 04 ignora essa pasta, de modo que as duas ferramentas não se misturam. O teste principal abre a página no Chromium, espera a chamada que a página faz a `/api/v1/versao` e exige a resposta 200 e o texto `Versão <sha> (integracao)` na tela.

```ts
test('a página mostra a versão informada pela API real', async ({ page }) => {
  const respostaDaApi = page.waitForResponse('**/api/v1/versao')
  await page.goto('/')

  const resposta = await respostaDaApi
  expect(resposta.status(), 'status da consulta /api/v1/versao feita pela página').toBe(200)
  await expect(page.getByRole('heading', { name: 'Aplicação de exemplo' })).toBeVisible()
  await expect(page.getByText(`Versão ${versao} (${ambiente})`)).toBeVisible()
})
```

O teste procura os elementos pelo papel e pelo texto, como o usuário os enxerga, sem depender de classes CSS. Assim, ele não quebra quando só o visual muda. Quando o job falha, a execução anexa o artefato `relatorio-playwright` com o relatório HTML e o *trace* do teste, que permite rever a falha passo a passo.

### Job que deve reprovar

O job `e2e-deve-reprovar` confirma que o teste ponta a ponta depende mesmo da API. Ele inicia o ambiente, interrompe só o contêiner `api` e roda o mesmo teste em um passo com `id: e2e-sem-api` e `continue-on-error: true`. Sem a API, o NGINX responde 502 e a página mostra a mensagem de erro. O passo final exige que o resultado do teste seja `failure` e que o relatório JSON `resultado-e2e.json` mostre a consulta da página respondendo 502. A segunda condição impede que o job passe por um motivo inesperado, como um navegador que não foi instalado.

![Passos do job e2e-deve-reprovar. A API é parada e o Playwright roda com continue-on-error. O passo final aprova o job só quando o resultado é failure e o relatório mostra a resposta 502.](../../docs/assets/images/c19-e2e-deve-reprovar.svg)

*Figura 2 — Job e2e-deve-reprovar com a API parada de propósito. Fonte: elaboração própria.*

### Arquivos do cenário

| Arquivo | Papel |
| --- | --- |
| [`.github/workflows/19-integracao.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/19-integracao.yml) | Sobe o ambiente, roda as duas suítes e prova que o teste ponta a ponta detecta a API parada. |
| [`cenarios/19-integracao-ponta-a-ponta/compose.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/19-integracao-ponta-a-ponta/compose.yml) | Ambiente descartável com a API e a web construídas do *commit*. |
| [`apps/api/Api.IntegrationTests/`](https://github.com/arkhibr/devops-fluxos-c3dm/tree/main/apps/api/Api.IntegrationTests) | Testes de integração em xUnit contra a API e a web em execução. |
| [`apps/web/playwright.config.ts`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/apps/web/playwright.config.ts) | Configuração do Playwright, com o endereço da web em `WEB_URL`. |
| [`apps/web/e2e/versao.spec.ts`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/apps/web/e2e/versao.spec.ts) | Testes ponta a ponta no Chromium. |
| [`tests/pipelines/test_19_integracao.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/tests/pipelines/test_19_integracao.py) | Testes estruturais do *workflow*, do compose e da separação entre as suítes. |

## Como executar

1. Suba o ambiente com `docker compose -f cenarios/19-integracao-ponta-a-ponta/compose.yml up -d --build`. Confirme com `curl http://localhost:8081/api/v1/versao` que a web repassa a consulta à API.
2. Rode os testes de integração com `API_URL=http://localhost:8080 WEB_URL=http://localhost:8081 dotnet test apps/api/Api.IntegrationTests`.
3. Na pasta `apps/web`, instale as dependências e o navegador com `npm ci` e `npx playwright install chromium`. Depois rode `npm run e2e`. O endereço padrão da web é `http://localhost:8081`, que pode ser trocado pela variável `WEB_URL`.
4. Pare só a API com `docker compose -f cenarios/19-integracao-ponta-a-ponta/compose.yml stop api` e repita os passos 2 e 3. Os dois passos reprovam. No passo 3, o relatório do Playwright mostra a resposta 502 recebida pela página.
5. Derrube o ambiente com `docker compose -f cenarios/19-integracao-ponta-a-ponta/compose.yml down -v`.

## Como levar a prática a um sistema existente

1. Monte o ambiente de teste a partir do código do *commit*, com Docker Compose ou ferramenta equivalente. Não teste contra um ambiente compartilhado, porque os dados e as versões dele mudam por motivos alheios ao *pull request*.
2. Comece por poucos testes de integração nas fronteiras que mais quebram, como o *proxy*, a configuração por variável de ambiente e o contrato entre o front-end e a API. Mantenha os testes de unidade onde estão.
3. Escreva um ou dois testes ponta a ponta para os fluxos de maior valor e deixe as variações para os testes de unidade. Testes ponta a ponta são lentos e mais sujeitos a instabilidade, então poucos bem escolhidos valem mais que muitos.
4. Espere o ambiente ficar pronto antes de testar e imprima os logs quando ele não ficar. Sem isso, um ambiente que não subiu parece um teste que encontrou defeito.
5. Faça o teste reprovar quando não encontrar o sistema e mantenha um caso que prove a detecção, como o job `e2e-deve-reprovar`.
6. Torne o job uma verificação obrigatória do *ruleset* do ramo principal, conforme o cenário 02. Com filtro de caminhos, um *pull request* que não toca esses caminhos não roda o job e fica esperando a verificação. Nesse caso, retire o filtro do *workflow* antes de torná-lo obrigatório.

## Fase de adoção e fontes

O cenário pertence à fase 2 da [trilha](../../docs/trilha.md), chamada Integração contínua e testes, porque roda sobre a API e o *front-end* dos cenários 03 e 04 a cada *pull request*. Ele exercita as capacidades *Test automation* e *Continuous integration* do DORA, que tratam da automação de testes e da integração contínua. No OWASP DSOMM, o cenário corresponde à atividade *Regular automated tests*, que trata dos testes automatizados executados com regularidade e fica no nível 2. Ele também corresponde à atividade *Smoke Test*, que trata do teste de fumaça e fica no nível 4. O passo de espera e o teste ponta a ponta confirmam que o sistema montado responde antes de a esteira aprovar a mudança. Testes de regressão ponta a ponta rodando continuamente sobre o sistema completo vão além de um *pull request* e ficam fora do cenário.

As fontes são a documentação do Playwright (https://playwright.dev/docs/intro), a do Docker Compose (https://docs.docker.com/compose/) e o artigo *The Practical Test Pyramid*, de Ham Vocke (https://martinfowler.com/articles/practical-test-pyramid.html). A página [Modelos de referência](../../docs/modelos-de-referencia.md) descreve o DORA e o OWASP DSOMM e explica o critério usado em cada fase da trilha.
