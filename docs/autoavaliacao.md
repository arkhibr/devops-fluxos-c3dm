# Autoavaliação por fase

Esta página permite que uma equipe verifique quais fases da [trilha de adoção](trilha.md) um sistema já cumpre. Cada fase tem uma tabela de evidências observáveis, que são fatos que a equipe consegue mostrar sem depender de opinião. Um arquivo do repositório, o histórico de execuções da esteira e um registro de implantação são exemplos de evidência observável. A esteira é a sequência automatizada de compilação, teste e implantação. Cada evidência indica a capacidade do DORA ou a atividade do OWASP DSOMM à qual corresponde, conforme descrito na página [Modelos de referência](modelos-de-referencia.md).

![Uma prancheta lista as seis fases com as fases 1 a 4 marcadas como cumpridas e as fases 5 e 6 em branco. Uma tela com o histórico de execuções da esteira mostra quatro execuções aprovadas e uma reprovada. Uma seta com o rótulo evidência na tela liga a tela à prancheta.](assets/images/quadro-sintese-autoavaliacao.svg)

*Figura 1 — Autoavaliação por evidência mostrada na tela. Fonte: elaboração própria.*

## Como aplicar

A avaliação funciona melhor com duas ou três pessoas que conheçam o código, a esteira e a operação em produção. O grupo percorre as fases na ordem da trilha e marca cada evidência como presente somente quando ela pode ser mostrada na tela. Uma fase está cumprida quando todas as suas evidências estão presentes. A próxima fase a adotar é a primeira que ainda tem evidência ausente. O estudo dessa fase começa pelos cenários indicados na coluna Cenário das evidências ausentes.

![Percurso da avaliação em três faixas. Na preparação, o grupo reúne as pessoas e abre o repositório. Na avaliação, cada evidência da fase é mostrada na tela ou marcada como ausente. A fase é registrada como cumprida quando nenhuma evidência falta. No resultado, o grupo registra as fases cumpridas, escolhe a próxima fase e agenda a reavaliação.](assets/images/ref-autoavaliacao.svg)

*Figura 2 — Percurso de uma sessão de autoavaliação. Fonte: elaboração própria.*

A avaliação deve ser repetida depois da adoção de cada fase, com as mesmas pessoas sempre que possível, para comparar o resultado com a medição anterior. O [cenário 14](cenarios/14.md) mostra essa repetição em um sistema existente, antes e depois da adoção da biblioteca de *workflows*.

## Fase 1. Controle de versão e revisão

| Evidência observável | Referência | Cenário |
| --- | --- | --- |
| Todo o código, a configuração da esteira e os *scripts* de implantação estão no controle de versão. | DORA *Version control*. DSOMM *Version control*, nível 1 | [01](cenarios/01.md) |
| O ramo principal rejeita *push* direto e exige *pull request*. | DORA *Streamlining change approval*. DSOMM *Require a PR before merging*, nível 2 | [02](cenarios/02.md) |
| O ramo principal só aceita a integração quando as verificações obrigatórias da esteira passam. | DSOMM *Require status checks to pass*, nível 3 | [02](cenarios/02.md) |
| O ramo principal bloqueia o *force push*, que reescreve o histórico. | DSOMM *Block force pushes*, nível 3 | [02](cenarios/02.md) |
| A versão de cada entrega é calculada a partir das mensagens de *commit*, sem edição manual. | DORA *Version control* | [01](cenarios/01.md) |

## Fase 2. Integração contínua e testes

| Evidência observável | Referência | Cenário |
| --- | --- | --- |
| Cada *pull request* dispara a compilação em uma máquina limpa, fora da máquina do desenvolvedor. | DORA *Continuous integration*. DSOMM *Defined build process*, nível 1, e *Building and testing of artifacts in virtualized environments*, nível 2 | [03](cenarios/03.md), [04](cenarios/04.md) |
| Os testes automatizados rodam em cada *pull request* e reprovam a alteração quando falham. | DORA *Test automation* | [03](cenarios/03.md), [04](cenarios/04.md) |
| A esteira recusa a alteração quando a cobertura de testes fica abaixo do limite combinado. | DORA *Test automation* | [03](cenarios/03.md), [04](cenarios/04.md) |
| Os próprios *workflows* passam por *lint* e por testes estruturais. | DORA *Continuous integration* | [05](cenarios/05.md) |
| A esteira roda testes de integração e um teste ponta a ponta contra a aplicação em execução. | DORA *Test automation*. DSOMM *Smoke Test*, nível 4 | [19](cenarios/19.md) |

## Fase 3. Segurança na esteira

