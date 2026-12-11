# Conceitos do GitHub Actions

Esta página apresenta o vocabulário do GitHub Actions usado nos cenários do repositório. Cada conceito traz uma definição, a finalidade, um trecho real de *workflow* com o endereço exato no GitHub e a lista dos cenários que o empregam. A leitura prévia desta página permite acompanhar os arquivos `cenarios/NN-*/README.md` sem interromper a leitura para consultar a documentação do produto.

![Um evento push ou pull_request dispara o workflow 00-repositorio.yml. O workflow contém os jobs pytest e yamllint, cada um com quatro steps e um runner ubuntu-latest próprio. O step que instala o Python usa a action actions/setup-python. Cada job devolve um estado ao pull request.](assets/images/quadro-sintese-anatomia-workflow.svg)

*Figura 1 — Síntese das peças de um workflow. Fonte: elaboração própria.*

## Visão geral das peças

O GitHub Actions é o serviço de automação do GitHub que executa tarefas em resposta a acontecimentos do repositório. Um evento como a abertura de um *pull request*, o pedido de integração de alterações, dispara um *workflow*. O *workflow* é composto por *jobs*, que são unidades de trabalho executadas em máquinas chamadas *runners*. Cada *job* é uma sequência de *steps*, os passos que executam comandos ou *actions*, componentes prontos e reaproveitáveis. O resultado de cada *job* volta ao *pull request* como uma verificação que o *ruleset*, o conjunto de regras do ramo, pode exigir antes da integração.

![Diagrama em três faixas. Na primeira, o evento pull_request dispara o workflow 00-repositorio.yml. Na segunda faixa os jobs actionlint, yamllint e pytest rodam em paralelo em runners ubuntu-latest separados, com steps de uses e de run. Na terceira faixa cada job publica uma verificação no pull request, das quais actionlint e pytest são obrigatórias no ruleset.](assets/images/gha-anatomia-workflow.svg)

*Figura 2 — Anatomia de um workflow do GitHub Actions. Fonte: elaboração própria.*

O passo 1 da figura mostra o evento que inicia o *workflow* `00-repositorio.yml`. O passo 2 distribui os três *jobs* entre *runners* separados, que trabalham ao mesmo tempo. No passo 3 cada *job* termina e publica no *pull request* uma verificação com o próprio nome, que é o mesmo nome cobrado pelo *ruleset* do [cenário 02](cenarios/02.md).

## Evento e gatilho

Evento é um acontecimento no repositório ou fora dele que pode iniciar um *workflow*. Gatilho é a declaração desse evento na chave `on` do arquivo YAML. A chave `on` define quando a automação roda, o que evita execuções desnecessárias e garante que as verificações aconteçam no momento certo do fluxo de trabalho.

Os eventos `pull_request` e `push` são os mais frequentes no repositório. O filtro `paths` restringe a execução às alterações em certas pastas, enquanto o filtro `branches` limita o evento a ramos específicos, como o `main`. O trecho a seguir mostra os dois filtros no *workflow* da API.

