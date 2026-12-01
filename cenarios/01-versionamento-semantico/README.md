# Mensagens de commit convencionais e versionamento semântico automático

## Problema que a prática resolve

Um *commit* é o registro de uma alteração no histórico do repositório. Sem regra para as mensagens, o histórico mistura correções, novidades e ajustes internos sob textos livres como "atualiza arquivos". Ninguém consegue dizer, a partir desse histórico, se a última alteração exige cuidado dos consumidores ao atualizar. A numeração das versões depende da memória de uma pessoa. O registro de mudanças entregue ao usuário é escrito à mão e tende a ficar desatualizado.

Duas convenções resolvem essa dependência. A primeira delas é o *Conventional Commits*, uma especificação em que toda mensagem começa por um tipo seguido de dois-pontos e de uma descrição curta. O tipo `feat` indica nova funcionalidade e o tipo `fix` indica correção, como no exemplo deste repositório `feat(api): aplicação mínima com versão por ambiente e cabeçalhos de segurança`. A segunda convenção é o versionamento semântico, abreviado como *SemVer*, em que a versão tem a forma `MAJOR.MINOR.PATCH` e cada número sobe conforme o tipo da mudança. A tabela a seguir relaciona o tipo da mensagem ao número que sobe. Como essa relação é determinística, uma ferramenta consegue calcular a versão sem decisão humana.

A tabela mostra a relação entre o tipo da mensagem e o efeito sobre a versão.

| Mensagem | Efeito sobre a versão |
| --- | --- |
| `fix(web): corrige a leitura da versão da API` | Sobe o `PATCH`, por exemplo de 1.2.3 para 1.2.4 |
| `feat(api): expõe a versão por ambiente` | Sobe o `MINOR`, por exemplo de 1.2.3 para 1.3.0 |
| `feat(api)!: remove o campo antigo da resposta` | Sobe o `MAJOR`, por exemplo de 1.2.3 para 2.0.0 |
| `docs`, `chore`, `ci`, `test` e `refactor` | Não alteram a versão, mas aparecem no histórico |

O ponto de exclamação depois do tipo, ou um rodapé `BREAKING CHANGE:` no corpo da mensagem, marca a quebra de compatibilidade.

## Workflow do cenário

O cenário usa três *workflows*, que são arquivos YAML em `.github/workflows/` executados pelo GitHub Actions para reagir a eventos do repositório. Um *pull request* é a proposta de integrar uma alteração ao ramo principal. O diagrama a seguir mostra a sequência entre a pessoa desenvolvedora, o *pull request* e cada um dos três *workflows*, desde a abertura do *pull request* até a movimentação da *tag* móvel.

```mermaid
sequenceDiagram
    autonumber
    actor D as Pessoa<br/>desenvolvedora
    participant PR as Pull request
    participant T as 01-titulo-pr
    participant M as Ramo main
    participant R as 01-release
    participant G as 01-tag-principal
    rect rgb(232, 241, 251)
    Note over D,T: Fase pull request
    D->>PR: abre com título feat ou fix
    PR->>T: dispara a validação
    T-->>PR: aprova o título
    D->>M: integra com squash
    end
    rect rgb(255, 246, 224)
    Note over M,R: Fase main
    M->>R: push dispara o job
    R->>PR: abre ou atualiza o PR de release
    end
    rect rgb(230, 244, 234)
    Note over D,G: Fase release
    D->>PR: integra o PR de release
    R->>M: cria a tag vX.Y.Z e a release
    R->>G: gh workflow run
    G->>M: move a tag vX
    end
```

### Validação do título do pull request

O primeiro *workflow* é o `01-titulo-pr.yml`, que valida o título de cada *pull request* com a ação `amannn/action-semantic-pull-request`. A validação recai sobre o título porque a integração com a opção *squash* reúne todos os *commits* em um só. Isso vale somente quando o repositório está configurado para usar o título do *pull request* como mensagem desse *commit*, pré-requisito descrito na seção sobre execução. O trecho a seguir mostra o gatilho, a permissão mínima e a lista de tipos aceitos.

