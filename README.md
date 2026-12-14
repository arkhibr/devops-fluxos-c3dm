# Práticas de *CI/CD* e *DevOps* em cenários progressivos

Este repositório reúne um roteiro executável de implantação de práticas de *CI/CD* e de *DevOps* em uma aplicação de exemplo. A sigla *CI/CD* designa a integração e a entrega contínuas. Cada cenário resolve um problema específico da esteira de compilação, teste e implantação. Os cenários avançam em ordem de complexidade a partir do versionamento semântico e ficam na pasta `cenarios/`. Cada um traz um *workflow* do GitHub Actions, um fluxo de automação descrito em arquivo YAML e executado pelo próprio repositório.

O material se destina a equipes de desenvolvimento que adotam *CI/CD* em seus sistemas. A execução dos cenários exige ferramentas de linha de comando e uma conta no GitHub.

## Pré-requisitos

- Git
- Conta no GitHub
- Docker
- .NET 10 SDK
- Node 24
- Python 3.13
- Terraform 1.9 ou superior, apenas para rodar os cenários 15, 16 e 17 na máquina local

O roteiro completo, a trilha de estudo e a descrição de cada cenário estão no portal de documentação, em https://arkhibr.github.io/devops-fluxos-c3dm/.

## Cenários

A tabela relaciona cada cenário à fase da trilha de adoção em que ele se enquadra. As práticas de cada fase são nomeadas pelas capacidades do DORA, pelas atividades de segurança do OWASP DSOMM e pelos níveis do SLSA, conforme a página [Modelos de referência](docs/modelos-de-referencia.md) do portal.

A fase indica a ordem de estudo e não a maturidade de uma operação real. Os ambientes de homologação e de produção dos cenários 09 a 11 são simulados com o Docker Compose em contêineres que existem apenas durante a execução no *runner* do GitHub Actions. A [trilha de adoção](docs/trilha.md) explica a sequência de estudo e a dependência entre as fases.

| Nº | Cenário | Fase | Pasta |
| --- | --- | --- | --- |
| 01 | Mensagens de *commit* convencionais e versionamento semântico automático | 1. Controle de versão e revisão | [`cenarios/01-versionamento-semantico`](cenarios/01-versionamento-semantico/) |
| 02 | Estratégia de *branches* e *rulesets* de proteção versionados | 1. Controle de versão e revisão | [`cenarios/02-estrategia-branches`](cenarios/02-estrategia-branches/) |
| 03 | Compilação e teste da API .NET com cobertura | 2. Integração contínua e testes | [`cenarios/03-ci-api-dotnet`](cenarios/03-ci-api-dotnet/) |
| 04 | Compilação e teste da aplicação React com *lint* e cobertura | 2. Integração contínua e testes | [`cenarios/04-ci-web-react`](cenarios/04-ci-web-react/) |
| 05 | Teste da própria esteira com `actionlint`, `yamllint` e `pytest` | 2. Integração contínua e testes | [`cenarios/05-teste-da-esteira`](cenarios/05-teste-da-esteira/) |
| 06 | Análise estática, análise de dependências e varredura de segredos | 3. Segurança na esteira | [`cenarios/06-seguranca-estatica`](cenarios/06-seguranca-estatica/) |
| 07 | Análise dinâmica de segurança com OWASP ZAP | 3. Segurança na esteira | [`cenarios/07-seguranca-dinamica`](cenarios/07-seguranca-dinamica/) |
| 08 | Artefato único em imagem de contêiner promovida sem recompilação | 4. Artefato, ambientes e infraestrutura | [`cenarios/08-artefato-unico`](cenarios/08-artefato-unico/) |
| 09 | Ambientes de homologação e produção | 4. Artefato, ambientes e infraestrutura | [`cenarios/09-ambientes`](cenarios/09-ambientes/) |
| 10 | Implantação *blue-green* | 5. Liberação progressiva | [`cenarios/10-blue-green`](cenarios/10-blue-green/) |
| 11 | Implantação canário | 5. Liberação progressiva | [`cenarios/11-canario`](cenarios/11-canario/) |
| 12 | Biblioteca de *workflows* reutilizáveis e *composite actions* | Transversal | [`cenarios/12-biblioteca-reutilizavel`](cenarios/12-biblioteca-reutilizavel/) |
| 13 | Métricas DORA e métricas de esteira | 6. Medição e melhoria | [`cenarios/13-metricas-dora`](cenarios/13-metricas-dora/) |
| 14 | Aplicação da biblioteca a um sistema existente | Transversal | [`cenarios/14-sistema-existente`](cenarios/14-sistema-existente/) |
| 15 | Infraestrutura como código para a AWS com Terraform e emulador | 4. Artefato, ambientes e infraestrutura | [`cenarios/15-infraestrutura-como-codigo`](cenarios/15-infraestrutura-como-codigo/) |
| 16 | Publicação do *front-end* em S3 por ambiente, com o mesmo artefato | 4. Artefato, ambientes e infraestrutura | [`cenarios/16-front-end-s3`](cenarios/16-front-end-s3/) |
| 17 | Configuração e segredos da AWS com SSM Parameter Store e Secrets Manager | 4. Artefato, ambientes e infraestrutura | [`cenarios/17-configuracao-segredos-aws`](cenarios/17-configuracao-segredos-aws/) |
| 18 | Observabilidade mínima com OpenTelemetry e taxa de erro no canário | 5. Liberação progressiva | [`cenarios/18-observabilidade`](cenarios/18-observabilidade/) |
| 19 | Testes de integração e ponta a ponta contra a API e a web em execução | 2. Integração contínua e testes | [`cenarios/19-integracao-ponta-a-ponta`](cenarios/19-integracao-ponta-a-ponta/) |
| 20 | Segurança da cadeia de suprimentos da imagem com SBOM, varredura e atestação | 4. Artefato, ambientes e infraestrutura | [`cenarios/20-cadeia-de-suprimentos`](cenarios/20-cadeia-de-suprimentos/) |
| 21 | Falha da esteira abre item no *backlog* sem digitação | 6. Medição e melhoria | [`cenarios/21-planejamento-continuo`](cenarios/21-planejamento-continuo/) |

