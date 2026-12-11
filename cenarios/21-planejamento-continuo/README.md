# Falha da esteira abre item no *backlog* sem digitação

## Problema que a prática resolve

Quando um *workflow* falha no ramo `main`, o GitHub mostra um X vermelho na lista de execuções e envia um e-mail a quem fez o *push*. Nenhum dos dois entra no *backlog*, a lista ordenada de trabalho da equipe. A falha só se torna trabalho planejado se alguém a notar, abrir uma *issue* à mão e copiar o *link* da execução e a mensagem de erro. Em equipes com muitas execuções por dia, ficam sem registro as falhas intermitentes e as falhas de *workflows* agendados como o `13 Métricas`. Quando alguém as registra, surgem *issues* repetidas para o mesmo problema e *issues* que continuam abertas depois que a esteira voltou a passar.

A prática descrita aqui faz cada falha detectada pela esteira abrir um item no *backlog* sem digitação. Este cenário implementa a prática com o próprio GitHub. Cada *workflow* monitorado tem no máximo uma *issue* aberta com o rótulo `falha-esteira`. Uma falha na `main` abre essa *issue* ou atualiza a que já existe. O corpo da *issue* traz o *link* da execução, o job e o passo que falharam e o final do log. A próxima execução bem-sucedida do mesmo *workflow* fecha a *issue* com um comentário que aponta a execução que passou.

## Workflow do cenário

O arquivo `21-planejamento.yml` usa o evento `workflow_run`, que dispara quando outro *workflow* termina. O GitHub entrega no evento o nome do *workflow*, o identificador e o *link* da execução, o *commit* e a conclusão da execução. A conclusão assume valores como `success`, `failure` ou `cancelled`. O trabalho se divide em duas partes. O script `falha_esteira.py`, deste cenário, lê a execução e decide o estado desejado da *issue*. A *composite action* `issue-unica` em `.github/actions/issue-unica/` abre, atualiza ou fecha a *issue*. Essa *action* é a mesma que o [cenário 01](../../docs/cenarios/01.md) usa para manter a *issue* `release-pendente`, de modo que o repositório tem uma só implementação da regra de *issue* única.

![A condição do job do workflow 21 descarta pull request e fork. O falha_esteira.py ignora conclusões canceladas, ignoradas ou obsoletas. Na falha, a action issue-unica abre ou atualiza a issue falha-esteira, que é fechada no sucesso.](../../docs/assets/images/c21-decisao-issue.svg)

*Figura 1 — Decisão do workflow 21 sobre a issue falha-esteira. Fonte: elaboração própria.*

A Figura 2 mostra a troca de mensagens entre os participantes durante uma execução do workflow 21, do evento até a ação sobre a *issue*.

![Sequência de mensagens do workflow 21 com o falha_esteira.py, a action issue-unica e a API do GitHub. A sequência vai do evento workflow_run disparado pelo workflow monitorado até a criação, edição ou fechamento da issue.](../../docs/assets/images/c21-sequencia-workflow-run.svg)

*Figura 2 — Sequência entre o workflow monitorado, o workflow 21 e a API do GitHub. Fonte: elaboração própria.*

### Gatilho e workflows monitorados

O evento `workflow_run` exige a lista dos *workflows* observados pelo campo `name` de cada um. O filtro `branches: [main]` descarta as execuções de outros ramos.

