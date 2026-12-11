# Modelos de referência

Esta página apresenta as três referências que organizam a trilha de adoção do portal. As capacidades do DORA orientam as práticas de entrega de *software*. O OWASP DSOMM orienta as práticas de segurança incorporadas à esteira, que é a sequência automatizada de compilação, teste e implantação. O SLSA orienta a proteção da cadeia de suprimentos do artefato publicado. A ordem das fases da [trilha de adoção](trilha.md) é uma escolha deste portal e se apoia nas dependências entre as práticas, porque nenhuma das três referências define uma sequência única de adoção.

![Três pilares sustentam a faixa da trilha de adoção. O pilar do DORA fornece as capacidades de entrega. O pilar do OWASP DSOMM fornece as atividades de segurança com nível de 1 a 5. O pilar do SLSA fornece os níveis de garantia da compilação e da proveniência do artefato. A faixa mostra as seis fases em ordem.](assets/images/quadro-sintese-tres-referencias.svg)

*Figura 1 — Modelos de referência que sustentam a trilha de adoção. Fonte: elaboração própria.*

![As capacidades do DORA, as atividades do OWASP DSOMM e os níveis do SLSA alimentam as seis fases da trilha de adoção. Cada cenário do portal aponta para os itens das três referências que ele exercita.](assets/images/ref-tres-referencias.svg)

*Figura 2 — Contribuição de cada referência para a trilha de adoção. Fonte: elaboração própria.*

A figura mostra que cada cenário recebe uma fase da trilha e que a fase reúne itens das três referências. Um mesmo cenário pode exercitar uma capacidade do DORA e uma atividade do DSOMM ao mesmo tempo, como ocorre com a análise de segurança do [cenário 06](cenarios/06.md).

## Capacidades do DORA

O DORA, sigla de *DevOps Research and Assessment*, é um programa de pesquisa sobre o desempenho da entrega de *software* mantido pelo Google Cloud. O programa publica um catálogo de capacidades, que são práticas e condições técnicas, de processo e de cultura que a pesquisa associa ao desempenho da entrega e ao desempenho da organização. Cada capacidade tem uma página própria com orientação de implementação, formas de medir e obstáculos frequentes. O catálogo consultado em 11/12/2026 reúne 34 capacidades. O portal usa as 15 capacidades da tabela abaixo, que são as que um repositório de exemplo consegue demonstrar.

As capacidades não têm níveis. A equipe avalia cada uma pela presença de evidências e escolhe as próximas pela restrição que mais limita a entrega. As métricas de desempenho que a pesquisa usa para medir o resultado das capacidades estão descritas na página de [métricas](referencia/metricas.md) e são calculadas pelo [cenário 13](cenarios/13.md).

| Capacidade | Descrição resumida da fonte | Cenários |
| --- | --- | --- |
| *Version control*, ou controle de versão | Manter no controle de versão tudo o que é necessário para reproduzir e rastrear uma versão. | [01](cenarios/01.md), [02](cenarios/02.md) |
| *Trunk-based development*, ou desenvolvimento baseado no tronco | Integrar alterações pequenas ao ramo principal com frequência para evitar conflitos de integração. | [02](cenarios/02.md) |
| *Streamlining change approval*, ou aprovação simplificada de mudanças | Substituir processos pesados de aprovação por revisão entre pares. | [02](cenarios/02.md) |
| *Continuous integration*, ou integração contínua | Integrar e verificar cada alteração com compilação e testes automáticos. | [03](cenarios/03.md), [04](cenarios/04.md), [05](cenarios/05.md), [19](cenarios/19.md) |
| *Test automation*, ou automação de testes | Manter suítes de teste automatizadas e confiáveis ao longo de todo o ciclo de entrega. | [03](cenarios/03.md), [04](cenarios/04.md), [05](cenarios/05.md), [19](cenarios/19.md) |
| *Code maintainability*, ou manutenibilidade do código | Facilitar encontrar, reutilizar e alterar código e manter as dependências atualizadas. | [04](cenarios/04.md), [12](cenarios/12.md) |
| *Pervasive security*, ou segurança incorporada | Incorporar a segurança ao ciclo de desenvolvimento sem reduzir a velocidade de entrega. | [06](cenarios/06.md), [07](cenarios/07.md), [17](cenarios/17.md), [20](cenarios/20.md) |
| *Continuous delivery*, ou entrega contínua | Tornar a implantação um processo confiável e de baixo risco, executável a qualquer momento. | [08](cenarios/08.md), [09](cenarios/09.md), [10](cenarios/10.md), [11](cenarios/11.md), [16](cenarios/16.md) |
| *Deployment automation*, ou automação da implantação | Reduzir a intervenção manual no processo de liberação de versões. | [08](cenarios/08.md), [09](cenarios/09.md), [10](cenarios/10.md), [11](cenarios/11.md), [16](cenarios/16.md) |
| *Flexible infrastructure*, ou infraestrutura flexível | Gerenciar a infraestrutura de nuvem de modo a obter agilidade, disponibilidade e visibilidade de custo. | [15](cenarios/15.md), [16](cenarios/16.md), [17](cenarios/17.md) |
| *Monitoring and observability*, ou monitoramento e observabilidade | Construir ferramentas que ajudem a entender e depurar os sistemas em produção. | [18](cenarios/18.md) |
| *Monitoring systems to inform business decisions*, ou monitoramento para decisões | Ampliar o monitoramento da infraestrutura, do *middleware* e da aplicação para dar retorno rápido aos desenvolvedores. | [13](cenarios/13.md) |
| *Proactive failure notification*, ou notificação proativa de falhas | Configurar notificações que identifiquem problemas críticos antes que eles afetem o usuário. | [21](cenarios/21.md) |
| *Visibility of work in the value stream*, ou visibilidade do trabalho | Tornar visível o fluxo de trabalho da ideia até o resultado para o cliente. | [21](cenarios/21.md) |
| *Platform engineering*, ou engenharia de plataforma | Oferecer caminhos automatizados e seguros que as equipes reaproveitam. | [12](cenarios/12.md), [14](cenarios/14.md) |

