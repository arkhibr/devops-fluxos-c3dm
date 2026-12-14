---
template: home.html
title: "Início"
hide:
  - navigation
  - toc
  - footer
banner:
  title: "Fluxos de CI/CD e DevSecOps"
  text: "Roteiro executável de práticas de CI/CD e DevSecOps, em 21 cenários e seis fases de adoção."
  button:
    label: "Ver a trilha de adoção"
    link: "trilha/"
  button2:
    label: "Fazer a autoavaliação"
    link: "autoavaliacao/"
cards_title: "Explore o portal"
cards:
  - section: "Adoção"
    icon: "lucide/route"
    title: "Trilha de adoção"
    text: "As seis fases, do controle de versão à medição da entrega."
    link: "trilha/"
  - section: "Prática"
    icon: "lucide/blocks"
    title: "Cenários"
    text: "Vinte e um cenários executáveis sobre uma aplicação de exemplo."
    link: "cenarios/"
  - section: "Diagnóstico"
    icon: "lucide/list-checks"
    title: "Autoavaliação"
    text: "Descubra quais fases o seu sistema já cumpre."
    link: "autoavaliacao/"
  - section: "Referência"
    icon: "lucide/book-open"
    title: "Glossário e bibliografia"
    text: "Termos, métricas, ferramentas e fontes."
    link: "referencia/glossario/"
---

Este portal documenta um roteiro executável de práticas de *CI/CD*, sigla de integração contínua e entrega contínua. O roteiro também cobre *DevOps*, a abordagem em que desenvolvimento e operação compartilham a responsabilidade pela entrega de software. O repositório que o acompanha contém uma aplicação de exemplo com API e interface web. Cada cenário acrescenta a essa aplicação uma prática de esteira, que é a sequência automatizada de compilação, teste e implantação. A prática é descrita em um *workflow* do GitHub Actions, um fluxo de automação escrito em YAML que o próprio GitHub executa a cada evento do repositório.

![A aplicação de exemplo com API e interface web aparece no centro de um arco de seis etapas numeradas. As etapas correspondem às fases da trilha, do controle de versão à medição e melhoria. Cada etapa traz os números dos cenários da fase. Os cenários 12 e 14 formam o grupo transversal.](assets/images/quadro-sintese-visao-geral.svg)

*Figura 1 — Visão geral do portal de fluxos de CI/CD e DevSecOps. Fonte: elaboração própria.*

## Objetivo

O roteiro permite que uma equipe observe cada prática funcionando sobre um código real. Em seguida a equipe executa o cenário no próprio repositório. Por fim a equipe avalia como levar a mesma prática ao sistema que mantém. Os cenários estão organizados em seis fases de adoção, do controle de versão à medição da entrega, descritas na página [Trilha de adoção](trilha.md). As práticas de cada fase são nomeadas pelas capacidades do DORA, pelas atividades de segurança do OWASP DSOMM e pelos níveis do SLSA, apresentados na página [Modelos de referência](modelos-de-referencia.md). A página [Conceitos do GitHub Actions](github-actions.md) explica o vocabulário da ferramenta usado em todos os cenários.

A figura mostra o caminho que uma alteração percorre nos cenários do repositório, do envio do código à produção.

![Uma alteração enviada em pull request passa pela compilação, pelos testes e pelas verificações de segurança. Quando alguma verificação falha, a alteração volta para correção. Quando todas passam, a alteração entra no ramo principal e a versão é calculada. Uma única imagem de contêiner é publicada e promovida para homologação e depois para produção com aprovação, por implantação blue-green ou canário.](assets/images/ref-percurso-alteracao.svg)

*Figura 2 — Percurso de uma alteração do pull request à produção. Fonte: elaboração própria.*

## Público e pré-requisitos

O material se destina a equipes de desenvolvimento que adotam ou pretendem adotar *CI/CD*, assim como a quem coordena essa adoção. A execução dos cenários exige as ferramentas abaixo.

- Git e uma conta no GitHub.
- Docker.
- .NET 10 SDK, para a API.
- Node 24, para a interface web.
- Python 3.13, para os testes da própria esteira e para o portal.

