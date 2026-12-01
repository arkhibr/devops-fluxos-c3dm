# Testes de integração e ponta a ponta na esteira

## Problema que a prática resolve

Os cenários 03 e 04 testam a API e a aplicação web cada uma por conta própria. Os testes da API sobem o serviço em memória com `WebApplicationFactory`, e os testes da web trocam a chamada HTTP por uma resposta simulada. Os dois passam mesmo quando as peças não se encaixam. Alguns defeitos só aparecem com o sistema montado:

- o NGINX da imagem web repassa `/api/` para um serviço com outro nome;
- o `Dockerfile` da API deixa de copiar um arquivo;
- a variável de ambiente que define a versão não chega ao contêiner;
- a página chama uma rota que a API não oferece mais.

O teste de integração exercita vários componentes juntos, já em execução. O teste ponta a ponta, chamado de *end-to-end* ou E2E, abre a aplicação em um navegador real e age como o usuário. Do outro lado está a API de verdade, sem simulação. O cenário sobe as duas imagens construídas a partir do próprio *commit* e roda as duas categorias de teste a cada *pull request*. Qualquer falha reprova a verificação.

## Workflow do cenário

O *workflow* `19-integracao.yml` roda em *pull request* e em *push* para o `main` quando mudam `apps/api/`, `apps/web/`, a pasta do cenário ou o próprio arquivo. Ele declara apenas a permissão `contents: read` e não usa segredo nem conta externa. O ambiente é descartável: existe só no executor do GitHub Actions, durante o job. Os jobs se chamam `integracao-e2e` e `e2e-deve-reprovar`.

```mermaid
flowchart TB
    T["Pull request ou push<br/>em apps/api ou apps/web"]:::gatilho
    subgraph job["Job integracao-e2e"]
        C["docker compose up --build<br/>API e web deste commit"]:::etapa
        H{"API e web respondem<br/>em até 60 s?"}:::verificacao
        I["dotnet test<br/>Api.IntegrationTests"]:::etapa
        E["Playwright abre a página<br/>no Chromium"]:::etapa
        V{"As duas suítes<br/>passaram?"}:::verificacao
    end
    R[("Relatório do Playwright<br/>e logs dos contêineres")]:::artefato
    OK["Job aprovado"]:::sucesso
    X["Job reprova<br/>e o PR fica vermelho"]:::falha
    T --> C --> H
    H -- "não" --> X
    H -- "sim" --> I --> E --> V
    V -- "sim" --> OK
    V -- "não" --> R --> X

    classDef gatilho fill:#E8F1FB,stroke:#1F5FA8,color:#0B2545
    classDef etapa fill:#FFFFFF,stroke:#5B6B7F,color:#1B2733
    classDef verificacao fill:#FFF6E0,stroke:#B7791F,color:#5A3A00
    classDef sucesso fill:#E6F4EA,stroke:#2E7D32,color:#123B17
    classDef falha fill:#FDECEA,stroke:#C62828,color:#5B1111
    classDef artefato fill:#F3E8FD,stroke:#6A3FB5,color:#2D1457
```

### O ambiente descartável

O arquivo `compose.yml` do cenário constrói a API e a web a partir das pastas `apps/api` e `apps/web`. Assim, o teste roda contra o que este *commit* produz, e não contra uma imagem publicada antes. O serviço da API se chama `api` porque é esse o nome que o `nginx.conf` da web usa em `proxy_pass`. As portas ficam presas a `127.0.0.1`, de modo que só o próprio executor alcança o ambiente.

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

O *workflow* define `APP_VERSION` com o SHA do *commit* e informa o mesmo valor aos testes em `VERSAO_ESPERADA`. Os testes conferem que a versão exibida é a deste *commit*, o que prova que a configuração chegou ao contêiner. Antes de rodar qualquer teste, um passo consulta `/health` da API e `/api/v1/versao` pela web, uma vez por segundo, por até 60 segundos. Se o ambiente não ficar pronto, o passo imprime os logs dos contêineres e falha. Esse passo separa um ambiente que não subiu de um teste que encontrou defeito.

### Testes de integração da API

O projeto `apps/api/Api.IntegrationTests` usa xUnit, como os testes do cenário 03, mas não sobe a API em memória. Ele fala por HTTP com os endereços recebidos em `API_URL` e `WEB_URL`.

| Classe | O que verifica |
| --- | --- |
| `ApiEmExecucaoTests` | A imagem da API responde `/health`, devolve a versão e o ambiente definidos no compose, mantém os cabeçalhos de segurança e responde 404 a uma rota inexistente. |
| `WebComApiTests` | A web entrega a página inicial e repassa `/api/v1/versao` à API com a mesma resposta da chamada direta. |

O teste `Web_repassa_a_consulta_de_versao_para_a_api` só passa com os dois contêineres na mesma rede e com o *proxy* configurado do jeito certo. Se `API_URL` ou `WEB_URL` não estiverem definidas, o teste falha com uma mensagem que explica como subir o ambiente. Ele não é pulado, porque um teste de integração que não encontra o sistema não pode terminar verde.

O projeto fica fora de `Api.slnx` e da imagem da API, pelo `.dockerignore`. Por isso o cenário 03 continua rodando só os testes que dispensam contêiner, e a cobertura mínima dele não muda.

