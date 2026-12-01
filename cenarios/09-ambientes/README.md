# Ambientes de homologação e produção com variáveis e segredos

## Problema que a prática resolve

Quando a mesma imagem percorre vários ambientes, a configuração é o que muda entre eles. Se essa configuração fica gravada no código ou em comandos digitados à mão, a diferença entre homologação e produção deixa de ser conhecida e auditável. Os segredos agravam o quadro porque uma senha copiada para um arquivo de configuração permanece no histórico do repositório. O cenário 08 produziu uma imagem única identificada pelo *commit* e este cenário mostra como entregar a ela, em cada ambiente, apenas a configuração que lhe cabe.

O GitHub oferece para isso os *environments*, que são ambientes nomeados como `homologacao` e agrupam variáveis, segredos e regras de proteção. Uma variável guarda valores não sensíveis que podem aparecer em qualquer log. Um segredo guarda valores sensíveis, é cifrado em repouso e tem o valor mascarado nos logs do *workflow*. Quando um job declara `environment:`, ele passa a enxergar as variáveis e os segredos daquele ambiente e o GitHub registra um *deployment*, que é o registro de uma implantação na API do repositório. O cenário 13 usa esses registros para calcular métricas.

## Workflow do cenário

O *workflow* `09-ambientes.yml` declara no nível superior as permissões `contents: read`, `packages: read` e `attestations: read`, que bastam para ler o repositório, baixar imagens privadas do GHCR e consultar as atestações da imagem. Ele contém três *jobs* chamados `preparar`, `homologacao` e `producao`, nomes que não coincidem com as verificações obrigatórias do repositório. Os dois *jobs* de ambiente recebem também `packages: write`, porque cada um move a *tag* do seu ambiente no registro.

O cenário fecha o ciclo "construir uma vez, promover" iniciado no cenário 08. O *job* `preparar` lê o *digest* da imagem `sha-<sha7>`. O *job* `homologacao` aponta a *tag* `homologacao` para esse *digest* e implanta a API **pela *tag* do ambiente**. O *job* `producao` recebe de `homologacao` o *digest* aprovado, aponta a *tag* `producao` para ele, implanta pela *tag* `producao` e confere que o *digest* em execução é o mesmo do `sha-<sha7>` aprovado em homologação. Assim, a *tag* de cada ambiente registra no GHCR qual imagem está em cada ambiente, e a implantação depende dela. O diagrama mostra o caminho entre os dois gatilhos e a implantação em produção, com os pontos em que a execução é reprovada.

```mermaid
flowchart TB
    T1["Workflow 08 concluído<br/>no main"]:::gatilho
    T2["Execução manual<br/>com sha"]:::gatilho
    subgraph jp["Job preparar"]
        P1["Validar e resolver<br/>o sha completo"]:::etapa
        P3{"Imagem sha-sha7<br/>existe no GHCR?"}:::verificacao
        P4["Digest da imagem"]:::artefato
    end
    subgraph jh["Job homologacao"]
        H0["Tag homologacao<br/>aponta para o digest"]:::artefato
        H1["Compose pela tag<br/>com vars e secrets"]:::etapa
        H2{"Digest e endpoint<br/>conferem?"}:::verificacao
    end
    subgraph jr["Job producao"]
        R0["Tag producao aponta<br/>para o digest aprovado"]:::artefato
        R1["Compose pela tag<br/>com vars e secrets"]:::etapa
        R2{"Digest e endpoint<br/>conferem?"}:::verificacao
    end
    OK["Implantado em<br/>produção"]:::sucesso
    X["Tag devolvida ao digest<br/>anterior e job reprovado"]:::falha
    T1 --> P1
    T2 --> P1
    P1 --> P3
    P3 -- "sim" --> P4 --> H0 --> H1 --> H2
    H2 -- "sim" --> R0 --> R1 --> R2
    R2 -- "sim" --> OK
    P3 -- "não" --> X
    H2 -- "não" --> X
    R2 -- "não" --> X

    classDef gatilho fill:#E8F1FB,stroke:#1F5FA8,color:#0B2545
    classDef etapa fill:#FFFFFF,stroke:#5B6B7F,color:#1B2733
    classDef verificacao fill:#FFF6E0,stroke:#B7791F,color:#5A3A00
    classDef sucesso fill:#E6F4EA,stroke:#2E7D32,color:#123B17
    classDef falha fill:#FDECEA,stroke:#C62828,color:#5B1111
    classDef artefato fill:#F3E8FD,stroke:#6A3FB5,color:#2D1457
```