As descrições da tabela traduzem o resumo publicado em cada página do catálogo. A página de cada capacidade em https://dora.dev/capabilities/ deve ser consultada antes de uma decisão de adoção, porque o catálogo é atualizado pelo programa.

## OWASP DSOMM

O DSOMM, sigla de *DevSecOps Maturity Model*, é um projeto da fundação OWASP que descreve atividades de segurança para equipes que usam práticas de *DevOps*. O modelo organiza as atividades em dimensões e subdimensões e atribui a cada atividade um nível de 1 a 5, em que o nível mais alto indica uma prática mais exigente ou que depende das anteriores. Os dados consultados em 11/12/2026 são os do arquivo `model.yaml` do repositório oficial, que declara a versão 5.0.2 e contém 251 atividades em seis dimensões.

| Dimensão | Assunto |
| --- | --- |
| *Build and Deployment* | Compilação, implantação e gestão de correções |
| *Culture and Organization* | Desenho, processo, educação e orientação |
| *Implementation* | Endurecimento da aplicação e da infraestrutura, controle de código e gestão de identidade |
| *Information Gathering* | Registros, monitoramento e indicadores de teste |
| *Test and Verification* | Análise estática e dinâmica, intensidade dos testes e consolidação dos defeitos |
| *Agentic AI* | Proteção de dados, isolamento e verificação em sistemas com agentes de inteligência artificial |

O nível do DSOMM vale para cada atividade isoladamente. Por isso um sistema pode ter atividades de nível 4 implantadas e atividades de nível 2 ainda ausentes. O portal usa o nível apenas para indicar a exigência relativa de cada atividade exercitada pelos cenários, sem atribuir um nível único ao sistema.

| Atividade | Subdimensão | Nível | Cenários |
| --- | --- | --- | --- |
| *Version control* | *Development and Source Control* | 1 | [01](cenarios/01.md), [02](cenarios/02.md) |
| *Require a PR before merging* | *Development and Source Control* | 2 | [02](cenarios/02.md) |
| *Require status checks to pass* | *Development and Source Control* | 3 | [02](cenarios/02.md) |
| *Block force pushes* | *Development and Source Control* | 3 | [02](cenarios/02.md) |
| *Defined build process* | *Build* | 1 | [03](cenarios/03.md), [04](cenarios/04.md) |
| *Building and testing of artifacts in virtualized environments* | *Build* | 2 | [03](cenarios/03.md), [04](cenarios/04.md), [05](cenarios/05.md) |
| *Regular automated tests* | *Test Intensity* | 2 | [05](cenarios/05.md), [19](cenarios/19.md) |
| *Smoke Test* | *Application tests* | 4 | [19](cenarios/19.md) |
| *Test for stored secrets in code* | *Static depth for infrastructure* | 1 | [06](cenarios/06.md) |
| *Software Composition Analysis (server side)* | *Static depth for applications* | 2 | [06](cenarios/06.md) |
| *Static analysis for important server side components* | *Static depth for applications* | 3 | [06](cenarios/06.md) |
| *Simple Scan* | *Dynamic depth for applications* | 2 | [07](cenarios/07.md) |
| *Automated deployment process* | *Deployment* | 1 | [09](cenarios/09.md), [16](cenarios/16.md) |
| *SBOM of components* | *Build* | 2 | [20](cenarios/20.md) |
| *Environment depending configuration parameters (secrets)* | *Deployment* | 2 | [09](cenarios/09.md), [17](cenarios/17.md) |
| *Test the cloud configuration* | *Static depth for infrastructure* | 2 | [15](cenarios/15.md), sem a verificação de regras de segurança |
| *Handover of confidential parameters* | *Deployment* | 3 | [17](cenarios/17.md) |
| *Same artifact for environments* | *Deployment* | 4 | [08](cenarios/08.md), [16](cenarios/16.md) |
| *Simple application metrics* | *Monitoring* | 1 | [18](cenarios/18.md) |
| *Centralized application logging* | *Logging* | 2 | [18](cenarios/18.md), no caminho que envia os registros ao CloudWatch Logs |
| *Canary deployment* | *Deployment* | 4 | [11](cenarios/11.md) |
| *Blue/Green Deployment* | *Deployment* | 5 | [10](cenarios/10.md) |

