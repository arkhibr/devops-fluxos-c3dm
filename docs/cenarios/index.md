# Cenários

Cada cenário do roteiro tem uma página própria neste portal, produzida a partir do arquivo `README.md` da pasta correspondente em `cenarios/`, de modo que o texto exista em uma única cópia. Os cenários estão listados abaixo, agrupados pelas fases da [trilha de adoção](../trilha.md). A esteira mencionada nos títulos é a sequência automatizada de compilação, teste e implantação do repositório.

## Fase 1. Controle de versão e revisão

- [01 Mensagens de *commit* convencionais e versionamento semântico automático](01.md)
- [02 Estratégia de *branches* e *rulesets* de proteção versionados](02.md)

## Fase 2. Integração contínua e testes

- [03 Compilação e teste da API .NET com cobertura](03.md)
- [04 Compilação e teste da aplicação React com *lint* e cobertura](04.md)
- [05 Teste da própria esteira com `actionlint`, `yamllint` e `pytest`](05.md)
- [19 Testes de integração e ponta a ponta contra a API e a web em execução](19.md)

## Fase 3. Segurança na esteira

- [06 Análise estática, análise de dependências e varredura de segredos](06.md)
- [07 Análise dinâmica de segurança com OWASP ZAP](07.md)

## Fase 4. Artefato, ambientes e infraestrutura

- [08 Artefato único em imagem de contêiner promovida sem recompilação](08.md)
- [09 Ambientes de homologação e produção com variáveis e segredos](09.md)
- [15 Infraestrutura como código para a AWS com Terraform e emulador](15.md)
- [16 Publicação do *front-end* em S3 por ambiente, com o mesmo artefato](16.md)
- [17 Configuração e segredos da AWS com SSM Parameter Store e Secrets Manager](17.md)
- [20 Segurança da cadeia de suprimentos da imagem com SBOM, varredura e atestação](20.md)

## Fase 5. Liberação progressiva

- [10 Implantação *blue-green* com reversão automática](10.md)
- [11 Implantação canário com análise de proporção e de erros](11.md)
- [18 Observabilidade mínima com OpenTelemetry e taxa de erro no canário](18.md)

## Fase 6. Medição e melhoria

- [13 Métricas DORA e métricas de esteira pela API do GitHub](13.md)
- [21 Falha da esteira abre item no *backlog* sem digitação](21.md)

## Transversal

- [12 Biblioteca de *workflows* reutilizáveis e *composite actions*](12.md)
- [14 Aplicação da biblioteca a um sistema existente](14.md)

A sigla *DORA* designa o programa de pesquisa *DevOps Research and Assessment*, cujas métricas aparecem na página de [métricas](../referencia/metricas.md).