### Teste ponta a ponta com Playwright

O Playwright é uma ferramenta de código aberto que controla navegadores reais por código. A configuração fica em `apps/web/playwright.config.ts` e os testes, em `apps/web/e2e/`. O Vitest do cenário 04 ignora essa pasta, de modo que as duas ferramentas não se misturam. O teste principal abre a página no Chromium, espera a chamada que a página faz a `/api/v1/versao` e exige duas coisas: a resposta 200 e o texto `Versão <sha> (integracao)` na tela.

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

O teste procura os elementos pelo papel e pelo texto, como o usuário os enxerga, e não por classes CSS. Assim, ele não quebra quando só o visual muda. Quando o job falha, a execução anexa o artefato `relatorio-playwright`, com o relatório HTML e o *trace* do teste. O *trace* permite rever a falha passo a passo.

### Job que deve reprovar

O job `e2e-deve-reprovar` prova que o teste ponta a ponta depende mesmo da API. Ele sobe o ambiente, para só o contêiner `api` e roda o mesmo teste em um passo com `id: e2e-sem-api` e `continue-on-error: true`. Sem a API, o NGINX responde 502 e a página mostra a mensagem de erro. O passo final exige duas condições. A primeira é que o resultado do teste seja `failure`. A segunda é que o relatório JSON `resultado-e2e.json` mostre a consulta da página respondendo 502. A segunda condição impede que o job passe por um motivo inesperado, como um navegador que não instalou.

```mermaid
flowchart TB
    subgraph job["Job e2e-deve-reprovar"]
        A["Sobe API e web<br/>e para só a API"]:::etapa
        B["Playwright<br/>id e2e-sem-api, continue-on-error"]:::etapa
        C{"Resultado é failure e o<br/>relatório mostra o 502?"}:::verificacao
    end
    S["Job aprovado<br/>o teste detecta"]:::sucesso
    X["exit 1<br/>teste cego ou motivo errado"]:::falha
    A --> B --> C
    C -- "sim" --> S
    C -- "não" --> X

    classDef etapa fill:#FFFFFF,stroke:#5B6B7F,color:#1B2733
    classDef verificacao fill:#FFF6E0,stroke:#B7791F,color:#5A3A00
    classDef sucesso fill:#E6F4EA,stroke:#2E7D32,color:#123B17
    classDef falha fill:#FDECEA,stroke:#C62828,color:#5B1111
```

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
3. Na pasta `apps/web`, instale as dependências e o navegador com `npm ci` e `npx playwright install chromium`. Depois rode `npm run e2e`. O endereço padrão da web é `http://localhost:8081`, e a variável `WEB_URL` permite trocá-lo.
4. Pare só a API com `docker compose -f cenarios/19-integracao-ponta-a-ponta/compose.yml stop api` e repita os passos 2 e 3. Os dois reprovam, e o Playwright mostra a resposta 502 recebida pela página.
5. Derrube o ambiente com `docker compose -f cenarios/19-integracao-ponta-a-ponta/compose.yml down -v`.

## Como levar a prática a um sistema existente

1. Monte o ambiente de teste a partir do código do *commit*, com Docker Compose ou ferramenta equivalente. Não teste contra um ambiente compartilhado, porque os dados e as versões dele mudam por motivos alheios ao *pull request*.
2. Comece por poucos testes de integração nas fronteiras que mais quebram, como o *proxy*, a configuração por variável de ambiente e o contrato entre o front-end e a API. Mantenha os testes de unidade onde estão.
3. Escreva um ou dois testes ponta a ponta para os fluxos de maior valor e deixe as variações para os testes de unidade. Testes ponta a ponta são lentos e mais sujeitos a instabilidade, então poucos bem escolhidos valem mais que muitos.
4. Espere o ambiente ficar pronto antes de testar e imprima os logs quando ele não ficar. Sem isso, um ambiente que não subiu parece um teste que encontrou defeito.
5. Faça o teste reprovar quando não encontrar o sistema e mantenha um caso que prove a detecção, como o job `e2e-deve-reprovar`.
6. Torne o job uma verificação obrigatória do *ruleset* do ramo principal, conforme o cenário 02. Com filtro de caminhos, um *pull request* que não toca esses caminhos não roda o job e fica esperando a verificação. Nesse caso, retire o filtro do *workflow* antes de torná-lo obrigatório.

## Nível C3DM e fontes

O repositório agrupa o cenário no nível Avançado. No domínio de teste do modelo C3DM, o nível Intermediário pede testes de integração disparados pela esteira, e o nível Avançado pede testes de aceitação disparados pela esteira. O cenário cobre os dois. O teste ponta a ponta com Playwright faz o papel de teste de aceitação, porque verifica pela interface o que o usuário vê. O nível Especialista pede testes de regressão ponta a ponta rodando continuamente sobre o sistema completo, o que vai além de um *pull request* e fica fora do cenário. A página da [autoavaliação](../../docs/autoavaliacao.md) traz as evidências de cada nível.

As fontes são a documentação do Playwright (https://playwright.dev/docs/intro), a do Docker Compose (https://docs.docker.com/compose/) e o artigo *The Practical Test Pyramid*, de Ham Vocke (https://martinfowler.com/articles/practical-test-pyramid.html). O texto do modelo está na [bibliografia](../../docs/referencia/bibliografia.md).