A seção "Fase de adoção e fontes" de cada cenário confirma quais dessas atividades ele exercita de fato. A matriz completa está em https://dsomm.owasp.org e traz a descrição, o risco tratado e a medida sugerida para cada atividade.

## SLSA

O SLSA, sigla de *Supply-chain Levels for Software Artifacts*, é uma especificação que define níveis de garantia sobre a origem e a integridade de um artefato de *software*. A versão 1.2 da especificação tem duas trilhas. A trilha de *build* trata da compilação, enquanto a trilha de fonte trata do controle do código-fonte. O portal usa a trilha de *build*, cujos níveis estão resumidos abaixo a partir da página *Build Track Basics*.

| Nível | Exigência | Ameaça tratada |
| --- | --- | --- |
| *Build* L0 | Nenhuma exigência | Não se aplica |
| *Build* L1 | Proveniência que mostra como o pacote foi compilado | Erros e falta de documentação |
| *Build* L2 | Proveniência assinada, gerada por uma plataforma de compilação hospedada | Adulteração depois da compilação |
| *Build* L3 | Plataforma de compilação endurecida | Adulteração durante a compilação |

A proveniência é o registro verificável de quem compilou o artefato, a partir de qual código e com qual processo. O [cenário 20](cenarios/20.md) gera a proveniência da imagem de contêiner e a verifica antes da implantação. A documentação do GitHub sobre atestações de artefatos afirma que a atestação, por si só, oferece o nível 2 de *build* do SLSA v1.0. O nível 3 exige que a imagem seja construída em um *workflow* reutilizável que isole a compilação do *workflow* chamador, o que o cenário não faz.

## Modelo usado anteriormente

Até 11/12/2026 o portal organizava a trilha pelo *Continuous Delivery 3.0 Maturity Model*, abreviado como CD3M pela fonte e como C3DM no material didático que deu origem ao roteiro. O modelo foi publicado pelo NISI, instituto holandês da indústria de *software*. Ele definia cinco níveis em cinco domínios de entrega contínua. A substituição se deve às limitações da fonte relacionadas na lista a seguir, todas verificadas na cópia arquivada da página original.

- A fonte é uma página institucional de 2019 sem validação empírica publicada cujo endereço original deixou de responder.
- Algumas células exigiam tecnologias específicas, como arquitetura de microsserviços no nível Avançado e inteligência artificial no nível Especialista.
- A segurança aparecia em uma única célula, de testes iniciados manualmente no nível Avançado.
- Infraestrutura como código, observabilidade e cadeia de suprimentos não constavam do modelo, embora o portal tenha cenários para esses temas.

A cópia arquivada da página original permanece disponível em https://web.archive.org/web/20241102224537/https://nisi.nl/continuousdelivery/articles/maturity-model para consulta histórica.

## Fontes

- DORA. *Capability catalog*. https://dora.dev/capabilities/. Consulta em 11/12/2026.
- OWASP. *DevSecOps Maturity Model*. https://dsomm.owasp.org. Dados do arquivo `generated/model.yaml` do repositório https://github.com/devsecopsmaturitymodel/DevSecOps-MaturityModel-data, versão 5.0.2, consultados em 11/12/2026.
- GitHub. *Artifact attestations*. https://docs.github.com/en/actions/concepts/security/artifact-attestations. Consulta em 11/12/2026.
- OpenSSF. *SLSA specification* v1.2, página *Build Track Basics*. https://slsa.dev/spec/v1.2/build-track-basics. Consulta em 11/12/2026.
- Nicole Forsgren, Jez Humble e Gene Kim. *Accelerate: The Science of Lean Software and DevOps*. IT Revolution Press, 2018.

A página de [bibliografia](referencia/bibliografia.md) lista as demais referências do portal.