Arquivo completo: [`.github/workflows/01-titulo-pr.yml`, linhas 4 a 28](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/01-titulo-pr.yml#L4-L28).

```yaml
# Sem filtro de paths: o título vale para todo pull request.
on:
  pull_request:
    types: [opened, edited, synchronize, reopened]

permissions:
  pull-requests: read

jobs:
  titulo:
    runs-on: ubuntu-latest
    steps:
      - name: Validar o título pelo padrão Conventional Commits
        uses: amannn/action-semantic-pull-request@c5e23b7e584519ee15caa684cf60d056aa9f035f  # v6.1.3
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        with:
          types: |
            feat
            fix
            docs
            chore
            ci
            test
            refactor
```

O gatilho `pull_request` com o tipo `edited` revalida o título sempre que ele é editado, o que permite corrigir uma reprovação sem enviar novo *commit*. A permissão `pull-requests: read` basta para a ação ler o título. A chave `types` é a lista fechada dos sete tipos aceitos, de modo que qualquer outro tipo reprova a verificação. O nome do job, `titulo`, é o contexto exigido pelo *ruleset* do cenário 02.

### Cálculo da versão e release

O segundo é o `01-release.yml`, que roda a cada *push* no ramo `main` e executa a ferramenta `release-please`. *Push* é o envio de *commits* ao repositório remoto. A ferramenta lê as mensagens desde a última versão, calcula a próxima e mantém aberto um *pull request* de *release* que atualiza o arquivo `version.txt` e o `CHANGELOG.md`. Quando esse *pull request* é integrado, ela cria a *tag* `vX.Y.Z` e a *release* correspondente. O trecho mostra o passo principal e o passo que aciona a *tag* móvel. O tratamento da falha, nas linhas 31 a 44, aparece no diagrama seguinte, e os passos que tornam visível a *release* pendente, nas linhas 45 a 58, são explicados na próxima seção.

Arquivo completo: [`.github/workflows/01-release.yml`, linhas 4 a 66](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/01-release.yml#L4-L66).

```yaml
on:
  push:
    branches: [main]
# ...
jobs:
  release-please:
    runs-on: ubuntu-latest
    steps:
      - name: Calcular a versão e manter o pull request de release
        id: release
        # A política da organização pode impedir o Actions de abrir pull requests.
        # O passo seguinte decide se a falha é essa limitação conhecida ou um erro real.
        continue-on-error: true
        uses: googleapis/release-please-action@5c625bfb5d1ff62eadeeb3772007f7f66fdcf071  # v4.4.1
        with:
          config-file: release-please-config.json
          manifest-file: .release-please-manifest.json
      # ...
      # Releases criadas com o GITHUB_TOKEN não disparam o evento release.published
      # em outros workflows. Por isso a atualização da tag móvel é acionada aqui.
      - name: Acionar a atualização da tag de versão maior
        if: steps.release.outputs.release_created == 'true'
        env:
          GH_TOKEN: ${{ github.token }}
          TAG: ${{ steps.release.outputs.tag_name }}
        run: gh workflow run 01-tag-principal.yml --repo "$GITHUB_REPOSITORY" --ref "$TAG"
```

A chave `continue-on-error: true` do passo `release` impede que a falha conhecida da política da organização derrube o job de imediato. O passo seguinte, omitido do trecho, testa `steps.release.outcome` e decide entre aviso e erro conforme a variável `PR_PELO_ACTIONS_BLOQUEADO`. A condição `steps.release.outputs.release_created == 'true'` faz o último passo rodar somente quando uma *release* foi de fato criada. O comando `gh workflow run` usa a *tag* recém-criada como referência da execução. O grupo de `concurrency` serializa as execuções para que dois *pushes* seguidos não disputem o mesmo *pull request* de *release*.

```mermaid
flowchart TB
    A["Push no ramo main"]:::gatilho
    subgraph job["Job release-please"]
        B["Passo release-please<br/>continue-on-error"]:::etapa
        C{"outcome<br/>é failure?"}:::verificacao
        E{"PR_PELO_ACTIONS_BLOQUEADO<br/>é true?"}:::verificacao
        D{"release<br/>criada?"}:::verificacao
        H["gh workflow run<br/>01-tag-principal.yml"]:::etapa
        I["Termina sem<br/>nova release"]:::etapa
    end
    F["Aviso e job com sucesso"]:::sucesso
    G["Erro e exit 1"]:::falha
    J[("Tag móvel vX<br/>atualizada")]:::artefato
    A --> B --> C
    C -- "sim" --> E
    C -- "não" --> D
    E -- "sim" --> F
    E -- "não" --> G
    D -- "sim" --> H --> J
    D -- "não" --> I

    classDef gatilho fill:#E8F1FB,stroke:#1F5FA8,color:#0B2545
    classDef etapa fill:#FFFFFF,stroke:#5B6B7F,color:#1B2733
    classDef verificacao fill:#FFF6E0,stroke:#B7791F,color:#5A3A00
    classDef sucesso fill:#E6F4EA,stroke:#2E7D32,color:#123B17
    classDef falha fill:#FDECEA,stroke:#C62828,color:#5B1111
    classDef artefato fill:#F3E8FD,stroke:#6A3FB5,color:#2D1457
```

A ferramenta recebe a configuração de dois arquivos. O primeiro declara um único pacote na raiz do repositório, com o tipo `simple` e o caminho do registro de mudanças. O segundo é o manifesto, que guarda a última versão publicada como ponto de partida do cálculo.

Arquivo completo: [`release-please-config.json`, linhas 1 a 10](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/release-please-config.json#L1-L10).

```json
{
  "$schema": "https://raw.githubusercontent.com/googleapis/release-please/main/schemas/config.json",
  "include-v-in-tag": true,
  "packages": {
    ".": {
      "release-type": "simple",
      "changelog-path": "CHANGELOG.md"
    }
  }
}
```

Arquivo completo: [`.release-please-manifest.json`, linhas 1 a 3](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.release-please-manifest.json#L1-L3).

```json
{
  ".": "1.1.0"
}
```

A chave `include-v-in-tag` produz *tags* no formato `v1.0.1`, enquanto a chave `"."` do pacote indica que a versão vale para o repositório inteiro. O valor `1.1.0` do manifesto é a versão a partir da qual os próximos *commits* são contados pelo `release-please`. O manifesto, o `version.txt` e a primeira entrada do `CHANGELOG.md` registram sempre a mesma versão, e o teste `test_versao_coerente_entre_version_txt_manifesto_e_changelog` reprova a esteira quando eles divergem.

### Tag móvel da versão maior

O terceiro é o `01-tag-principal.yml`, que mantém uma *tag* móvel com apenas o número maior da versão, como `v1`. Os cenários seguintes referenciam os *workflows* reutilizáveis deste repositório por `@v1`, de modo que os consumidores recebem as correções sem alterar a referência. Releases criadas com o `GITHUB_TOKEN` não disparam o evento `release` em outros *workflows*. Por isso o `01-release.yml` executa `gh workflow run 01-tag-principal.yml` logo depois de criar cada *release*, usando a *tag* recém-criada como referência da execução.

Arquivo completo: [`.github/workflows/01-tag-principal.yml`, linhas 7 a 25](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/01-tag-principal.yml#L7-L25).

```yaml
on:
  release:
    types: [published]
  workflow_dispatch:

permissions:
  contents: write

jobs:
  tag-principal:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4.2.2
      - name: Mover a tag da versão maior para esta release
        run: |
          [[ $GITHUB_REF_NAME =~ ^v[0-9]+\. ]] || { echo "A referência $GITHUB_REF_NAME não é uma tag de versão"; exit 1; }
          principal="${GITHUB_REF_NAME%%.*}"
          git tag -f "$principal"
          git push -f origin "refs/tags/$principal"
```

O gatilho `workflow_dispatch` é o caminho usado pelo `01-release.yml` para acionar o *workflow*, enquanto o gatilho `release` cobre as *releases* publicadas manualmente, como a `v1.0.0` deste repositório. A expressão regular `^v[0-9]+\.` recusa qualquer referência que não seja uma *tag* de versão. A expansão `${GITHUB_REF_NAME%%.*}` remove tudo a partir do primeiro ponto, de modo que `v1.2.3` resulta em `v1`. Os dois comandos `git` reposicionam a *tag* no *commit* da *release* com `-f` e `push -f`, razão pela qual o *ruleset* do cenário 02 não contém regras de *tag*.

### Release pendente quando o pull request é bloqueado

Quando a organização impede o GitHub Actions de abrir *pull requests*, o `release-please` calcula a versão mas não consegue propô-la. Sem outro sinal, o `01-release.yml` terminaria com sucesso e um aviso que ninguém lê, e a versão ficaria esperando sem que a equipe soubesse. Por isso, com `PR_PELO_ACTIONS_BLOQUEADO=true`, dois passos adicionais tornam a pendência visível. O primeiro obtém o histórico completo com `fetch-depth: 0`. O segundo executa o script `release_pendente.py`, que lê os *commits* desde a última *tag* `vX.Y.Z`, sugere a próxima versão pela mesma tabela de tipos do início desta página e escreve no resumo da execução a versão sugerida, os *commits* que geram versão e os comandos de publicação manual.

O script também mantém uma única *issue* com o rótulo `release-pendente`. A decisão é tomada pelo estado, e não pelo evento: a cada execução ele compara o que deveria existir com o que existe e converge. A convergência não é implementada no script: ele importa o módulo da *composite action* `issue-unica`, a mesma que o [cenário 21](../../docs/cenarios/21.md) usa para abrir uma *issue* quando a esteira falha. A tabela a seguir resume as situações.

| Commits que geram versão desde a última tag | Issues abertas com o rótulo | Ação |
| --- | --- | --- |
| Nenhum | Nenhuma | Nada a fazer |
| Nenhum | Uma ou mais | Fecha todas |
| Algum | Nenhuma | Cria a *issue* |
| Algum | Uma ou mais | Atualiza a mais antiga e fecha as demais como duplicadas |

Arquivo completo: [`.github/workflows/01-release.yml`, linhas 45 a 58](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/01-release.yml#L45-L58).

```yaml
      - name: Obter o histórico para calcular a release pendente
        if: steps.release.outcome == 'failure' && vars.PR_PELO_ACTIONS_BLOQUEADO == 'true'
        uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4.2.2
        with:
          fetch-depth: 0
      - name: Tornar visível a release pendente
        if: steps.release.outcome == 'failure' && vars.PR_PELO_ACTIONS_BLOQUEADO == 'true'
        env:
          GH_TOKEN: ${{ github.token }}
          GH_REPO: ${{ github.repository }}
        run: python3 cenarios/01-versionamento-semantico/release_pendente.py conciliar
```

Os dois passos rodam somente com a falha conhecida. Um erro ao falar com a API do GitHub reprova o job, porque nesse caso a pendência deixaria de estar visível. A versão sugerida é uma estimativa calculada pelos tipos das mensagens, e por isso a *issue* pede conferência antes da publicação. Os comandos de publicação vêm da função `comandos_publicacao` do script, que é a única fonte desse texto.

A *issue* é fechada pelo job `release-pendente` do `01-tag-principal.yml`. Esse *workflow* roda nos dois caminhos de publicação: acionado pelo `01-release.yml` depois de uma *release* automática e pelo evento `release` quando alguém publica com `gh release create`. O job usa o mesmo grupo de `concurrency` do `01-release.yml`, de modo que uma publicação e um *push* simultâneos não disputam a mesma *issue*.

Arquivo completo: [`.github/workflows/01-tag-principal.yml`, linhas 27 a 45](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/01-tag-principal.yml#L27-L45).

```yaml
  release-pendente:
    if: startsWith(github.ref, 'refs/tags/v')
    runs-on: ubuntu-latest
    permissions:
      contents: read
      issues: write
    concurrency:
      group: release-please
      cancel-in-progress: false
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4.2.2
      - name: Fechar a issue de release pendente
        env:
          GH_TOKEN: ${{ github.token }}
          GH_REPO: ${{ github.repository }}
        run: python3 cenarios/01-versionamento-semantico/release_pendente.py publicada --tag "$GITHUB_REF_NAME"
```

A permissão `issues: write` fica só neste job, e o job `tag-principal` continua apenas com `contents: write`.

### Arquivos do cenário

| Arquivo | Papel |
| --- | --- |
| [`.github/workflows/01-titulo-pr.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/01-titulo-pr.yml) | Valida o título do *pull request* pelo padrão *Conventional Commits*. |
| [`.github/workflows/01-release.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/01-release.yml) | Calcula a versão e mantém o *pull request* de *release*. |
| [`.github/workflows/01-tag-principal.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/01-tag-principal.yml) | Move a *tag* móvel da versão maior e fecha a *issue* `release-pendente`. |
| [`release-please-config.json`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/release-please-config.json) | Declara o pacote e o tipo de *release*. |
| [`.release-please-manifest.json`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.release-please-manifest.json) | Registra a última versão publicada. |
| [`cenarios/01-versionamento-semantico/release_pendente.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/01-versionamento-semantico/release_pendente.py) | Mantém a *issue* `release-pendente` e o resumo da execução quando o *pull request* de *release* é bloqueado. |
| [`version.txt`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/version.txt) | Arquivo de versão atualizado pelo `release-please`. |
| [`CHANGELOG.md`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/CHANGELOG.md) | Registro de mudanças de cada versão publicada. |
| [`.github/actions/issue-unica/issue_unica.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/actions/issue-unica/issue_unica.py) | Mantém no máximo uma *issue* aberta por rótulo, compartilhado com o cenário 21. |
| [`tests/pipelines/test_01_versionamento.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/tests/pipelines/test_01_versionamento.py) | Testes estruturais dos três *workflows* e do cálculo da *release* pendente. |

## Como executar

1. Abra um *pull request* com um título fora do padrão, como `atualiza arquivos`. A verificação `01 Título do pull request` reprova e informa os tipos aceitos.
2. Edite o título para `fix: corrige a mensagem de erro` e confirme que a verificação passa.
3. Integre o *pull request* com *squash*. Em seguida abra a aba *Pull requests* e localize o *pull request* de título `chore(main): release 1.0.0`, mantido pelo `release-please`.
4. Integre esse *pull request*. Confira em *Releases* a versão `v1.0.0`. Confira também em *Tags* a *tag* móvel `v1`, que passa a apontar para o mesmo *commit*. Nas *releases* seguintes um `fix` produz `v1.0.1` e um `feat` produz `v1.1.0`. Uma mudança com `!` produz `v2.0.0`, caso em que a *tag* móvel passa a ser `v2`.

O primeiro pré-requisito da prática é que o repositório use o título do *pull request* como mensagem do *commit* de *squash*, com as opções de *merge commit* e de *rebase* desativadas. Neste repositório isso foi configurado pela API do GitHub com `squash_merge_commit_title=PR_TITLE` e `squash_merge_commit_message=PR_BODY`.

A versão `v1.0.0` deste repositório foi publicada manualmente, porque a organização bloqueia que o GitHub Actions abra *pull requests*. Como o `release-please` não conseguia abrir o *pull request* de *release*, a *release* foi criada com `gh release create v1.0.0` e o *workflow* `01-tag-principal.yml` moveu em seguida a *tag* móvel `v1` para o mesmo *commit*. O manifesto `.release-please-manifest.json` registra a última versão publicada, hoje `1.1.0`, e o `CHANGELOG.md` traz as entradas `v1.0.0`, `v1.0.1` e `v1.1.0` no formato do `release-please`. A opção `release-as` saiu de `release-please-config.json`. Quando a política da organização permitir, o `release-please` retoma a partir da última versão registrada e calcula as versões seguintes pelos tipos das mensagens de *commit*.

A criação do *pull request* de *release* exige que o repositório permita ao GitHub Actions criar *pull requests*. A opção fica na seção *Workflow permissions* de *Settings*, *Actions* e *General*. Em repositórios de organizações a política da organização pode bloquear essa opção, caso em que a ferramenta falha ao abrir o *pull request* de *release* com a mensagem de que o Actions não pode criar *pull requests*. Na organização `arkhibr` essa política está bloqueada hoje e a liberação depende de um administrador da organização.

O *workflow* `01-release.yml` não deve ficar reprovado a cada *push* enquanto a política estiver bloqueada. Por isso o passo do `release-please` usa `continue-on-error: true` e o passo seguinte testa `steps.release.outcome`. O texto do erro do `release-please` fica no log do passo, fora das saídas. A API que informa a política da organização exige permissão de administração, que o `GITHUB_TOKEN` não possui. O repositório registra então o bloqueio na variável `PR_PELO_ACTIONS_BLOQUEADO`, criada com o comando `gh variable set PR_PELO_ACTIONS_BLOQUEADO --body true`. Com a variável igual a `true`, a falha gera um aviso `::warning::`, a pendência é registrada no resumo e na *issue* `release-pendente` e a execução termina com sucesso. Sem a variável ou com outro valor, toda falha do `release-please` continua reprovando a execução. A variável deve ser apagada com `gh variable delete PR_PELO_ACTIONS_BLOQUEADO` quando a organização liberar a opção, para que os erros voltem a aparecer.

Os *pull requests* abertos com o `GITHUB_TOKEN` não disparam outros *workflows*. Por isso as verificações obrigatórias não rodam sobre o *pull request* de *release*. Neste repositório os administradores têm permissão de contorno nas regras de proteção, apresentadas no cenário 02. Os administradores integram esse *pull request*. Em produção a alternativa é gerar o *token* de um GitHub App e passá-lo ao `release-please`, o que faz as verificações rodarem normalmente. Se o passo que aciona o `01-tag-principal.yml` falhar, a *tag* móvel pode ser atualizada manualmente em *Actions*, executando esse *workflow* com a *tag* da *release* como referência.

## Como levar a prática a um sistema existente

Em um sistema que já tem histórico, a adoção ocorre em etapas que não exigem reescrever o passado.

1. Crie a *tag* da versão atual no *commit* que está em produção, por exemplo `v2.4.0`. Registre o mesmo valor em `.release-please-manifest.json`. Assim o cálculo parte da numeração real do sistema.
2. Copie `release-please-config.json` e os *workflows* `01-release.yml` e `01-tag-principal.yml`. Em sistemas com mais de um componente versionado, declare um pacote por pasta em `packages`.
3. Ative primeiro apenas a validação do título, sem torná-la obrigatória, durante duas ou três semanas. O período permite que a equipe aprenda os tipos e que os títulos se ajustem antes de a regra bloquear integrações.
4. Torne a verificação obrigatória nas regras de proteção do ramo `main`, tema do cenário 02.
5. Informe aos consumidores que, a partir de uma data, a versão segue o *SemVer* e que a *tag* móvel de versão maior é o ponto de referência estável.

Os *commits* anteriores à primeira *release* não precisam seguir o padrão, pois o `release-please` considera apenas o que vem depois da última *tag*. Quando o sistema ainda não tem nenhuma *tag*, vale criar a versão inicial manualmente antes de ativar a ferramenta, para evitar que ela tente analisar todo o histórico.

## Nível C3DM e fontes

O cenário pertence ao nível Fundacional deste repositório, no qual o modelo C3DM situa o controle de versão centralizado do domínio de integração. O repositório estende essa base com a padronização das mensagens e com o cálculo automático de versão, extensão que é uma escolha didática do roteiro e que o modelo não exige.

As fontes são a especificação *Conventional Commits* 1.0.0 (https://www.conventionalcommits.org/pt-br/v1.0.0/), a especificação do versionamento semântico 2.0.0 (https://semver.org/lang/pt-BR/) e a documentação do `release-please` (https://github.com/googleapis/release-please). O texto do modelo está na [bibliografia](../../docs/referencia/bibliografia.md).
