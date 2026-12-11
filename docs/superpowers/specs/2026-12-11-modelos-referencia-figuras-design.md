# Troca do modelo C3DM, figuras editoriais e conceitos do GitHub Actions

Data: 11/12/2026. Aprovação do Marco na conversa de 11/12/2026, com a instrução "pode seguir e implementar tudo".

## Intenção

O portal organizava a trilha pelo modelo C3DM, publicado pelo NISI como *Continuous Delivery 3.0 Maturity Model*. A avaliação crítica de 11/12/2026 apontou quatro problemas no modelo. A fonte é uma página institucional sem validação empírica cujo endereço original está fora do ar. Algumas células exigem tecnologia, como microsserviços no nível Avançado e inteligência artificial no Especialista. A segurança aparece em uma única célula do nível Avançado. Os temas de infraestrutura como código, observabilidade e cadeia de suprimentos não constam no modelo. O portal passa a se apoiar em três referências mantidas por comunidades ativas. A ordem da trilha passa a ser declarada como escolha do próprio portal, com a justificativa de cada fase.

## Decisões

| Tema | Decisão | Alternativas descartadas |
| --- | --- | --- |
| Referência de entrega | Capacidades do DORA, conforme a lista publicada em https://dora.dev/capabilities/ e consultada em 11/12/2026 | Manter o C3DM, pelos motivos da intenção |
| Referência de segurança | OWASP DSOMM, a partir dos dados do `model.yaml` do repositório `DevSecOps-MaturityModel-data` com metadado de versão 5.0.2 e 251 atividades em níveis de 1 a 5 | Usar o DSOMM como escada única, descartado porque a maior parte das atividades não tem relação com os cenários |
| Cadeia de suprimentos | SLSA v1.2, trilha de *build* | Nenhuma |
| Organização da trilha | Seis fases próprias do portal, cada cenário mapeado para capacidades do DORA e atividades do DSOMM com o nível delas | Só as capacidades do DORA, descartado porque a linha de corte proposta pelo cliente depende de estágios |
| Figuras | SVG desenhado à mão no padrão da *skill* `pka-figura-editorial` e quadros-síntese 16:9 em SVG registrados em `docs/assets/images/quadros-sintese.md` | Mermaid e a biblioteca `diagrams` do Python |
| GitHub Actions | Página nova "Conceitos do GitHub Actions", com figura da anatomia de um *workflow*, trechos reais do repositório e capturas de tela da interface | Ampliar só o glossário |
| Nome do repositório | Mantido como `devops-fluxos-c3dm` nesta entrega, porque a renomeação quebra referências `@v1` em outros repositórios e o endereço já enviado ao cliente | Renomear agora, que exige confirmação do Marco por ser ação externa |
| Endereço antigo | `docs/modelo-c3dm.md` vira página curta fora do menu, que explica a troca e aponta para a página nova | Apagar a página e quebrar o link já distribuído |

## Fases da trilha

| Fase | Cenários | Capacidades do DORA | Atividades do DSOMM, com nível |
| --- | --- | --- | --- |
| 1. Controle de versão e revisão | 01, 02 | *Version control*, *Trunk-based development*, *Streamlining change approval* | *Version control* (1), *Require a PR before merging* (2), *Require status checks to pass* (3), *Block force pushes* (3) |
| 2. Integração contínua e testes | 03, 04, 05, 19 | *Continuous integration*, *Test automation*, *Code maintainability* | *Defined build process* (1), *Building and testing of artifacts in virtualized environments* (2), *Regular automated tests* (2), *Smoke Test* (4) |
| 3. Segurança na esteira | 06, 07 | *Pervasive security* | *Test for stored secrets in code* (1), *Software Composition Analysis (server side)* (2), *Simple Scan* (2), *Static analysis for important server side components* (3), *Block pushes containing secrets* (3) |
| 4. Artefato, ambientes e infraestrutura | 08, 09, 15, 16, 17, 20 | *Continuous delivery*, *Deployment automation*, *Flexible infrastructure*, *Pervasive security* | *Automated deployment process* (1), *SBOM of components* (2), *Environment depending configuration parameters (secrets)* (2), *Test the cloud configuration* (2), *Handover of confidential parameters* (3), *Same artifact for environments* (4) |
| 5. Liberação progressiva | 10, 11, 18 | *Continuous delivery*, *Deployment automation*, *Monitoring and observability* | *Simple application metrics* (1), *Centralized application logging* (2), *Canary deployment* (4), *Blue/Green Deployment* (5) |
| 6. Medição e melhoria | 13, 21 | *Monitoring systems to inform business decisions*, *Proactive failure notification*, *Visibility of work in the value stream* | Sem atividade correspondente |
| Transversal | 12, 14 | *Platform engineering*, *Code maintainability* | Atividades das fases aplicadas por reaproveitamento |

A linha de corte proposta pelo cliente em 10/12/2026, antes do nível Avançado e perto da implantação canário, corresponde à fronteira entre as fases 4 e 5. O cenário 20 fica na fase 4 porque verifica a imagem publicada pelo cenário 08. O cenário 19 fica na fase 2 porque roda sobre a API e o *front-end* dos cenários 03 e 04 em um *pull request*. O nível SLSA atribuído ao cenário 20 deve ser conferido na documentação de atestações do GitHub antes de ser escrito.

## Escopo

- Páginas reescritas:
    - `index.md`
    - `trilha.md`
    - `autoavaliacao.md`
    - `cenarios/index.md`
    - `referencia/bibliografia.md`
    - `referencia/metricas.md`
    - `README.md` da raiz
- Páginas novas: `modelos-de-referencia.md` e `github-actions.md`.
- Cada `README.md` de cenário troca a seção "Nível C3DM e fontes" por "Fase de adoção e fontes" e substitui os blocos Mermaid por figuras SVG.
- Os testes `tests/pipelines/test_portal.py` passam a exigir a seção nova, o `site_name` novo e a ausência de blocos Mermaid.
- O `mkdocs.yml` perde a configuração de Mermaid e ganha as páginas novas no menu.

## Fora do escopo

Renomear o repositório, abrir o *pull request*, publicar o portal e enviar qualquer comunicação ao cliente dependem de confirmação do Marco.
