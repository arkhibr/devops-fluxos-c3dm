# Trilha de adoção

Esta página organiza os cenários do repositório em seis fases de adoção e em um grupo transversal. A ordem das fases é uma escolha deste portal, justificada pelas dependências técnicas entre as práticas. As referências que dão nome às práticas de cada fase estão na página [Modelos de referência](modelos-de-referencia.md). A esteira mencionada ao longo da página é a sequência automatizada de compilação, teste e implantação que leva uma alteração do código até o ambiente de execução.

![Uma escada de seis degraus mostra as fases da trilha com os cenários de cada uma. Uma equipe está sobre o quarto degrau, artefato e ambientes. Uma linha tracejada vermelha entre o quarto e o quinto degrau marca o fim da primeira etapa. Os degraus de liberação progressiva e de medição e melhoria aparecem em tom claro porque exigem estrutura de operação.](assets/images/quadro-sintese-fases-trilha.svg)

*Figura 1 — Escada das seis fases da trilha de adoção. Fonte: elaboração própria.*

![Seis fases em sequência vertical, do controle de versão à medição, com os cenários de cada fase. Uma linha tracejada separa as fases 1 a 4, que formam a primeira etapa de adoção, das fases 5 e 6. Os cenários 12 e 14 aparecem em uma faixa lateral que atravessa todas as fases.](assets/images/ref-fases-trilha.svg)

*Figura 2 — Fases da trilha de adoção e cenários de cada fase. Fonte: elaboração própria.*

## Fases e cenários

Cada fase reúne cenários que dependem das fases anteriores. A tabela relaciona o objetivo de cada fase, os cenários que a compõem e a fase da qual ela depende.

| Fase | Objetivo | Cenários | Depende de |
| --- | --- | --- | --- |
| 1. Controle de versão e revisão | Garantir que toda alteração passe por um ramo protegido, por revisão e por verificações obrigatórias antes de chegar ao ramo principal | [01](cenarios/01.md), [02](cenarios/02.md) | Nenhuma fase |
| 2. Integração contínua e testes | Compilar e testar automaticamente cada alteração, inclusive com testes de integração e ponta a ponta | [03](cenarios/03.md), [04](cenarios/04.md), [05](cenarios/05.md), [19](cenarios/19.md) | Fase 1 |
| 3. Segurança na esteira | Reprovar automaticamente a alteração que introduz vulnerabilidade, dependência insegura ou segredo no código | [06](cenarios/06.md), [07](cenarios/07.md) | Fase 2 |
| 4. Artefato, ambientes e infraestrutura | Compilar uma única vez, verificar a imagem e promovê-la entre ambientes descritos em código | [08](cenarios/08.md), [09](cenarios/09.md), [15](cenarios/15.md), [16](cenarios/16.md), [17](cenarios/17.md), [20](cenarios/20.md) | Fases 2 e 3 |
| 5. Liberação progressiva | Implantar em produção sem indisponibilidade e reverter com base em medidas da própria aplicação | [10](cenarios/10.md), [11](cenarios/11.md), [18](cenarios/18.md) | Fase 4 |
| 6. Medição e melhoria | Medir o desempenho da entrega e transformar falhas da esteira em itens de trabalho | [13](cenarios/13.md), [21](cenarios/21.md) | Fases 4 e 5 |
| Transversal | Reaproveitar a esteira entre sistemas e aplicá-la a um sistema existente | [12](cenarios/12.md), [14](cenarios/14.md) | Fases 1 a 3 |

A numeração dos cenários segue a ordem em que eles foram acrescentados ao repositório. Por isso a sequência de estudo segue a tabela e não a numeração.

## Níveis das práticas

Cada cenário abre com uma ficha que informa a fase, o nível e as práticas relacionadas. O nível decorre da fase e indica quanto da trilha a equipe precisa ter adotado antes de aplicar a prática.

| Nível | Fases | Cenários |
| --- | --- | --- |
| Básico | 1 e 2 | 01, 02, 03, 04, 05 e 19 |
| Intermediário | 3 e 4, além do cenário transversal 14 | 06, 07, 08, 09, 14, 15, 16, 17 e 20 |
| Avançado | 5 e 6, além do cenário transversal 12 | 10, 11, 12, 13, 18 e 21 |