A sequência a seguir mostra a ordem das chamadas entre os *jobs*, o registro e a API. Cada *job* de ambiente move a *tag*, implanta por ela e consulta o *endpoint* de versão antes de liberar o próximo.

```mermaid
sequenceDiagram
    autonumber
    participant G as GitHub Actions
    participant P as Job preparar
    participant H as Job homologacao
    participant R as Job producao
    participant C as GHCR
    participant A as API em execução
    G->>P: Workflow 08 concluído no main
    P->>C: Lê o digest de sha-sha7
    P->>H: Libera a implantação com o digest
    H->>C: Aponta a tag homologacao para o digest
    H->>A: compose up da tag homologacao com APP_ENV de homologacao
    H->>C: Confere o digest da tag e da imagem em execução
    H->>A: GET /api/v1/versao
    A-->>H: ambiente e versão
    H->>R: Libera a promoção com o digest aprovado
    R->>C: Aponta a tag producao para o digest aprovado
    R->>A: compose up da tag producao com APP_ENV de producao
    R->>C: Confere que producao e sha-sha7 têm o digest aprovado
    R->>A: GET /api/v1/versao
    A-->>R: ambiente e versão
```

### Gatilhos e o job preparar

O *workflow* dispara de duas formas. A primeira é o evento `workflow_run`, que inicia esta esteira quando o *workflow* `08 Artefato único` termina no `main`. A segunda é o `workflow_dispatch`, com a entrada `sha`, usada para implantar uma imagem já publicada sem esperar nova execução do cenário 08. O trecho mostra o gatilho, a guarda do job `preparar` e a validação da entrada.

Arquivo completo: [`.github/workflows/09-ambientes.yml`, linhas 4 a 54](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L4-L54).

```yaml
  workflow_run:
    workflows: ["08 Artefato único"]
    types: [completed]
    branches: [main]
  workflow_dispatch:
  # ...
  preparar:
    if: >-
      github.event_name == 'workflow_dispatch' ||
      (github.event.workflow_run.conclusion == 'success' && github.event.workflow_run.event == 'push')
      # ...
      - name: Validar a entrada e resolver o sha completo
        id: resolver
        env:
          SHA_ENTRADA: ${{ inputs.sha || github.event.workflow_run.head_sha }}
          GH_TOKEN: ${{ github.token }}
          REPOSITORIO: ${{ github.repository }}
        run: |
          if ! [[ "$SHA_ENTRADA" =~ ^[0-9a-f]{7,40}$ ]]; then
            echo "::error::O sha deve ter de 7 a 40 caracteres hexadecimais em minúsculas."
            exit 1
          fi
          sha=$(gh api "repos/${REPOSITORIO}/commits/${SHA_ENTRADA}" --jq .sha)
          echo "sha=${sha}" >> "$GITHUB_OUTPUT"
          echo "sha7=${sha:0:7}" >> "$GITHUB_OUTPUT"
```

A condição de `preparar` exige `conclusion == 'success'` e que o evento original tenha sido um *push*, de modo que uma execução do cenário 08 reprovada ou originada em *pull request* não implanta nada. A entrada chega ao *script* por variável de ambiente, nunca por interpolação direta. A expressão regular aceita de sete a quarenta caracteres hexadecimais e a chamada `gh api` devolve o *sha* completo do *commit*, gravado em `GITHUB_OUTPUT` para os *jobs* seguintes.

Arquivo completo: [`.github/workflows/09-ambientes.yml`, linhas 55 a 66](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L55-L66).