## Biblioteca de *workflows* reutilizáveis

O cenário 12 publica *workflows* reutilizáveis, que outros repositórios chamam com a palavra-chave `uses:`, o que dispensa copiar o código. A *tag* móvel `v1` aponta para a última versão compatível da primeira versão maior. O chamador mínimo da biblioteca de compilação e teste da API .NET é o seguinte.

```yaml
permissions:
  contents: read

jobs:
  api:
    uses: arkhibr/devops-fluxos-c3dm/.github/workflows/lib-dotnet-ci.yml@v1
    with:
      solucao: src/Minha.slnx
      diretorio: src
```

O GitHub limita as permissões de um *workflow* chamado às que o chamador concede, de modo que o chamador precisa declarar as permissões que a biblioteca utiliza, o que neste exemplo se resume à leitura de conteúdo do repositório. A biblioteca `lib-seguranca.yml` exige ainda a permissão `security-events: write` no chamador, além de `actions: read` quando o repositório é privado. As entradas de cada biblioteca e as demais exigências estão no cenário 12.

## Como começar

1. Clone o repositório e entre na pasta: `git clone https://github.com/arkhibr/devops-fluxos-c3dm.git && cd devops-fluxos-c3dm`.
2. Crie o ambiente virtual do Python e instale as dependências: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements-dev.txt -r requirements-docs.txt`.
3. Rode os testes da esteira: `pytest tests/pipelines`.
4. Abra o portal localmente: `python scripts/gerar_paginas_cenarios.py && zensical serve`. O endereço padrão é http://127.0.0.1:8000.

## Publicação de versões

Como a organização `arkhibr` não permite que o GitHub Actions abra *pull requests*, o `release-please` deste repositório calcula a próxima versão sem abrir o *pull request* de *release*. As versões são publicadas pelo procedimento manual, que é o procedimento oficial do repositório. O *workflow* `01 Release` termina com um aviso e mantém aberta uma *issue* com o rótulo `release-pendente`, que traz a versão sugerida e os comandos. Uma pessoa abre o *pull request* que atualiza o arquivo de versão, o manifesto do `release-please` e o registro de mudanças. Depois da integração, a mesma pessoa cria a *release* com `gh release create`. O *workflow* `01 Tag principal` move então a *tag* móvel `v1` e fecha a *issue*. O [cenário 01](cenarios/01-versionamento-semantico/) descreve o passo a passo e a variável `PR_PELO_ACTIONS_BLOQUEADO`. Ele também descreve as alternativas para organizações que liberam a opção, entre elas o *token* de um GitHub App.

## Licença

O conteúdo é distribuído sob a licença MIT, cujo texto integral está no arquivo `LICENSE`.