Trecho de [`.github/workflows/03-api.yml`, linhas 3 a 16](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/03-api.yml#L3-L16).

```yaml
on:
  pull_request:
    paths:
      - apps/api/**
      - .github/workflows/03-api.yml
      - .github/workflows/lib-dotnet-ci.yml
      - .github/actions/resumo-falha/**
  push:
    branches: [main]
    paths:
      - apps/api/**
      - .github/workflows/03-api.yml
      - .github/workflows/lib-dotnet-ci.yml
      - .github/actions/resumo-falha/**
```

Um *pull request* que altera somente arquivos do portal deixa este *workflow* de fora, porque nenhum arquivo alterado corresponde aos caminhos listados. A lista inclui o próprio arquivo do *workflow* e a biblioteca que ele chama, de modo que uma mudança na esteira também passa pela verificação. Os *workflows* com verificações obrigatórias, como `00-repositorio.yml` e `portal.yml`, dispensam o filtro `paths` porque uma verificação obrigatória que não roda deixa o *pull request* bloqueado à espera dela.

Além dos eventos de código, três outros gatilhos aparecem nos cenários do repositório. O gatilho `workflow_dispatch` permite iniciar o *workflow* manualmente pela interface ou pela linha de comando, com entradas digitadas por quem o executa. O gatilho `workflow_run` inicia um *workflow* quando outro termina, o que encadeia esteiras distintas sem que uma precise conhecer a outra. O trecho do [cenário 09](cenarios/09.md) combina esses dois gatilhos no mesmo arquivo.

Trecho de [`.github/workflows/09-ambientes.yml`, linhas 3 a 13](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L3-L13).

```yaml
on:
  workflow_run:
    workflows: ["08 Artefato único"]
    types: [completed]
    branches: [main]
  workflow_dispatch:
    inputs:
      sha:
        description: Prefixo de 7 a 40 caracteres hexadecimais do commit cuja imagem será implantada
        required: true
        type: string
```

O `workflow_run` observa o *workflow* chamado `08 Artefato único` e dispara quando ele conclui no ramo `main`. O valor de `workflows` é o campo `name` do outro arquivo, por isso renomear um *workflow* exige revisar quem o observa. O `workflow_dispatch` declara a entrada obrigatória `sha`, que identifica o *commit* cuja imagem será implantada sem esperar uma nova execução do cenário 08.

O gatilho `schedule` executa o *workflow* em horários definidos por uma expressão *cron*, o formato de agendamento herdado do Unix. O [cenário 13](cenarios/13.md) usa esse gatilho para recalcular as métricas toda segunda-feira às 9 horas no fuso UTC.

Trecho de [`.github/workflows/13-metricas.yml`, linhas 3 a 12](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/13-metricas.yml#L3-L12).

```yaml
on:
  schedule:
    - cron: "0 9 * * 1"
  workflow_dispatch:
    inputs:
      dias:
        description: Tamanho da janela de coleta, em dias
        required: false
        type: string
        default: "30"
```

Os filtros `paths` e `branches` aparecem em quase todos os cenários a partir do 02. O `workflow_dispatch` está nos cenários 01 e 08, nos cenários de 09 a 11 e nos cenários de 15 a 18, além do cenário 13. O `workflow_run` aparece nos cenários 09 e 21, enquanto o `schedule` aparece somente no cenário 13.

## Workflow

*Workflow* é um arquivo YAML na pasta `.github/workflows/` que descreve um processo automatizado com nome, gatilhos, permissões e *jobs*. Ele serve para versionar a esteira junto com o código, de modo que toda alteração na automação passa pela mesma revisão que uma alteração na aplicação.

Trecho de [`.github/workflows/00-repositorio.yml`, linhas 2 a 20](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/00-repositorio.yml#L2-L20).

```yaml
name: 00 Repositório

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  actionlint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4.2.2
      - name: Verificar workflows com actionlint
        run: >-
          docker run --rm -v "$PWD":/repo -w /repo
          rhysd/actionlint@sha256:b1934ee5f1c509618f2508e6eb47ee0d3520686341fec936f3b79331f9315667
```

O campo `name` é o nome exibido na aba *Actions* e o nome que outros *workflows* citam em `workflow_run`. Os arquivos do repositório seguem o prefixo numérico do cenário, como `09-ambientes.yml`. As bibliotecas usam o prefixo `lib-` no lugar do número. Cada execução de um *workflow* recebe um número sequencial, mostrado ao lado do nome na lista de execuções.

![Lista de execuções da aba Actions filtrada pelo ator dependabot. A barra lateral mostra os workflows do repositório. A lista principal mostra dez execuções disparadas pelo pull request número 61, uma por workflow, das quais nove terminaram com sucesso e uma com falha.](assets/images/gha-tela-execucoes.png)

*Figura 3 — Lista de execuções de um mesmo pull request. Fonte: captura da interface do GitHub em 11/12/2026.*

A barra lateral da figura lista os *workflows* do repositório pelo campo `name`. A lista principal mostra que o *pull request* de número 61 disparou dez *workflows* diferentes. Isso acontece porque cada arquivo declara o próprio gatilho `pull_request` e os filtros `paths` de cada um aceitaram os arquivos alterados. Cada linha traz o nome do *workflow*, o número da execução, o ramo e a duração. A execução de `19 Integração e ponta a ponta` falhou enquanto as demais passaram, o que mostra que os *workflows* rodam de forma independente.

Todos os cenários têm pelo menos um *workflow*, com exceção do 14 e do 20, cuja prática se apoia em arquivos de outros cenários.

## Job

*Job* é um conjunto de *steps* executado em um único *runner*, declarado como uma chave dentro de `jobs`. Os *jobs* de um *workflow* rodam em paralelo por padrão, o que reduz a duração total quando as verificações são independentes, como as três do `00-repositorio.yml`.

![Página da execução 142 do workflow 00 Repositório disparada por pull request. Os jobs actionlint, yamllint e pytest aparecem concluídos com sucesso no mesmo bloco do grafo, o que indica que rodaram em paralelo.](assets/images/gha-tela-jobs-paralelos.png)

*Figura 4 — Jobs paralelos do workflow 00 Repositório. Fonte: captura da interface do GitHub em 11/12/2026.*

A figura mostra os três *jobs* empilhados no mesmo bloco do grafo, sem ligação entre eles, porque nenhum declara dependência dos outros. A coluna da direita traz a duração de cada um, entre 8 e 16 segundos. A execução inteira levou 37 segundos, valor próximo ao do *job* mais longo somado ao tempo de preparação.

A chave `needs` cria uma dependência entre *jobs*, de modo que um *job* com `needs` só começa depois que os *jobs* citados terminam com sucesso. A chave `if` em um *job* define uma condição para que ele rode. Quando a condição é falsa o *job* aparece como ignorado na página da execução, sem ocupar um *runner*. O trecho do [cenário 09](cenarios/09.md) usa as duas chaves no mesmo arquivo.

Trecho de [`.github/workflows/09-ambientes.yml`, linhas 23 a 28](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L23-L28).

```yaml
jobs:
  preparar:
    if: >-
      github.event_name == 'workflow_dispatch' ||
      (github.event.workflow_run.conclusion == 'success' && github.event.workflow_run.event == 'push')
    runs-on: ubuntu-latest
```

Trecho de [`.github/workflows/09-ambientes.yml`, linhas 153 a 156](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L153-L156).

```yaml
  producao:
    needs: [preparar, homologacao]
    runs-on: ubuntu-latest
    environment: producao
```

O *job* `preparar` só roda quando a execução foi manual ou quando o *workflow* observado terminou com sucesso a partir de um *push*. O *job* `producao` depende de `preparar` e de `homologacao`, de modo que a produção só recebe a imagem depois que a homologação a aprovou.

![Grafo da execução do workflow 09-ambientes.yml disparada por workflow_run. Os jobs preparar, homologacao e producao aparecem ligados em sequência e concluídos com sucesso em 21, 19 e 25 segundos.](assets/images/gha-tela-grafo-ambientes.png)

*Figura 5 — Jobs encadeados por needs no workflow 09 Ambientes. Fonte: captura da interface do GitHub em 11/12/2026.*

As linhas entre os blocos da figura correspondem às chaves `needs` declaradas no arquivo YAML do cenário 09. O *job* `homologacao` declara a dependência de `preparar` na linha 75 do arquivo. O *job* `producao` declara a dependência dos outros dois na linha 154, por isso o grafo desenha os três blocos em fila. O rótulo `on: workflow_run` abaixo do nome do arquivo indica o gatilho que iniciou esta execução.

A chave `needs` aparece nos cenários de 09 a 11 e 16 e no *workflow* do portal. A chave `if` em *jobs* aparece nos cenários 06 e 08 e nos cenários 09 e 21, entre outros.

## Step

*Step* é cada item da lista `steps` de um *job*, executado em ordem no mesmo *runner*. Um *step* tem uma de duas formas. A forma `run` executa comandos no *shell* do *runner*, enquanto a forma `uses` executa uma *action*. Como os *steps* de um *job* compartilham o mesmo sistema de arquivos, o código baixado por um passo fica disponível para os seguintes.

Trecho de [`.github/workflows/00-repositorio.yml`, linhas 32 a 40](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/00-repositorio.yml#L32-L40).

```yaml
  pytest:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4.2.2
      - uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065  # v5.6.0
        with:
          python-version: "3.13"
      - run: pip install -r requirements-dev.txt
      - run: pytest tests/pipelines -q
```

O primeiro passo baixa o repositório para o *runner* com a *action* `actions/checkout`. O segundo instala o Python 3.13 com a *action* `actions/setup-python`, que recebe o parâmetro `python-version` na chave `with`. Os dois últimos passos usam `run` para instalar as dependências e rodar os testes do diretório `tests/pipelines`. Um *step* pode receber a chave `name`, exibida no registro da execução, além da chave `id` usada para ler as saídas dele em passos posteriores. Todos os cenários que têm *workflow* próprio usam as duas formas de *step*, o que exclui apenas os cenários 14 e 20.

## Runner

*Runner* é a máquina que executa um *job* do GitHub Actions. O repositório usa apenas *runners* hospedados pelo GitHub, que são máquinas virtuais criadas e mantidas pelo próprio serviço. A chave `runs-on` escolhe o sistema operacional da máquina que vai receber o *job*. O valor `ubuntu-latest`, presente em todos os *jobs* do repositório, indica a versão mais recente do Ubuntu oferecida pelo serviço.

Cada *job* recebe uma máquina virtual nova, descartada ao final. Por isso um *job* não herda arquivos, ferramentas instaladas nem contêineres de outro *job*, nem de uma execução anterior. Essa característica explica por que todo *job* começa com `actions/checkout` e instala as próprias ferramentas. O trecho do [cenário 06](cenarios/06.md) baixa versões fixas das ferramentas a cada execução e confere o *hash* dos binários baixados com `curl`.

Trecho de [`.github/workflows/06-seguranca.yml`, linhas 44 a 59](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/06-seguranca.yml#L44-L59).

```yaml
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4.2.2
      - name: Instalar Semgrep, Gitleaks e OSV-Scanner nas versões fixadas
        run: |
          python3 -m venv "$RUNNER_TEMP/semgrep"
          "$RUNNER_TEMP/semgrep/bin/pip" install --quiet "semgrep==${SEMGREP_VERSION}"
          mkdir "$RUNNER_TEMP/bin"
          curl -sSfL -o "$RUNNER_TEMP/gitleaks.tar.gz" \
            "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz"
          echo "${GITLEAKS_SHA256}  $RUNNER_TEMP/gitleaks.tar.gz" | sha256sum -c -
          tar -xzf "$RUNNER_TEMP/gitleaks.tar.gz" -C "$RUNNER_TEMP/bin" gitleaks
          curl -sSfL -o "$RUNNER_TEMP/bin/osv-scanner" \
            "https://github.com/google/osv-scanner/releases/download/v${OSV_VERSION}/osv-scanner_linux_amd64"
          echo "${OSV_SHA256}  $RUNNER_TEMP/bin/osv-scanner" | sha256sum -c -
          chmod +x "$RUNNER_TEMP/bin/osv-scanner"
          echo "$RUNNER_TEMP/bin" >> "$GITHUB_PATH"
```

A variável `RUNNER_TEMP` aponta para uma pasta temporária do *runner*. A última linha grava essa pasta no arquivo indicado por `GITHUB_PATH`, o que torna as ferramentas instaladas acessíveis pelo nome nos *steps* seguintes do mesmo *job*. Os cenários de 15 a 17 também usam a chave `services`, que inicia contêineres auxiliares ao lado do *job*, como o emulador das APIs da AWS.

## Action

*Action* é um componente reaproveitável que executa uma tarefa definida e que é chamado por um *step* com `uses`. As *actions* públicas ficam no GitHub Marketplace, o catálogo de componentes mantido pelo GitHub. Um *workflow* referencia uma *action* pública pelo formato `dono/repositório@versão`. As *actions* evitam que a equipe reescreva tarefas comuns, como baixar o código, instalar uma linguagem ou publicar uma imagem.

O repositório fixa toda *action* de terceiros pelo SHA completo do *commit*, o identificador de 40 caracteres que não pode ser alterado depois de criado. Uma *tag* como `v4` pode ser movida pelo autor da *action* para outro código, enquanto o SHA aponta sempre para o mesmo conteúdo. O comentário ao lado do SHA registra a versão legível, como `# v4.2.2`.

Trecho de [`.github/workflows/lib-dotnet-ci.yml`, linhas 41 a 44](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/lib-dotnet-ci.yml#L41-L44).

```yaml
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4.2.2
      - uses: actions/setup-dotnet@0f4a354dd5547a28c70b7853dbd95d5b67886e73  # v6.1.0
        with:
          dotnet-version: ${{ inputs.dotnet-version }}
```

O teste estrutural do [cenário 05](cenarios/05.md) reprova qualquer `uses` de terceiros sem SHA, com a única exceção da referência `@v1` à *composite action* `resumo-falha`. O Dependabot, serviço de atualização de dependências do GitHub, propõe *pull requests* que atualizam o SHA e o comentário juntos.

A *composite action* é uma *action* escrita no próprio repositório, que agrupa vários *steps* em um arquivo `action.yml`. Ela serve para repetir uma sequência de passos em vários *jobs* sem copiar o código de um arquivo para outro. O repositório tem duas *composite actions* guardadas na pasta `.github/actions/`. A *action* `resumo-falha` grava no resumo da execução a etapa que falhou e o endereço da execução. A *action* `issue-unica` abre ou fecha uma *issue* do GitHub, o registro de tarefa ou de defeito do repositório.

Trecho de [`.github/actions/resumo-falha/action.yml`, linhas 1 a 13](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/actions/resumo-falha/action.yml#L1-L13).

```yaml
name: Resumo de falha
description: Grava no resumo da execução a etapa que falhou, o job e o link da execução.

inputs:
  etapa:
    description: Nome legível da etapa ou do conjunto de etapas que falhou.
    required: true

runs:
  using: composite
  steps:
    - name: Gravar o resumo da falha
      shell: bash
```

A chave `runs.using: composite` define o tipo da *action* para o GitHub Actions. Em uma *composite action*, cada passo com `run` precisa declarar a chave `shell` com o interpretador de comandos que vai executá-lo. Dentro do mesmo repositório a *action* é chamada pelo caminho local iniciado por `./`, como no [cenário 21](cenarios/21.md).

Trecho de [`.github/workflows/21-planejamento.yml`, linhas 64 a 67](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/21-planejamento.yml#L64-L67).

```yaml
      - name: Abrir, atualizar ou fechar a issue do workflow
        id: issue
        if: steps.descricao.outputs.estado != ''
        uses: ./.github/actions/issue-unica
```

As *actions* de terceiros fixadas por SHA aparecem em todos os cenários que têm *workflow* próprio. A *action* `resumo-falha` é usada pelos cenários 03 e 04 e pelos cenários 06 e 07 por meio da biblioteca do [cenário 12](cenarios/12.md), além do cenário 19. A *action* `issue-unica` pertence ao cenário 21, que leva as falhas da esteira para o *backlog* da equipe.

## Workflow reutilizável

*Workflow* reutilizável é um *workflow* com o gatilho `workflow_call`, que outro *workflow* chama no lugar de um *job*. Ele concentra em um único arquivo a esteira comum a vários sistemas, de modo que uma correção feita na biblioteca chega a todos os chamadores.

![Diagrama em três faixas. O chamador 03-api.yml, no mesmo repositório, chama lib-dotnet-ci.yml pelo caminho local e entrega as entradas em with. Um chamador de outro repositório chama a mesma biblioteca com o sufixo @v1. A biblioteca declara workflow_call, inputs, nenhum secret e o job integracao. A verificação no pull request recebe o nome ci-api / integracao.](assets/images/gha-workflow-reutilizavel.svg)

*Figura 6 — Chamador e biblioteca em um workflow reutilizável. Fonte: elaboração própria.*

A biblioteca declara as entradas em `on.workflow_call.inputs`, cada uma com descrição, tipo e valor padrão. A marca `required: true` obriga o chamador a informar a entrada.

Trecho de [`.github/workflows/lib-dotnet-ci.yml`, linhas 5 a 15](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/lib-dotnet-ci.yml#L5-L15).

```yaml
on:
  workflow_call:
    inputs:
      solucao:
        description: Caminho do arquivo de solução (.sln ou .slnx) a partir da raiz do repositório chamador.
        type: string
        required: true
      dotnet-version:
        description: Versão do SDK do .NET instalada pelo setup-dotnet.
        type: string
        default: 10.0.x
```

O chamador declara um *job* sem `runs-on` nem `steps`, apenas com `uses` apontando para a biblioteca e com as entradas na chave `with`. O passo 1 da Figura 6 corresponde a este trecho.

Trecho de [`.github/workflows/03-api.yml`, linhas 21 a 28](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/03-api.yml#L21-L28).

```yaml
jobs:
  ci-api:
    uses: ./.github/workflows/lib-dotnet-ci.yml
    with:
      solucao: apps/api/Api.slnx
      diretorio: apps/api
      cobertura-minima: 80
      incluir-cobertura: '[Api]*'
```

O caminho iniciado por `./` indica que a biblioteca está no mesmo repositório e na mesma versão do *commit* em execução. Um repositório externo usa o endereço completo, `arkhibr/devops-fluxos-c3dm/.github/workflows/lib-dotnet-ci.yml@v1`, conforme o passo 2 da figura. O sufixo `@v1` é uma *tag* móvel que o [cenário 01](cenarios/01.md) mantém apontada para a última versão `v1.x.y`, de modo que o chamador recebe correções compatíveis sem editar o próprio arquivo.

Uma biblioteca também pode declarar `secrets` em `workflow_call`. Nesse caso o chamador entrega os segredos pela chave `secrets` ou repassa todos com `secrets: inherit`. As quatro bibliotecas do repositório não declaram segredos, pois usam apenas o `GITHUB_TOKEN`, descrito adiante. O *workflow* chamado nunca recebe mais permissões que o *job* chamador, por isso o [cenário 06](cenarios/06.md) concede `security-events: write` no *job* que chama `lib-seguranca.yml`.

O passo 3 da figura mostra o nome da verificação gerada no *pull request*, que junta o *job* chamador e o *job* da biblioteca, como `ci-api / integracao`. Os chamadores locais estão nos cenários 03 e 04 e nos cenários 06 e 07. A biblioteca é descrita no cenário 12 e o chamador externo aparece no [cenário 14](cenarios/14.md).

## Contextos e expressões

Expressão é um trecho delimitado por `${{ }}` que o GitHub avalia antes de executar o passo. Contexto é um objeto com dados da execução que a expressão pode ler. As expressões permitem que o *workflow* use o evento recebido e as entradas, bem como as saídas de outros *jobs* e o resultado dos passos anteriores.

Trecho de [`.github/workflows/09-ambientes.yml`, linhas 41 a 47](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L41-L47).

```yaml
      - name: Validar a entrada e resolver o sha completo
        id: resolver
        env:
          SHA_ENTRADA: ${{ inputs.sha || github.event.workflow_run.head_sha }}
          GH_TOKEN: ${{ github.token }}
          REPOSITORIO: ${{ github.repository }}
        run: |
```

O contexto `inputs` contém as entradas do `workflow_dispatch` ou do `workflow_call`. O contexto `github` contém os dados do evento e do repositório, como `github.event.workflow_run.head_sha` e `github.repository`. O operador `||` devolve o primeiro valor não vazio, o que faz a mesma linha atender à execução manual e à execução encadeada. Os valores entram no *script* por variáveis de ambiente, porque a interpolação direta de `${{ }}` no texto do comando permitiria que uma entrada fosse interpretada como código de *shell*.

Outros contextos aparecem nos cenários com funções distintas. O contexto `needs` lê as saídas de *jobs* anteriores e o contexto `steps` lê as saídas e o resultado dos passos do mesmo *job*. O contexto `matrix` lê a combinação atual de uma matriz, enquanto `vars` lê variáveis de configuração e `secrets` lê segredos.

As funções de status controlam quando um passo roda. Por padrão um passo só roda se os anteriores tiveram sucesso, o que equivale à função `success()`. A função `failure()` roda o passo quando algum passo anterior falhou, `always()` roda em qualquer caso e `!cancelled()` roda sempre que a execução não foi cancelada.

Trecho de [`.github/workflows/lib-dotnet-ci.yml`, linhas 70 a 80](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/lib-dotnet-ci.yml#L70-L80).

```yaml
      - name: Publicar resumo no job summary
        if: ${{ !cancelled() }}
        run: |
          if [ -f code-coverage-results.md ]; then
            cat code-coverage-results.md >> "$GITHUB_STEP_SUMMARY"
          fi
      - name: Resumir a falha
        if: ${{ failure() }}
        uses: arkhibr/devops-fluxos-c3dm/.github/actions/resumo-falha@v1
        with:
          etapa: CI da solução ${{ inputs.solucao }}
```

O resumo de cobertura é publicado mesmo quando a cobertura reprova o *job*, para que o leitor entenda a falha. O resumo de falha só aparece quando algum passo falhou. O [cenário 09](cenarios/09.md) combina funções e contextos na condição `failure() && steps.promover.outcome == 'success'`, que devolve a *tag* do ambiente ao valor anterior apenas quando a promoção chegou a acontecer. Expressões aparecem em todos os cenários com *workflow*. As funções de status aparecem nas bibliotecas do cenário 12, chamadas pelos cenários 03 e 04 e pelos cenários 06 e 07. Elas também aparecem diretamente nos cenários de 09 a 11 e nos cenários de 17 a 19.

## GITHUB_TOKEN e o bloco permissions

O `GITHUB_TOKEN` é uma credencial que o GitHub cria automaticamente para cada *job* e que perde a validade quando o *job* termina. Ele autentica o *job* na API do GitHub e no registro de contêineres GHCR sem que a equipe precise cadastrar uma senha. O bloco `permissions` define o que esse *token* pode fazer. O repositório aplica o privilégio mínimo ao conceder apenas o acesso que cada *job* exige.

Trecho de [`.github/workflows/09-ambientes.yml`, linhas 15 a 18](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L15-L18).

```yaml
permissions:
  contents: read
  packages: read
  attestations: read
```

Trecho de [`.github/workflows/09-ambientes.yml`, linhas 74 a 83](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L74-L83).

```yaml
  homologacao:
    needs: preparar
    runs-on: ubuntu-latest
    environment: homologacao
    concurrency:
      group: implantacao-homologacao
      cancel-in-progress: false
    permissions:
      contents: read
      packages: write
```

O bloco no nível do *workflow* vale para todos os *jobs* que não declaram um bloco próprio. O *job* `homologacao` substitui esse bloco pelo próprio, que acrescenta `packages: write` porque ele move a *tag* da imagem no registro. Qualquer permissão não listada no bloco em vigor fica negada ao *token*. O *token* é lido pela expressão `${{ secrets.GITHUB_TOKEN }}` ou pelo atalho `${{ github.token }}`, ambos presentes no arquivo.

Todos os *workflows* do repositório declaram `permissions`, pois o teste do [cenário 05](cenarios/05.md) reprova arquivos sem o bloco. Os casos com escrita merecem leitura atenta: `packages: write` nos cenários 08 a 11, `id-token: write` e `attestations: write` nos cenários 08 e 20, `security-events: write` no cenário 06 e `issues: write` nos cenários 01 e 21.

## Segredos e variáveis

Segredo é um valor sensível guardado cifrado pelo GitHub e lido pelo contexto `secrets`, enquanto variável é um valor de configuração não sensível lido pelo contexto `vars`. Os dois tiram da esteira os valores que mudam entre repositórios ou ambientes, de modo que o YAML não contém senhas nem configurações fixas. O GitHub mascara o valor literal de um segredo no registro da execução, exibindo `***` no lugar dele.

Segredos e variáveis podem ser cadastrados no nível da organização, do repositório ou de um ambiente. O repositório tem a variável de repositório `PR_PELO_ACTIONS_BLOQUEADO`, usada pelo [cenário 01](cenarios/01.md). Ele não tem segredo de repositório, porque os valores que dependem do destino ficam nos ambientes `homologacao` e `producao` do cenário 09.

Trecho de [`.github/workflows/09-ambientes.yml`, linhas 180 a 185](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L180-L185).

```yaml
      - name: Subir a API pela tag do ambiente, com a configuração do ambiente
        env:
          APP_ENV: ${{ vars.APP_ENV }}
          APP_VERSION: ${{ needs.preparar.outputs.sha }}
          TOKEN_DEMONSTRACAO: ${{ secrets.TOKEN_DEMONSTRACAO }}
        run: docker compose -p c3dm-producao -f cenarios/09-ambientes/compose.yml up -d --wait --wait-timeout 60
```

A mesma linha `${{ vars.APP_ENV }}` entrega `homologacao` a um *job* e `producao` a outro, conforme o ambiente que cada *job* declara. O segredo chega ao processo como variável de ambiente e nenhum passo o imprime. Uma transformação do valor como a codificação em *base64* deixaria de ser mascarada no registro. As variáveis e os segredos de ambiente aparecem no cenário 09, enquanto o [cenário 17](cenarios/17.md) mostra a alternativa de guardar a configuração na AWS.

## Ambientes

Ambiente, em inglês *environment*, é um recurso do repositório que agrupa as variáveis e os segredos de um destino de implantação junto com as regras de proteção dele. Um *job* que declara `environment` só recebe os valores daquele ambiente depois que as regras de proteção são cumpridas. O GitHub também registra cada implantação no histórico do repositório, que o cenário 13 consulta para calcular as métricas de entrega.

![Diagrama em três faixas. Na primeira, o repositório guarda a variável PR_PELO_ACTIONS_BLOQUEADO e os ambientes homologacao e producao guardam vars.APP_ENV, secrets.TOKEN_DEMONSTRACAO e a regra de implantar só a partir de main. Na segunda, as regras do ambiente producao são conferidas antes do job, o GitHub Actions cria o GITHUB_TOKEN com as permissões do bloco permissions e o job producao recebe os valores. Na terceira, o segredo aparece como três asteriscos no log e o token expira no fim do job.](assets/images/gha-segredos-ambientes.svg)

*Figura 7 — Caminho de variáveis, segredos e GITHUB_TOKEN até o job. Fonte: elaboração própria.*

O passo 1 da figura mostra que o ambiente `producao` impõe as próprias regras antes de o *job* começar. O passo 2 entrega ao *job* as variáveis e os segredos do ambiente. O passo 3 representa o `GITHUB_TOKEN`, criado à parte com as permissões do bloco `permissions`. O passo 4 indica o que aparece no registro da execução.

As regras de proteção disponíveis incluem a lista de ramos autorizados a implantar, os revisores obrigatórios que aprovam a execução e um tempo de espera antes de o *job* começar. O repositório configura apenas a regra de ramos, conforme o *script* do cenário 09.

Trecho de [`cenarios/09-ambientes/configurar-ambientes.sh`, linhas 14 a 28](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/09-ambientes/configurar-ambientes.sh#L14-L28).

```bash
for ambiente in homologacao producao; do
  echo "Configurando o ambiente ${ambiente}"
  # Sem revisores obrigatórios: a promoção para produção depende só do job anterior.
  # Política de ramos personalizada: só ramos com política cadastrada podem implantar.
  printf '%s' '{"deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}' \
    | gh api --method PUT "repos/${repositorio}/environments/${ambiente}" --input - --silent
  existentes="$(gh api "repos/${repositorio}/environments/${ambiente}/deployment-branch-policies" --jq '.branch_policies[].name')"
  if ! grep -qx 'main' <<<"$existentes"; then
    gh api --method POST "repos/${repositorio}/environments/${ambiente}/deployment-branch-policies" \
      -f name=main -f type=branch --silent
  fi
  gh variable set APP_ENV --env "$ambiente" --repo "$repositorio" --body "$ambiente"
  # O valor segue por entrada padrão para não aparecer na lista de processos nem no terminal.
  openssl rand -hex 20 | gh secret set TOKEN_DEMONSTRACAO --env "$ambiente" --repo "$repositorio"
done
```

A ausência de revisores mantém a demonstração executável sem intervenção humana. Em um sistema real recomenda-se cadastrar revisores obrigatórios no ambiente de produção. Com essa regra a execução para antes do *job* `producao` e aguarda que uma das pessoas autorizadas aprove a implantação na página da execução. Os ambientes aparecem nos cenários de 09 a 11, enquanto o *workflow* do portal usa o ambiente `github-pages` criado pelo GitHub Pages.

## Saídas entre jobs e artefatos

Saída, ou *output*, é um valor de texto que um passo ou um *job* expõe para ser lido adiante. Como cada *job* roda em uma máquina própria, as saídas são o meio de passar dados curtos entre eles. Exemplos de dado curto são o identificador de um *commit* e o *digest* de uma imagem, a impressão digital que identifica o conteúdo exato.

Um passo grava a saída no arquivo indicado por `GITHUB_OUTPUT` e o *job* a publica na chave `outputs`. O *job* seguinte lê esse valor pelo contexto `needs`, como mostram os dois trechos do cenário 09.

Trecho de [`.github/workflows/09-ambientes.yml`, linhas 29 a 32](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L29-L32).

```yaml
    outputs:
      sha: ${{ steps.resolver.outputs.sha }}
      sha7: ${{ steps.resolver.outputs.sha7 }}
      digest: ${{ steps.imagem.outputs.digest }}
```

Trecho de [`.github/workflows/09-ambientes.yml`, linhas 84 a 89](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L84-L89).

```yaml
    outputs:
      digest: ${{ env.DIGEST }}
    env:
      TAG_AMBIENTE: homologacao
      SHA7: ${{ needs.preparar.outputs.sha7 }}
      DIGEST: ${{ needs.preparar.outputs.digest }}
```

O *job* `preparar` expõe o *sha* e o *digest* calculados pelos passos `resolver` e `imagem`. O *job* `homologacao` lê esses valores em `needs.preparar.outputs` e publica o *digest* aprovado, que o *job* `producao` consome em seguida. As saídas entre *jobs* aparecem nos cenários de 09 a 11, que tratam de ambientes e de estratégias de implantação.

Artefato é um arquivo ou conjunto de arquivos que a execução guarda no GitHub para *download* posterior ou para uso por outro *job*. Ele serve para conteúdo maior que um texto curto, como relatórios e pacotes compilados. A *action* `actions/upload-artifact` publica o artefato e a *action* `actions/download-artifact` o recupera em outro *job* do GitHub Actions.

Trecho de [`.github/workflows/13-metricas.yml`, linhas 31 a 36](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/13-metricas.yml#L31-L36).

```yaml
      - name: Publicar o relatório como artefato
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9  # v7.0.2
        with:
          name: metricas
          path: metricas.md
          if-no-files-found: error
```

O relatório `metricas.md` fica disponível para *download* na seção *Artifacts* da página da execução. O parâmetro `if-no-files-found: error` faz o passo falhar quando o arquivo não foi gerado, o que impede uma execução bem-sucedida sem relatório. Os artefatos aparecem nos cenários 04 e 13 e nos cenários 16 e 19.

## Matriz

Matriz é a declaração `strategy.matrix`, que gera várias cópias de um *job* a partir de uma lista de valores, uma cópia para cada combinação. Ela evita repetir o mesmo *job* para componentes ou ambientes que diferem apenas em um parâmetro. As cópias rodam em paralelo e a opção `fail-fast: false` impede que a falha de uma delas cancele as demais.

Trecho de [`.github/workflows/17-configuracao-segredos.yml`, linhas 33 a 40](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/17-configuracao-segredos.yml#L33-L40).

```yaml
  ambiente:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        ambiente: [homologacao, producao]
    env:
      AMBIENTE: ${{ matrix.ambiente }}
```

O *job* `ambiente` roda duas vezes, uma com `matrix.ambiente` igual a `homologacao` e outra igual a `producao`. O [cenário 08](cenarios/08.md) usa o mesmo recurso com `componente: [api, web]` para construir as duas imagens. A biblioteca `lib-seguranca.yml` monta a matriz de linguagens do CodeQL a partir de uma entrada convertida pela função `fromJSON`.

![Página da execução 48 do workflow 08 Artefato único disparada por pull request. A lista de jobs mostra validar-imagem com os valores api e web concluídos com sucesso. Os jobs publicar e promover aparecem marcados como ignorados. O grafo agrupa as cópias em blocos com o título Matrix.](assets/images/gha-tela-matriz.png)

*Figura 8 — Jobs de matriz e jobs ignorados no workflow 08 Artefato único. Fonte: captura da interface do GitHub em 11/12/2026.*

A figura mostra o *job* `validar-imagem` desdobrado em `validar-imagem (api)` e `validar-imagem (web)`, um para cada valor de `componente`. O grafo reúne as cópias no bloco `Matrix: validar-imagem` com a contagem de *jobs* concluídos. Os *jobs* `publicar` e `promover` aparecem com o ícone de ignorado porque as condições `if` exigem os eventos `push` e `workflow_dispatch`, ausentes nesta execução disparada por *pull request*. A matriz aparece nos cenários 06, 08 e 17.

## Concorrência

Concorrência é a regra declarada na chave `concurrency` que impede duas execuções do mesmo grupo de rodarem ao mesmo tempo. O grupo é um nome livre, que pode incluir expressões. Em cada grupo o GitHub mantém no máximo uma execução em andamento e uma pendente.

A opção `cancel-in-progress: true` cancela a execução em andamento quando chega uma nova, o que economiza tempo em verificações de *pull request* que ficaram obsoletas com um novo *push*. A opção `false` faz a nova execução esperar, comportamento exigido em implantações, que não podem ser interrompidas no meio.

Trecho de [`.github/workflows/06-seguranca.yml`, linhas 11 a 13](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/06-seguranca.yml#L11-L13).

```yaml
concurrency:
  group: 06-seguranca-${{ github.ref }}
  cancel-in-progress: true
```

O grupo inclui `github.ref`, a referência do ramo ou do *pull request*. Assim cada *pull request* tem uma fila própria e um novo *push* cancela apenas a análise anterior do mesmo *pull request*. No [cenário 09](cenarios/09.md) o *job* `homologacao` usa o grupo `implantacao-homologacao` com `cancel-in-progress: false`, conforme o trecho da seção sobre o `GITHUB_TOKEN`. A promoção manual do cenário 08 usa o mesmo nome de grupo, o que impede que as duas esteiras movam a *tag* do ambiente ao mesmo tempo. A concorrência aparece no cenário 01, nos cenários de 06 a 11 e nos cenários 19 e 21, além do *workflow* do portal.

## Job summary

*Job summary* é o resumo da execução, um texto em Markdown que os passos gravam no arquivo indicado pela variável `GITHUB_STEP_SUMMARY` e que o GitHub exibe na página da execução. Ele apresenta o resultado de forma legível, sem que a pessoa precise abrir o registro completo de cada passo.

Trecho de [`.github/workflows/21-planejamento.yml`, linhas 76 a 89](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/21-planejamento.yml#L76-L89).

```yaml
      - name: Registrar no resumo da execução
        if: steps.descricao.outputs.estado != ''
        env:
          WORKFLOW: ${{ github.event.workflow_run.name }}
          ACAO: ${{ steps.issue.outputs.acao }}
          NUMERO: ${{ steps.issue.outputs.numero }}
        run: |
          {
            echo "### Backlog da esteira"
            echo
            echo "- Workflow monitorado: ${WORKFLOW}"
            echo "- Ação sobre a issue falha-esteira: ${ACAO}"
            echo "- Issue aberta: ${NUMERO:-nenhuma}"
          } >> "$GITHUB_STEP_SUMMARY"
```

O operador `>>` acrescenta o texto ao arquivo, por isso vários passos do mesmo *job* podem contribuir para o resumo. A página pública da execução não exibe o resumo a visitantes sem conta no GitHub, por isso a leitura do resumo exige uma sessão autenticada. O resumo é usado nos cenários 01 e 03 e nos cenários 12, 15, 18 e 21. Ele também aparece nos cenários 03 e 04 e nos cenários 06 e 07 quando algum passo falha, por meio da *action* `resumo-falha`.

## Verificações obrigatórias

Verificação, ou *status check*, é o resultado de um *job* publicado no *commit* e exibido no *pull request*. A verificação obrigatória é aquela que uma regra do ramo exige antes da integração, de modo que o botão de integração fica bloqueado até que ela passe. O nome de cada verificação é o nome do *job*, ou o nome composto do *job* chamador e do *job* da biblioteca no caso de um *workflow* reutilizável.

O [cenário 02](cenarios/02.md) declara as verificações obrigatórias no *ruleset* do ramo `main`, versionado em JSON.

Trecho de [`cenarios/02-estrategia-branches/ruleset-main.json`, linhas 32 a 43](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/02-estrategia-branches/ruleset-main.json#L32-L43).

```json
    {
      "type": "required_status_checks",
      "parameters": {
        "strict_required_status_checks_policy": false,
        "required_status_checks": [
          { "context": "pytest" },
          { "context": "actionlint" },
          { "context": "build" },
          { "context": "titulo" }
        ]
      }
    }
```

Os *jobs* `pytest` e `actionlint` pertencem ao arquivo `00-repositorio.yml`, enquanto o *job* `build` pertence ao `portal.yml` e o *job* `titulo` pertence ao `01-titulo-pr.yml`. Renomear um desses *jobs* sem atualizar o *ruleset* deixa todo *pull request* à espera de uma verificação que nunca roda. O teste `test_status_checks_existem` do cenário 02 compara os nomes do *ruleset* com os *jobs* existentes e impede essa divergência.

![Aba Checks do pull request 55 já integrado, com o ícone de sucesso no topo. A lista mostra os workflows executados pelo evento pull_request, entre eles 00 Repositório e Portal.](assets/images/gha-tela-verificacoes-pr.png)

*Figura 9 — Verificações executadas em um pull request integrado. Fonte: captura da interface do GitHub em 11/12/2026.*

A aba *Checks* da figura agrupa as verificações pelo *workflow* que as produziu, cada uma com o rótulo `on: pull_request`. Os *workflows* `00 Repositório`, `Portal` e `01 Título do pull request` contêm as quatro verificações obrigatórias. Os demais produzem verificações informativas, que também precisaram passar para que o ícone do topo ficasse verde. Os *workflows* dos cenários 09 e 13 não aparecem na lista porque não declaram o gatilho `pull_request`.

## Tabela de referência

| Conceito | Onde aparece no repositório | Cenários |
| --- | --- | --- |
| Evento e gatilho | Chave `on` de todos os arquivos em `.github/workflows/` | Todos com *workflow* |
| Filtros `paths` e `branches` | `03-api.yml`, `08-artefato.yml`, `17-configuracao-segredos.yml` | 02 a 19 |
| `workflow_dispatch` | `08-artefato.yml`, `09-ambientes.yml`, `13-metricas.yml` | 01, 08, 09, 10, 11, 13, 15, 16, 17, 18 |
| `schedule` | `13-metricas.yml` | 13 |
| `workflow_run` | `09-ambientes.yml`, `21-planejamento.yml` | 09, 21 |
| *Workflow* | Pasta `.github/workflows/` | Todos, exceto 14 e 20 |
| *Job*, `needs` e `if` | `09-ambientes.yml`, `10-blue-green.yml`, `11-canario.yml` | 06, 08, 09, 10, 11, 16, 21 |
| *Step* com `run` e `uses` | Lista `steps` de todos os *jobs* | Todos com *workflow* |
| *Runner* | `runs-on: ubuntu-latest` em todos os *jobs* | Todos com *workflow* |
| *Action* fixada por SHA | Todo `uses:` de terceiros | Todos com *workflow*, verificado no 05 |
| *Composite action* | `.github/actions/resumo-falha/` e `.github/actions/issue-unica/` | 03, 04, 06, 07, 12, 19, 21 |
| *Workflow* reutilizável | Arquivos `lib-*.yml` | 03, 04, 06, 07, 12, 14 |
| Contextos e expressões | `09-ambientes.yml`, `lib-dotnet-ci.yml` | Todos com *workflow* |
| `GITHUB_TOKEN` e `permissions` | Bloco `permissions` de todos os arquivos | Todos com *workflow*, verificado no 05 |
| Segredos e variáveis | `09-ambientes.yml`, `01-release.yml` | 01, 09 |
| Ambientes | `09-ambientes.yml`, `10-blue-green.yml`, `11-canario.yml`, `portal.yml` | 09, 10, 11 |
| Saídas entre *jobs* | `outputs` em `09-ambientes.yml`, `10-blue-green.yml`, `11-canario.yml` | 09, 10, 11 |
| Artefatos | `13-metricas.yml`, `16-front-end-s3.yml`, `19-integracao.yml`, `lib-web-ci.yml` | 04, 13, 16, 19 |
| Matriz | `08-artefato.yml`, `17-configuracao-segredos.yml`, `lib-seguranca.yml` | 06, 08, 17 |
| Concorrência | `06-seguranca.yml`, `09-ambientes.yml`, `21-planejamento.yml` | 01, 06, 07, 08, 09, 10, 11, 19, 21 |
| *Job summary* | `lib-dotnet-ci.yml`, `21-planejamento.yml`, `resumo-falha/action.yml` | 01, 03, 12, 15, 18, 21 |
| Verificações obrigatórias | `cenarios/02-estrategia-branches/ruleset-main.json` | 02 |

## Fontes

A documentação oficial do GitHub Actions é a fonte dos conceitos desta página, nos endereços a seguir.

- Visão geral e componentes do GitHub Actions: https://docs.github.com/actions/get-started/understand-github-actions
- Eventos que disparam *workflows*: https://docs.github.com/actions/reference/workflows-and-actions/events-that-trigger-workflows
- Sintaxe de *workflow*: https://docs.github.com/actions/reference/workflows-and-actions/workflow-syntax
- *Runners* hospedados pelo GitHub: https://docs.github.com/actions/concepts/runners/github-hosted-runners
- *Workflows* reutilizáveis: https://docs.github.com/actions/sharing-automations/reusing-workflows
- *Composite actions*: https://docs.github.com/actions/sharing-automations/creating-actions/creating-a-composite-action
- Contextos: https://docs.github.com/actions/reference/workflows-and-actions/contexts
- Expressões e funções de status: https://docs.github.com/actions/reference/workflows-and-actions/expressions
- `GITHUB_TOKEN` e permissões: https://docs.github.com/actions/security-for-github-actions/security-guides/automatic-token-authentication
- Segredos: https://docs.github.com/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions
- Variáveis: https://docs.github.com/actions/writing-workflows/choosing-what-your-workflow-does/store-information-in-variables
- Ambientes de implantação: https://docs.github.com/actions/managing-workflow-runs-and-deployments/managing-deployments/managing-environments-for-deployment
- Artefatos: https://docs.github.com/actions/writing-workflows/choosing-what-your-workflow-does/storing-and-sharing-data-from-a-workflow
- Matriz: https://docs.github.com/actions/writing-workflows/choosing-what-your-workflow-does/running-variations-of-jobs-in-a-workflow
- Concorrência: https://docs.github.com/actions/writing-workflows/choosing-what-your-workflow-does/control-the-concurrency-of-workflows-and-jobs
- *Job summary* e comandos de *workflow*: https://docs.github.com/actions/reference/workflows-and-actions/workflow-commands
- Verificações de *status*: https://docs.github.com/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/about-status-checks