| Evidência observável | Referência | Cenário |
| --- | --- | --- |
| A esteira procura segredos no código e no histórico e reprova a alteração que os contém. | DORA *Pervasive security*. DSOMM *Test for stored secrets in code*, nível 1 | [06](cenarios/06.md) |
| A esteira analisa as dependências e reprova a alteração que introduz vulnerabilidade conhecida. | DSOMM *Software Composition Analysis (server side)*, nível 2 | [06](cenarios/06.md) |
| A análise estática de segurança do código roda em cada *pull request*, e os alertas aparecem na aba de segurança do repositório. | DSOMM *Static analysis for important server side components*, nível 3 | [06](cenarios/06.md) |
| A esteira executa uma varredura dinâmica contra a aplicação em execução. | DSOMM *Simple Scan*, nível 2 | [07](cenarios/07.md) |

## Fase 4. Artefato, ambientes e infraestrutura

| Evidência observável | Referência | Cenário |
| --- | --- | --- |
| A imagem de contêiner é compilada uma única vez e promovida entre ambientes pelo mesmo *digest*, que é o identificador do conteúdo da imagem. | DORA *Continuous delivery*. DSOMM *Same artifact for environments*, nível 4 | [08](cenarios/08.md) |
| A implantação em homologação e em produção é feita pela esteira, com aprovação registrada para produção. | DORA *Deployment automation*. DSOMM *Automated deployment process*, nível 1 | [09](cenarios/09.md) |
| A configuração e os segredos de cada ambiente ficam fora do código e são entregues à aplicação no momento da execução. | DSOMM *Environment depending configuration parameters (secrets)*, nível 2, e *Handover of confidential parameters*, nível 3 | [09](cenarios/09.md), [17](cenarios/17.md) |
| A infraestrutura dos ambientes está descrita em código e o plano de alteração é revisado no *pull request*. | DORA *Flexible infrastructure*. DSOMM *Test the cloud configuration*, nível 2, sem a verificação de regras de segurança | [15](cenarios/15.md) |
| O *front-end* é publicado em cada ambiente a partir do mesmo pacote compilado. | DORA *Continuous delivery* | [16](cenarios/16.md) |
| A imagem publicada tem inventário de componentes, varredura de vulnerabilidades e proveniência verificada antes da implantação. | DSOMM *SBOM of components*, nível 2. SLSA, trilha de *build* | [20](cenarios/20.md) |

## Fase 5. Liberação progressiva

| Evidência observável | Referência | Cenário |
| --- | --- | --- |
| A troca de versão em produção ocorre sem indisponibilidade e pode ser revertida pela esteira. | DORA *Deployment automation*. DSOMM *Blue/Green Deployment*, nível 5 | [10](cenarios/10.md) |
| Uma fração do tráfego recebe a versão nova antes das demais, e a esteira decide avançar ou reverter. | DORA *Continuous delivery*. DSOMM *Canary deployment*, nível 4 | [11](cenarios/11.md) |
| A aplicação exporta métricas, registros e rastros, e a taxa de erro medida orienta a decisão da implantação. | DORA *Monitoring and observability*. DSOMM *Simple application metrics*, nível 1, e *Centralized application logging*, nível 2, quando os registros seguem para o CloudWatch Logs | [18](cenarios/18.md) |

## Fase 6. Medição e melhoria

| Evidência observável | Referência | Cenário |
| --- | --- | --- |
| As métricas de desempenho da entrega são calculadas a partir dos registros de implantação e acompanhadas ao longo do tempo. | DORA, métricas de desempenho da entrega | [13](cenarios/13.md) |
| A falha da esteira no ramo principal abre um item no *backlog* sem digitação, e a execução seguinte bem-sucedida o fecha. | DORA *Proactive failure notification* e *Visibility of work in the value stream* | [21](cenarios/21.md) |

## Registro do resultado

O resultado é registrado em uma tabela com uma linha por fase, a data da avaliação e as evidências ausentes. O modelo abaixo pode ser copiado para o repositório do sistema avaliado.

| Fase | Cumprida | Evidências ausentes | Data |
| --- | --- | --- | --- |
| 1. Controle de versão e revisão | Sim ou não | Lista das evidências ausentes | DD/MM/AAAA |
| 2. Integração contínua e testes | Sim ou não | Lista das evidências ausentes | DD/MM/AAAA |
| 3. Segurança na esteira | Sim ou não | Lista das evidências ausentes | DD/MM/AAAA |
| 4. Artefato, ambientes e infraestrutura | Sim ou não | Lista das evidências ausentes | DD/MM/AAAA |
| 5. Liberação progressiva | Sim ou não | Lista das evidências ausentes | DD/MM/AAAA |
| 6. Medição e melhoria | Sim ou não | Lista das evidências ausentes | DD/MM/AAAA |

As fases são cumulativas na ordem da trilha. Uma fase posterior com todas as evidências presentes não substitui uma fase anterior incompleta, porque as práticas posteriores dependem das anteriores para produzir efeito.