```yaml
      - name: Conferir que a imagem existe no registro e ler o digest dela
        id: imagem
        env:
          SHA7: ${{ steps.resolver.outputs.sha7 }}
        run: |
          imagem="${REGISTRO}-api:sha-${SHA7}"
          if ! digest=$(cenarios/08-artefato-unico/digest.sh "$imagem"); then
            echo "::error::A imagem ${imagem} não existe. Ela só é publicada quando o workflow 08 roda sobre o commit."
            exit 1
          fi
          echo "${imagem}: ${digest}"
          echo "digest=${digest}" >> "$GITHUB_OUTPUT"
```

O passo seguinte lê, com o *script* `digest.sh` do cenário 08, o *digest* da imagem `sha-<sha7>` no GHCR. Se a imagem não existe, o *job* é reprovado. O *workflow* 08 filtra por caminhos, de modo que um *commit* que altera só a documentação não gera imagem. A mensagem de erro explica isso a quem dispara a implantação do cenário 09. Daqui em diante os *jobs* trabalham com esse *digest*, que identifica o conteúdo da imagem, e não mais com o nome da *tag*. O último passo de `preparar` confere, com o *script* `verificar-atestacao.sh` do [cenário 20](../20-cadeia-de-suprimentos/README.md), que esse *digest* tem as atestações de proveniência e de inventário emitidas pelo *workflow* 08 no `main` para o mesmo *commit*. Sem elas, nenhum ambiente recebe a imagem.

### Implantação em homologação pela tag do ambiente

Os *jobs* de homologação e de produção declaram o ambiente e por isso recebem as variáveis e os segredos do respectivo ambiente sem que o código do *workflow* contenha qualquer valor. Cada *job* promove a imagem para a *tag* do ambiente, sobe a API por essa *tag*, confere o *digest* em execução, consulta o *endpoint* de versão e, ao final, remove os contêineres criados pelo Compose no *runner* do GitHub Actions.

Arquivo completo: [`.github/workflows/09-ambientes.yml`, linhas 74 a 114](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L74-L114).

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
    outputs:
      digest: ${{ env.DIGEST }}
    env:
      TAG_AMBIENTE: homologacao
      SHA7: ${{ needs.preparar.outputs.sha7 }}
      DIGEST: ${{ needs.preparar.outputs.digest }}
    steps:
      # ...
      - name: Promover a imagem do commit para a tag do ambiente
        id: promover
        run: cenarios/08-artefato-unico/promover-tag.sh "${REGISTRO}-api" "$DIGEST" "$TAG_AMBIENTE"
      - name: Subir a API pela tag do ambiente, com a configuração do ambiente
        env:
          APP_ENV: ${{ vars.APP_ENV }}
          APP_VERSION: ${{ needs.preparar.outputs.sha }}
          TOKEN_DEMONSTRACAO: ${{ secrets.TOKEN_DEMONSTRACAO }}
        run: docker compose -p c3dm-homologacao -f cenarios/09-ambientes/compose.yml up -d --wait --wait-timeout 60
      - name: Conferir que a tag do ambiente tem o digest do sha-<sha7> aprovado
        run: |
          origem=$(cenarios/08-artefato-unico/digest.sh "${REGISTRO}-api:sha-${SHA7}")
          if [ "$origem" != "$DIGEST" ]; then
            echo "::error::sha-${SHA7} aponta para ${origem}, mas o digest aprovado é ${DIGEST}."
            exit 1
          fi
          cenarios/08-artefato-unico/conferir-digest.sh "${REGISTRO}-api" "$TAG_AMBIENTE" "$DIGEST"