O cenário 14 é intermediário porque aplica as fases 1 a 3 a um sistema existente. O cenário 12 é avançado porque a biblioteca reutilizável pressupõe esteiras estáveis em mais de um sistema. A linha de corte da primeira etapa de adoção, entre as fases 4 e 5, coincide com a passagem do nível intermediário para o avançado.

## Justificativa da ordem das fases

A fase 1 vem primeiro porque as verificações das demais fases só têm efeito quando o ramo principal exige que elas passem. O [cenário 02](cenarios/02.md) registra essas verificações obrigatórias em um *ruleset*, que é o conjunto de regras de proteção do ramo. O [cenário 01](cenarios/01.md) padroniza as mensagens de *commit* das quais a versão é calculada.

A fase 2 coloca na esteira a compilação e os testes da API e da aplicação web. A fase 3 depende dela porque a análise dinâmica do [cenário 07](cenarios/07.md) precisa da aplicação compilada e em execução. O [cenário 19](cenarios/19.md) fecha a fase 2 com os testes de integração e ponta a ponta contra a aplicação em execução.

A fase 3 precede a promoção entre ambientes para que nenhuma imagem com vulnerabilidade conhecida chegue à homologação. Os [cenários 06](cenarios/06.md) e [07](cenarios/07.md) rodam em cada *pull request* e reprovam a alteração quando encontram um problema.

A fase 4 introduz o artefato único do [cenário 08](cenarios/08.md), que é a imagem de contêiner compilada uma vez e promovida sem recompilação. Os ambientes do [cenário 09](cenarios/09.md), a infraestrutura em código do [cenário 15](cenarios/15.md), a publicação do *front-end* do [cenário 16](cenarios/16.md) e a configuração do [cenário 17](cenarios/17.md) dependem desse artefato. O [cenário 20](cenarios/20.md) também fica nesta fase porque verifica a imagem que o cenário 08 publica.

A fase 5 exige ambientes de produção funcionais e uma medida confiável da saúde da aplicação. O [cenário 18](cenarios/18.md) fornece a taxa de erro que a implantação canário do [cenário 11](cenarios/11.md) usa para decidir entre avançar e reverter. O [cenário 10](cenarios/10.md) troca as versões de uma vez com a implantação *blue-green*.

A fase 6 mede o resultado das fases anteriores e transforma as falhas da esteira em trabalho registrado. O [cenário 13](cenarios/13.md) calcula as métricas de desempenho da entrega a partir dos registros de implantação. O [cenário 21](cenarios/21.md) abre uma *issue* no *backlog* quando a esteira falha no ramo principal.

## Primeira etapa de adoção

As fases 1 a 4 formam uma primeira etapa que uma equipe consegue adotar sem alterar a forma de operar a produção. As fases 5 e 6 dependem de uma estrutura de operação capaz de acompanhar as implantações, interpretar as métricas e responder às notificações. Uma organização que precise priorizar pode encerrar a primeira etapa ao fim da fase 4 e planejar as fases 5 e 6 quando houver equipe dedicada à operação.

A [autoavaliação](autoavaliacao.md) permite identificar quais fases o sistema já cumpre antes de escolher a próxima. O [cenário 14](cenarios/14.md) descreve a adoção das fases 1 a 3 em um sistema existente, começando pela compilação fora da máquina do desenvolvedor e pelas verificações de segurança, sem alterar o código da aplicação.

## Ambientes simulados nos cenários

Os ambientes de homologação e de produção dos cenários 09 a 11 são simulados. As implantações rodam com o Docker Compose em contêineres efêmeros no *runner* do GitHub Actions, que é a máquina que executa os *jobs* e é descartada ao fim de cada execução. As fases 5 e 6 ensinam o mecanismo da prática e não atestam que o repositório opera um sistema em produção.

## Fontes

As capacidades, as atividades e os níveis citados nesta página estão descritos com as respectivas fontes na página [Modelos de referência](modelos-de-referencia.md). A página [Bibliografia](referencia/bibliografia.md) lista as demais referências.