Arquivo completo: [`.github/workflows/21-planejamento.yml`, linhas 7 a 28](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/21-planejamento.yml#L7-L28).

```yaml
on:
  workflow_run:
    workflows:
      - 00 Repositório
      - 01 Release
      - 02 Rulesets
      - 03 API .NET
      - 04 Aplicação web React
      - 05 Teste da esteira
      - 06 Segurança estática
      - 07 Segurança dinâmica
      - 08 Artefato único
      - 09 Ambientes
      - 13 Métricas
      - 15 Infraestrutura como código
      - 16 Publicação do front-end em S3
      - 17 Configuração e segredos da AWS
      - 18 Observabilidade
      - 19 Integração e ponta a ponta
      - Portal
    types: [completed]
    branches: [main]
```

A lista contém todos os *workflows* que rodam em *push* na `main` e inclui também o `09 Ambientes`, que o cenário 08 dispara. O `13 Métricas`, que roda por agendamento, também faz parte da lista. Ficam de fora os *workflows* que só rodam em *pull request*, como o `01 Título do pull request`. Também ficam de fora os de execução manual como o `10 Blue-green` e o `11 Canário`, cujas entradas `simular_falha` e `forcar_erros` provocam falhas de propósito. O teste `test_monitora_todo_workflow_que_roda_na_main` reprova o *pull request* que cria um *workflow* novo na `main` sem incluí-lo nessa lista, ou que renomeia um *workflow* e deixa o nome antigo nela.

### Permissões, concorrência e guarda

Arquivo completo: [`.github/workflows/21-planejamento.yml`, linhas 30 a 47](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/21-planejamento.yml#L30-L47).

```yaml
permissions:
  contents: read
  actions: read
  issues: write

# Uma fila por workflow monitorado: duas conclusões do mesmo workflow não disputam a mesma issue,
# e workflows diferentes não esperam um pelo outro.
concurrency:
  group: planejamento-${{ github.event.workflow_run.workflow_id }}
  cancel-in-progress: false

jobs:
  backlog:
    # Execuções de pull request vindas de um fork cujo ramo também se chama main passariam pelo
    # filtro branches. Só contam as execuções do próprio repositório que não vieram de pull request.
    if: >-
      github.event.workflow_run.event != 'pull_request' &&
      github.event.workflow_run.head_repository.full_name == github.repository
```

A permissão `actions: read` permite ler os jobs e o log da execução monitorada. A permissão `issues: write` permite criar o rótulo e manter a *issue*, sem que o *workflow* receba qualquer permissão de escrita no código. O grupo de concorrência usa o identificador do *workflow* monitorado, de modo que duas conclusões do mesmo *workflow* são tratadas uma depois da outra e não criam duas *issues*. *Workflows* diferentes ficam em grupos distintos e por isso não esperam um pelo outro.

O filtro `branches: [main]` compara apenas o nome do ramo. Um *pull request* aberto a partir de um *fork* cujo ramo também se chama `main` passaria por ele. A condição do job descarta as execuções disparadas por *pull request* e as que não vêm do próprio repositório. O evento `workflow_run` sempre executa a versão deste *workflow* que está na `main`, mesmo quando o *workflow* monitorado foi disparado a partir de outro ramo. Uma alteração neste arquivo só passa a valer depois do *merge* do *pull request* na `main`.

### Descrição da execução

O passo `Descrever a execução concluída` recebe os dados do evento por variáveis de ambiente e executa o `falha_esteira.py`. A função `estado_desejado` traduz a conclusão da execução em um estado da *issue*. As conclusões `failure`, `timed_out` e `startup_failure` pedem a *issue* aberta e a conclusão `success` pede a *issue* fechada. Qualquer outra conclusão, como `cancelled` ou `skipped`, deixa a *issue* como está porque uma execução cancelada não informa se o código do *commit* passa nas verificações.

Os eventos `workflow_run` podem chegar fora de ordem quando duas execuções terminam próximas. A função `obsoleta` impede que a falha de uma execução antiga reabra a *issue* depois que uma execução mais nova já passou.

Arquivo completo: [`cenarios/21-planejamento-continuo/falha_esteira.py`, linhas 40 a 51](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/21-planejamento-continuo/falha_esteira.py#L40-L51).

```python
def obsoleta(run_id: int, recentes: list[dict]) -> bool:
    """Verdadeiro se outra execução mais nova do mesmo workflow na main já terminou com resultado.

    Os eventos workflow_run podem chegar fora de ordem. Sem esta verificação, a falha de uma
    execução antiga reabriria a issue depois que uma execução mais nova já passou.
    """
    return any(
        r["databaseId"] > run_id
        and r.get("event") != "pull_request"
        and (r.get("conclusion") in FALHAS or r.get("conclusion") == SUCESSO)
        for r in recentes
    )
```

Quando a *issue* deve ficar aberta, o script consulta os jobs da execução com `gh run view --json jobs` e o log dos passos que falharam com `gh run view --log-failed`. O corpo da *issue* traz o *link* da execução, o *commit*, o job e o passo que falharam e as 30 últimas linhas do log. Essas linhas chegam sem carimbos de hora, sem códigos de cor e com os segredos já mascarados pelo GitHub. Se o log não estiver disponível, por exemplo numa falha de inicialização, a *issue* é aberta mesmo assim e informa a ausência. O script grava o corpo num arquivo e entrega o estado, o título e o comentário de fechamento pelas saídas do passo.

### Issue única pela composite action

A *composite action* `issue-unica` decide a partir do estado atual das *issues*, independentemente do evento que a disparou. A cada execução ela compara a *issue* que deveria existir com as que existem e faz apenas a mudança que iguala as duas situações. Uma segunda execução com a mesma entrada encontra o estado já ajustado e não altera nada, o que impede a abertura de *issues* duplicadas.

Arquivo completo: [`.github/actions/issue-unica/issue_unica.py`, linhas 50 a 57](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/actions/issue-unica/issue_unica.py#L50-L57).

```python
def decidir(deve_existir: bool, abertas: list[int]) -> Decisao:
    """Converge para no máximo uma issue aberta, a mais antiga, quando ela deve existir."""
    ordenadas = sorted(abertas)
    if not deve_existir:
        return Decisao("fechar", fechar=ordenadas) if ordenadas else Decisao("nada")
    if not ordenadas:
        return Decisao("criar")
    return Decisao("atualizar", numero=ordenadas[0], fechar=ordenadas[1:])
```

| Estado desejado | Issues abertas com o rótulo e a chave | Ação |
| --- | --- | --- |
| Fechada | Nenhuma | Nada a fazer |
| Fechada | Uma ou mais | Fecha todas com o comentário de fechamento |
| Aberta | Nenhuma | Cria a *issue* |
| Aberta | Uma ou mais | Atualiza a mais antiga e fecha as demais como duplicadas |

Um mesmo rótulo agrupa as *issues* de vários *workflows*. Para separá-las, a *action* recebe como chave o nome do *workflow*. Ela grava essa chave no corpo da *issue* como um comentário HTML invisível, no formato `<!-- issue-unica: 03 API .NET -->`. Na busca, só contam as *issues* abertas com o rótulo e esse marcador. O título não serve de chave porque a busca do GitHub não filtra por título exato. A *action* recebe as entradas por variáveis de ambiente e nunca as interpola no comando, para que um título com aspas ou crases não seja executado como código no *shell*.

Arquivo completo: [`.github/workflows/21-planejamento.yml`, linhas 64 a 75](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/21-planejamento.yml#L64-L75).

```yaml
      - name: Abrir, atualizar ou fechar a issue do workflow
        id: issue
        if: steps.descricao.outputs.estado != ''
        uses: ./.github/actions/issue-unica
        with:
          rotulo: falha-esteira
          chave: ${{ github.event.workflow_run.name }}
          estado: ${{ steps.descricao.outputs.estado }}
          titulo: ${{ steps.descricao.outputs.titulo }}
          corpo-arquivo: ${{ runner.temp }}/corpo.md
          comentario-fechamento: ${{ steps.descricao.outputs.comentario }}
          descricao-rotulo: Falha de workflow na main, aberta e fechada pela esteira
```

O rótulo é criado na primeira vez que a *action* precisa dele. Uma nova falha do mesmo *workflow* reescreve o corpo da *issue* com a execução mais recente, sem abrir outra. Um erro ao falar com a API do GitHub reprova o job do `21 Planejamento contínuo`, porque nesse caso a falha monitorada deixaria de chegar ao *backlog*.

### Limites

A *issue* não recebe responsável nem prioridade. Ela entra no *backlog* com o rótulo, enquanto a triagem continua sendo uma decisão da equipe. Sugerir prioridade automaticamente é uma prática posterior, que este cenário não cobre. Uma falha intermitente abre a *issue* e a execução seguinte, se passar, a fecha. O histórico fica registrado na *issue* fechada, de modo que a equipe precisa olhar as *issues* fechadas do rótulo para perceber a repetição. O GitHub não encadeia mais de três níveis de *workflows* pelo evento `workflow_run`. A sequência `08 Artefato único`, `09 Ambientes` e `21 Planejamento contínuo` já ocupa os três, de modo que nenhum *workflow* pode ser disparado pela conclusão do `21 Planejamento contínuo`.

### Arquivos do cenário

| Arquivo | Papel |
| --- | --- |
| [`.github/workflows/21-planejamento.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/21-planejamento.yml) | *Workflow* disparado pela conclusão dos *workflows* da `main`. |
| [`cenarios/21-planejamento-continuo/falha_esteira.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/21-planejamento-continuo/falha_esteira.py) | Lê a execução e decide o estado desejado e o texto da *issue*. |
| [`.github/actions/issue-unica/action.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/actions/issue-unica/action.yml) | *Composite action* que mantém no máximo uma *issue* aberta por rótulo e chave. |
| [`.github/actions/issue-unica/issue_unica.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/actions/issue-unica/issue_unica.py) | Regra de convergência usada pela *action* e pelo cenário 01. |
| [`tests/pipelines/test_21_planejamento.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/tests/pipelines/test_21_planejamento.py) | Testes das regras, do ciclo falha, falha e sucesso sem duplicatas e da estrutura do *workflow*. |

## Como executar

1. Rode `python -m pytest tests/pipelines/test_21_planejamento.py`. O teste `test_ciclo_falha_falha_sucesso_mantem_uma_issue` simula duas falhas seguidas e um sucesso contra um GitHub em memória e confere que existe uma única *issue*, atualizada pela segunda falha e fechada pelo sucesso.
2. Para ver o cenário no GitHub, provoque uma falha num *workflow* monitorado na `main`. O caminho mais simples é um *commit* que quebre um teste de `tests/pipelines/`, o que reprova o `00 Repositório`. Num *fork* ou repositório de estudo, o *commit* pode ir direto à `main`. Neste repositório, ele passa por *pull request*.
3. Ao fim da execução com falha, o `21 Planejamento contínuo` roda sozinho. Confira com `gh run list --workflow 21-planejamento.yml` e veja a *issue* com `gh issue list --label falha-esteira`. O resultado esperado é uma *issue* intitulada `Falha na esteira: 00 Repositório`, com o *link* da execução, o job `pytest` e o final do log.
4. Repita a execução com `gh run rerun <id> --failed`. A mesma *issue* é atualizada, sem outra ser aberta.
5. Reverta o *commit*. Quando o `00 Repositório` passar, a *issue* é fechada com um comentário que aponta a execução bem-sucedida.

## Como levar a prática a um sistema existente

1. Copie a pasta `.github/actions/issue-unica/` para o repositório. A *action* só depende do Python e da CLI `gh`, que já existem nos executores hospedados pelo GitHub.
2. Copie o `21-planejamento.yml` e o `falha_esteira.py` e troque a lista `workflows` pelos nomes dos *workflows* do sistema. Monitore os que rodam no ramo principal e os agendados. Os de *pull request* ficam de fora, porque a falha deles já aparece para o autor da mudança.
3. Combine com a equipe quem faz a triagem das *issues* `falha-esteira`. O rótulo pode alimentar o filtro de um painel ou um quadro do GitHub Projects, no qual uma regra do próprio quadro atribui cada *issue* ao responsável da semana.
4. Se o *backlog* ficar em outra ferramenta, como Jira ou Azure Boards, mantenha o `falha_esteira.py` e troque apenas a classe `GitHub` do `issue_unica.py` por uma que fale com a API dessa ferramenta. A regra de convergência continua a mesma.
5. Acompanhe a quantidade de *issues* `falha-esteira` abertas e fechadas por semana. Muitas *issues* reabertas para o mesmo *workflow* indicam um teste instável, que merece um item de trabalho próprio.

## Fase de adoção e fontes

O cenário pertence à fase 6 da [trilha](../../docs/trilha.md), chamada Medição e melhoria. Ele exercita a capacidade *Proactive failure notification* do DORA, que trata da notificação proativa de falhas, porque cada falha na `main` chega ao *backlog* sem depender de alguém notar o e-mail. Ele também exercita a capacidade *Visibility of work in the value stream*, que trata da visibilidade do trabalho no fluxo de valor, já que a falha passa a ocupar um item rastreável junto ao restante do trabalho. Nenhuma atividade do OWASP DSOMM corresponde a este cenário, de modo que ele fica sem mapeamento para esse modelo.

A documentação do GitHub sobre o evento `workflow_run`, em https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run, descreve o gatilho e os dados da execução. A documentação da CLI, em https://cli.github.com/manual/gh_run_view, descreve as opções `--json jobs` e `--log-failed`. A página [Modelos de referência](../../docs/modelos-de-referencia.md) descreve o DORA e o OWASP DSOMM e explica o critério usado em cada fase da trilha.