```

A chave de ambiente registra um *deployment* no repositório e libera as variáveis e os segredos do ambiente de homologação. O grupo de *concurrency* tem `cancel-in-progress: false`, de modo que uma implantação em andamento não é cancelada por outra do mesmo ambiente. O GitHub mantém no máximo uma execução pendente em cada grupo. A promoção manual do cenário 08 usa o mesmo grupo, `implantacao-<ambiente>`, e por isso não move a *tag* no meio de uma implantação.

O passo `promover` chama `promover-tag.sh`, que executa `docker buildx imagetools create` para apontar a *tag* `homologacao` para o *digest*, sem reconstruir nada, e grava em `GITHUB_OUTPUT` o *digest* para o qual a *tag* apontava antes. O Compose sobe a imagem pela *tag* do ambiente, como faria um servidor que só conhece o nome `homologacao`. Em seguida, o *script* `conferir-digest.sh` confere duas coisas: que a *tag* no registro ainda aponta para o *digest* aprovado e que a imagem baixada pelo Docker para o contêiner tem esse mesmo *digest*. A segunda conferência detecta uma *tag* movida por outra execução entre a promoção e a implantação.

Os valores de configuração chegam ao Compose por variáveis de ambiente e nenhum passo escreve o segredo com `echo`. O GitHub mascara o valor literal nos *logs*, embora uma transformação como a codificação em *base64* escape do mascaramento, razão pela qual a regra do repositório é nunca imprimir o segredo.

Arquivo completo: [`.github/workflows/09-ambientes.yml`, linhas 121 a 133](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L121-L133).

```yaml
          resposta=""
          for _ in $(seq 1 30); do
            resposta=$(curl -fsS http://127.0.0.1:8080/api/v1/versao) && break
            sleep 2
          done
          echo "Resposta: ${resposta}"
          ambiente=$(jq -r .ambiente <<< "$resposta")
          versao=$(jq -r .versao <<< "$resposta")
          if [ -z "$APP_ENV" ] || [ "$ambiente" != "$APP_ENV" ] || [ "$versao" != "$APP_VERSION" ]; then
            echo "::error::Esperado ambiente=${APP_ENV} e versao=${APP_VERSION}, recebido ambiente=${ambiente} e versao=${versao}."
            docker compose -p c3dm-homologacao -f cenarios/09-ambientes/compose.yml logs
            exit 1
          fi
```

O passo de verificação chama `GET /api/v1/versao` com até trinta tentativas e compara o campo `ambiente` com `vars.APP_ENV` e o campo `versao` com o *sha* do *commit*. Se a comparação falha, o passo exibe os logs do contêiner antes de encerrar.

Arquivo completo: [`.github/workflows/09-ambientes.yml`, linhas 134 a 151](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L134-L151).

```yaml
      - name: Devolver a tag do ambiente ao digest anterior
        if: failure() && steps.promover.outcome == 'success'
        env:
          ANTERIOR: ${{ steps.promover.outputs.anterior }}
        run: |
          if [ -z "$ANTERIOR" ]; then
            echo "::warning::A tag ${TAG_AMBIENTE} não existia antes desta execução e continua apontando para a versão reprovada."
            exit 0
          fi
          cenarios/08-artefato-unico/promover-tag.sh "${REGISTRO}-api" "$ANTERIOR" "$TAG_AMBIENTE"
          echo "::warning::A tag ${TAG_AMBIENTE} voltou para ${ANTERIOR}."
      - name: Remover os contêineres
        if: always()
        # ...
        run: docker compose -p c3dm-homologacao -f cenarios/09-ambientes/compose.yml down -v
```

Se algum passo falha depois da promoção, a *tag* volta ao *digest* anterior, de modo que ela continua indicando a última versão que passou pelas verificações do ambiente. Na primeira implantação não há *digest* anterior e o passo apenas registra um aviso. O último passo roda sempre e remove os contêineres para que a execução seguinte comece sem resíduos no mesmo *runner* do GitHub Actions.

### Promoção para produção com o digest aprovado

O *job* `producao` repete os passos de homologação com o ambiente `producao`. A diferença está na origem do *digest*.

Arquivo completo: [`.github/workflows/09-ambientes.yml`, linhas 153 a 179](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L153-L179).

```yaml
  producao:
    needs: [preparar, homologacao]
    runs-on: ubuntu-latest
    environment: producao
    concurrency:
      group: implantacao-producao
      cancel-in-progress: false
    # ...
    env:
      TAG_AMBIENTE: producao
      SHA7: ${{ needs.preparar.outputs.sha7 }}
      DIGEST: ${{ needs.homologacao.outputs.digest }}
    steps:
      # ...
      - name: Promover a imagem aprovada em homologação para a tag do ambiente
        id: promover
        run: cenarios/08-artefato-unico/promover-tag.sh "${REGISTRO}-api" "$DIGEST" "$TAG_AMBIENTE"
```

A chave `needs: [preparar, homologacao]` faz o *job* rodar somente depois que a implantação em homologação e as verificações terminam com sucesso. O *digest* vem da saída do *job* `homologacao`, ou seja, é o conteúdo que acabou de ser aprovado lá. O *job* aponta a *tag* `producao` para esse *digest*, implanta pela *tag* `producao` e confere que ela e a `sha-<sha7>` têm o *digest* aprovado. Se um revisor obrigatório for configurado no ambiente de produção, a *tag* `producao` só se move depois da aprovação. A mesma imagem percorre os dois ambientes e muda apenas a configuração entregue a ela.

### Configuração por variáveis no Compose

O arquivo `compose.yml` usa a imagem da *tag* do ambiente, informada em `TAG_AMBIENTE`, e repassa à API as variáveis `APP_ENV` e `APP_VERSION` com o segredo.

Arquivo completo: [`cenarios/09-ambientes/compose.yml`, linhas 1 a 13](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/09-ambientes/compose.yml#L1-L13).

```yaml
# Sobe a API a partir da tag do ambiente no GHCR, criada pelo job que implanta.
# As variáveis sem valor padrão são obrigatórias: se alguma faltar, o Compose
# interrompe com erro em vez de passar uma string vazia ao contêiner.
services:
  api:
    image: ghcr.io/arkhibr/devops-fluxos-c3dm-api:${TAG_AMBIENTE:?defina TAG_AMBIENTE com homologacao ou producao}
    pull_policy: always
    environment:
      APP_ENV: ${APP_ENV:?defina APP_ENV com o nome do ambiente}
      APP_VERSION: ${APP_VERSION:?defina APP_VERSION com o sha do commit}
      APP_TOKEN_DEMONSTRACAO: ${TOKEN_DEMONSTRACAO:?defina TOKEN_DEMONSTRACAO}
    ports:
      - "127.0.0.1:8080:8080"
```

A forma `${VARIAVEL:?mensagem}` interrompe a execução quando o valor falta, o que evita que uma variável vazia sobrescreva o valor padrão da aplicação. A opção `pull_policy: always` faz o Docker consultar o registro a cada subida, porque uma *tag* de ambiente muda de conteúdo a cada promoção e uma cópia local antiga levaria a versão errada ao contêiner. A porta é publicada apenas em `127.0.0.1`.

### Ambientes e política de ramos

O *script* `configurar-ambientes.sh` cria os dois ambientes pela API, sem revisores obrigatórios, grava a variável `APP_ENV` em cada um e gera o segredo com `openssl rand -hex 20`.

Arquivo completo: [`cenarios/09-ambientes/configurar-ambientes.sh`, linhas 14 a 27](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/09-ambientes/configurar-ambientes.sh#L14-L27).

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
```

A primeira chamada ativa a política de ramos personalizada e a segunda cadastra o ramo `main` como único autorizado a implantar, de modo que uma execução disparada a partir de outro ramo é recusada pelo GitHub antes de iniciar o *job*. O *script* verifica as políticas existentes antes de criar a do ramo `main`, o que permite executá-lo novamente sem duplicá-las. O valor do segredo segue por entrada padrão para o comando de gravação e nunca aparece no terminal. A decisão de não exigir revisores mantém a demonstração executável sem intervenção humana. Em um sistema real a proteção do ambiente de produção com revisores obrigatórios é a prática recomendada pelo GitHub.

### Arquivos do cenário

| Arquivo | Papel |
| --- | --- |
| [`.github/workflows/09-ambientes.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml) | *Workflow* com os *jobs* de preparação, homologação e produção. |
| [`cenarios/09-ambientes/compose.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/09-ambientes/compose.yml) | Definição do contêiner da API pela *tag* do ambiente, com variáveis obrigatórias. |
| [`cenarios/08-artefato-unico/promover-tag.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/08-artefato-unico/promover-tag.sh) | *Script* do cenário 08 que aponta a *tag* do ambiente para um *digest* e informa o *digest* anterior. |
| [`cenarios/08-artefato-unico/conferir-digest.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/08-artefato-unico/conferir-digest.sh) | *Script* do cenário 08 que confere o *digest* da *tag* no registro e na imagem em execução. |
| [`cenarios/09-ambientes/configurar-ambientes.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/09-ambientes/configurar-ambientes.sh) | *Script* que cria ambientes, variáveis, segredos e política de ramos. |
| [`tests/pipelines/test_09_ambientes.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/tests/pipelines/test_09_ambientes.py) | Testes estruturais do *workflow*. |

## Como executar

1. Execute uma única vez `cenarios/09-ambientes/configurar-ambientes.sh arkhibr/devops-fluxos-c3dm`. O comando exige o `gh` autenticado com permissão de administração no repositório e lista ao final as variáveis e os nomes dos segredos de cada ambiente.
2. Dispare a implantação de uma imagem publicada com `gh workflow run 09-ambientes.yml -f sha=<sha7>`. O sha precisa pertencer a um *commit* sobre o qual o *workflow* 08 publicou a imagem. Quando o cenário 08 conclui no `main`, a implantação começa sozinha.
3. Acompanhe com `gh run watch` e confirme que os jobs `homologacao` e `producao` terminaram com sucesso, nessa ordem.
4. Confira que as duas *tags* de ambiente apontam para a imagem do *commit*: `docker buildx imagetools inspect ghcr.io/arkhibr/devops-fluxos-c3dm-api:producao` exibe o mesmo *digest* de `ghcr.io/arkhibr/devops-fluxos-c3dm-api:sha-<sha7>`. Os cenários 10 e 11 partem dessas *tags*.
5. Liste os registros de implantação com `gh api repos/arkhibr/devops-fluxos-c3dm/deployments --jq length`. Cada execução acrescenta um registro por ambiente, de modo que o valor é maior ou igual a 2 depois da primeira.
6. Abra a aba *Environments* do repositório no GitHub para ver o histórico de cada ambiente e as variáveis cadastradas.

## Como levar a prática a um sistema existente

1. Liste toda configuração que difere entre os ambientes e separe o que é sensível do que não é. Endereços de serviços e opções de funcionalidade seguem como variáveis. Credenciais e chaves seguem como segredos.
2. Crie um *environment* por etapa real do caminho até produção e cadastre os valores em cada um. Remova do repositório os arquivos de configuração específicos de ambiente.
3. Faça a aplicação ler a configuração por variáveis de ambiente ou por arquivos montados na execução, de modo que a mesma imagem sirva a todos os ambientes.
4. Faça a implantação de cada ambiente usar uma *tag* com o nome do ambiente, movida pela própria esteira para o *digest* aprovado na etapa anterior. Confira depois da subida que o *digest* em execução é o aprovado e devolva a *tag* ao valor anterior se a implantação falhar.
5. Acrescente ao fim de cada implantação uma verificação que consulte a aplicação e confirme o ambiente e a versão em execução, como faz o passo de teste do cenário.
6. Acrescente revisores obrigatórios e uma janela de espera ao ambiente de produção quando o risco do sistema justificar. Restrinja os ambientes aos ramos autorizados na página de configuração de cada um.

## Nível C3DM e fontes

O repositório agrupa o cenário no nível Intermediário, junto do artefato único do cenário 08, por tratar da implantação automática com configuração separada do código. A página da [trilha](../../docs/trilha.md) explica como esse agrupamento se relaciona com os níveis do modelo.

As fontes são a documentação do GitHub sobre ambientes de implantação (https://docs.github.com/actions/deployment/targeting-different-environments/using-environments-for-deployment), a sobre segredos (https://docs.github.com/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions) e a referência do Docker Compose sobre interpolação de variáveis (https://docs.docker.com/reference/compose-file/interpolation/). O princípio da configuração no ambiente aparece no fator III do *The Twelve-Factor App* e no capítulo sobre gestão de configuração do livro *Continuous Delivery*, de Humble e Farley. A referência do livro está na [bibliografia](../../docs/referencia/bibliografia.md).