Nenhum cenário depende de conta em provedor de nuvem nem de segredo criado fora do script de configuração do próprio cenário.

## Como percorrer o material

A leitura pode seguir a ordem dos cenários, que cresce em complexidade. Também pode partir da [Autoavaliação](autoavaliacao.md), que indica quais fases o sistema da equipe já cumpre e quais cenários estudar na fase seguinte. As páginas de referência reúnem o [glossário](referencia/glossario.md), as [métricas](referencia/metricas.md), o [catálogo de ferramentas](referencia/ferramentas.md) e a [bibliografia](referencia/bibliografia.md).

Todo cenário segue a mesma estrutura de cinco seções.

- O problema que a prática resolve.
- O *workflow* do cenário.
- O modo de executá-lo.
- A aplicação da prática a um sistema existente.
- A fase de adoção e as fontes consultadas.

## Mapa dos cenários

A tabela relaciona cada cenário à fase da trilha em que ele se enquadra. As páginas individuais de cada cenário ficam na seção [Cenários](cenarios/index.md) do portal. A fase indica a ordem de estudo e não a maturidade de uma operação real, porque os ambientes de homologação e de produção dos cenários 09 a 11 são simulados com o Docker Compose em contêineres que existem só durante a execução da esteira.

| Nº | Cenário | Fase |
| --- | --- | --- |
| [01](cenarios/01.md) | Mensagens de *commit* convencionais e versionamento semântico automático | 1. Controle de versão e revisão |
| [02](cenarios/02.md) | Estratégia de *branches* e *rulesets* de proteção versionados | 1. Controle de versão e revisão |
| [03](cenarios/03.md) | Compilação e teste da API .NET com cobertura | 2. Integração contínua e testes |
| [04](cenarios/04.md) | Compilação e teste da aplicação React com *lint* e cobertura | 2. Integração contínua e testes |
| [05](cenarios/05.md) | Teste da própria esteira com `actionlint`, `yamllint` e `pytest` | 2. Integração contínua e testes |
| [19](cenarios/19.md) | Testes de integração e ponta a ponta contra a API e a web em execução | 2. Integração contínua e testes |
| [06](cenarios/06.md) | Análise estática, análise de dependências e varredura de segredos | 3. Segurança na esteira |
| [07](cenarios/07.md) | Análise dinâmica de segurança com OWASP ZAP | 3. Segurança na esteira |
| [08](cenarios/08.md) | Artefato único em imagem de contêiner promovida sem recompilação | 4. Artefato, ambientes e infraestrutura |
| [09](cenarios/09.md) | Ambientes de homologação e produção | 4. Artefato, ambientes e infraestrutura |
| [15](cenarios/15.md) | Infraestrutura como código para a AWS com Terraform e emulador | 4. Artefato, ambientes e infraestrutura |
| [16](cenarios/16.md) | Publicação do *front-end* em S3 por ambiente, com o mesmo artefato | 4. Artefato, ambientes e infraestrutura |
| [17](cenarios/17.md) | Configuração e segredos da AWS com SSM Parameter Store e Secrets Manager | 4. Artefato, ambientes e infraestrutura |
| [20](cenarios/20.md) | Segurança da cadeia de suprimentos da imagem com SBOM, varredura e atestação | 4. Artefato, ambientes e infraestrutura |
| [10](cenarios/10.md) | Implantação *blue-green* | 5. Liberação progressiva |
| [11](cenarios/11.md) | Implantação canário | 5. Liberação progressiva |
| [18](cenarios/18.md) | Observabilidade mínima com OpenTelemetry e taxa de erro no canário | 5. Liberação progressiva |
| [13](cenarios/13.md) | Métricas DORA e métricas de esteira | 6. Medição e melhoria |
| [21](cenarios/21.md) | Falha da esteira abre item no *backlog* sem digitação | 6. Medição e melhoria |
| [12](cenarios/12.md) | Biblioteca de *workflows* reutilizáveis e *composite actions* | Transversal |
| [14](cenarios/14.md) | Aplicação da biblioteca a um sistema existente | Transversal |

## Licença

O conteúdo do repositório é distribuído sob a licença MIT, cujo texto integral está no arquivo `LICENSE`.
