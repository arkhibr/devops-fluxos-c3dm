# Implantação blue-green com reversão automática

## Problema que a prática resolve

Substituir a versão em produção por uma nova costuma interromper o serviço durante a troca. Uma versão com defeito só é percebida depois que os usuários já a receberam. A implantação *blue-green* evita os dois problemas mantendo duas cópias completas do sistema, chamadas cores. A cor ativa recebe todo o tráfego. A cor inativa recebe a versão nova, é verificada sem tráfego de usuários e só então passa a ser a ativa, quando um roteador muda de destino. Se a verificação posterior à troca falhar, o roteador volta para a cor anterior, que continua em execução e intacta.

O cenário 09 colocou uma imagem em cada ambiente. Este cenário acrescenta o mecanismo de troca. O roteador usado é o NGINX, um servidor *web* que também encaminha requisições a outros serviços e que consegue recarregar a configuração sem derrubar conexões em andamento. Como o repositório é didático e não tem servidores de produção, as duas cores e o roteador rodam com o Docker Compose dentro da máquina virtual do GitHub Actions, que é o *runner*. O mecanismo é o mesmo de um ambiente real, com a diferença de que aqui tudo desaparece ao fim da execução.

## Workflow do cenário

O *workflow* `10-blue-green.yml` só dispara por `workflow_dispatch`, porque uma implantação em produção deve ser uma decisão explícita. Ele declara no nível superior as permissões `contents: read` e `packages: read` e recebe duas entradas. A entrada `sha` identifica o *commit* da versão nova, que precisa ser o mesmo da *tag* `homologacao`, ou seja, a versão aprovada em homologação pelo cenário 09. As cores partem das *tags* promovidas no cenário 08: a cor blue roda a imagem da *tag* `producao`, que é a versão em produção, e a cor green roda a imagem da *tag* `homologacao`. Quando as duas *tags* apontam para a mesma imagem, as cores diferem apenas nas variáveis `APP_COLOR` e `APP_VERSION`. Depois que a troca é verificada, o *job* avança a *tag* `producao` para a imagem da cor green, de modo que a *tag* passa a indicar o que o roteador serve. A entrada booleana `simular_falha` provoca de propósito a falha da verificação posterior à troca, para que a reversão possa ser observada sem alterar o código da API.

```mermaid
flowchart TB
    T["Execução manual<br/>sha e simular_falha"]:::gatilho
    subgraph jp["Job preparar"]
        P["Validar sha e conferir<br/>que é a tag homologacao"]:::etapa
        P2["Ler digest e versão<br/>da tag producao"]:::artefato
    end
    subgraph ji["Job implantar, environment producao"]
        B["Subir blue pela tag producao<br/>e apontar roteador"]:::etapa
        G["Subir green pela tag<br/>homologacao, sem tráfego"]:::etapa
        D{"Cada cor roda o<br/>digest da sua tag?"}:::verificacao
        V1{"Green responde<br/>na porta direta?"}:::verificacao
        S["Trocar roteador<br/>para green"]:::etapa
        V2{"Roteador serve<br/>green na versão nova?"}:::verificacao
        PT["Avançar a tag producao<br/>para o digest da green"]:::artefato
        RB["Reverter para blue<br/>e conferir"]:::etapa
    end
    OK["Green em produção"]:::sucesso
    X["Job reprovado, blue intacta<br/>e tag producao sem mudança"]:::falha
    T --> P --> P2 --> B --> G --> D
    D -- "sim" --> V1
    D -- "não" --> RB
    V1 -- "sim" --> S --> V2
    V1 -- "não" --> RB
    V2 -- "sim" --> PT --> OK
    V2 -- "não" --> RB --> X

    classDef gatilho fill:#E8F1FB,stroke:#1F5FA8,color:#0B2545
    classDef etapa fill:#FFFFFF,stroke:#5B6B7F,color:#1B2733
    classDef verificacao fill:#FFF6E0,stroke:#B7791F,color:#5A3A00
    classDef sucesso fill:#E6F4EA,stroke:#2E7D32,color:#123B17
    classDef falha fill:#FDECEA,stroke:#C62828,color:#5B1111
    classDef artefato fill:#F3E8FD,stroke:#6A3FB5,color:#2D1457
```

A sequência a seguir detalha a troca e a reversão entre as cores. A cor green é verificada pela porta direta 8092 antes de receber tráfego e a reversão ocorre apenas quando a conferência pelo roteador na porta 8081 falha.

```mermaid
sequenceDiagram
    autonumber
    participant W as Workflow
    participant R as Roteador NGINX
    participant B as Cor blue
    participant G as Cor green
    W->>B: Sobe a tag producao, versão em produção
    W->>R: trocar-cor.sh blue
    W->>G: Sobe a tag homologacao, versão nova, sem tráfego
    W->>W: Confere o digest de cada cor
    W->>G: Verifica pela porta 8092
    W->>R: trocar-cor.sh green
    W->>R: Confere green na porta 8081
    alt Verificação falha
        rect rgb(253, 236, 234)
            W->>R: trocar-cor.sh blue
            W->>R: Confirma a versão anterior
            Note over W,R: Job termina reprovado
        end
    else Verificação passa
        rect rgb(230, 244, 234)
            W->>W: Avança a tag producao para a green
            Note over R,G: Todo o tráfego está em green
        end
    end
```

### Preparação e ambiente de produção

O *job* `preparar` valida o *sha* por variável de ambiente com a expressão `^[0-9a-f]{7,40}$` e resolve o *sha* completo pela API do GitHub. Em seguida, lê os *digests* das *tags* no GHCR com o *script* `digest.sh` do cenário 08.

Arquivo completo: [`.github/workflows/10-blue-green.yml`, linhas 58 a 79](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/10-blue-green.yml#L58-L79).

```yaml
          imagem="${REGISTRO}-api"
          if ! digest=$(cenarios/08-artefato-unico/digest.sh "${imagem}:sha-${SHA7}"); then
            echo "::error::A imagem ${imagem}:sha-${SHA7} não existe. Ela só é publicada quando o workflow 08 roda sobre o commit."
            exit 1
          fi
          homologacao=$(cenarios/08-artefato-unico/digest.sh "${imagem}:homologacao") || true
          if [ "$digest" != "$homologacao" ]; then
            echo "::error::A tag homologacao aponta para '${homologacao}' e não para sha-${SHA7} (${digest})."
            echo "::error::Implante o commit em homologação pelo workflow 09 antes."
            exit 1
          fi
          if ! digest_anterior=$(cenarios/08-artefato-unico/digest.sh "${imagem}:producao"); then
            echo "::error::A tag producao não existe. Rode o workflow 09 ao menos uma vez para criá-la."
            exit 1
          fi
          docker pull --quiet "${imagem}@${digest_anterior}" > /dev/null
          sha_anterior=$(docker image inspect "${imagem}@${digest_anterior}" \
            --format '{{ index .Config.Labels "org.opencontainers.image.revision" }}')
          if ! [[ "$sha_anterior" =~ ^[0-9a-f]{40}$ ]]; then
            echo "::error::A imagem da tag producao não traz o rótulo org.opencontainers.image.revision."
            exit 1
          fi
```

O passo reprova a execução se a imagem `sha-<sha7>` não for a mesma da *tag* `homologacao`, porque só a versão aprovada em homologação pode ir para produção. A versão em produção não é mais digitada por quem dispara a execução: ela é lida da *tag* `producao`. O *commit* dessa versão vem do rótulo `org.opencontainers.image.revision`, que o cenário 08 grava na imagem ao publicá-la. O *job* `implantar` recebe os resultados e declara o ambiente.

Arquivo completo: [`.github/workflows/10-blue-green.yml`, linhas 88 a 104](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/10-blue-green.yml#L88-L104).

```yaml
  implantar:
    needs: preparar
    runs-on: ubuntu-latest
    environment: producao
    concurrency:
      group: implantacao-producao
      cancel-in-progress: false
    permissions:
      contents: read
      packages: write
    env:
      DIGEST_BLUE: ${{ needs.preparar.outputs.digest_anterior }}
      VERSAO_BLUE: ${{ needs.preparar.outputs.sha_anterior }}
      DIGEST_GREEN: ${{ needs.preparar.outputs.digest }}
      VERSAO_GREEN: ${{ needs.preparar.outputs.sha }}
      COMPOSE_PROJECT_NAME: c3dm-blue-green
    steps:
```

O `environment: producao` gera um registro de *deployment* por execução. O grupo de *concurrency* `implantacao-producao` é o mesmo do cenário 09 e da promoção manual do cenário 08, de modo que duas trocas de cor nunca ocorrem ao mesmo tempo sobre o mesmo ambiente e nenhuma outra execução move a *tag* `producao` no meio da troca. O ambiente só aceita implantações a partir do ramo `main`, conforme a política de ramos configurada no cenário 09. A permissão `packages: write` existe para avançar a *tag* `producao` no fim. O `compose.yml` fixa a imagem de cada cor pela *tag*, `producao` na blue e `homologacao` na green, e exige as variáveis de versão com `${VARIAVEL:?mensagem}`.

### O roteador e o script de troca

O roteador é o NGINX e o arquivo `nginx.conf.tmpl` guarda a configuração com um marcador no lugar do destino.

Arquivo completo: [`cenarios/10-blue-green/nginx.conf.tmpl`, linhas 3 a 13](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/10-blue-green/nginx.conf.tmpl#L3-L13).

```nginx
upstream api {
    server COR_ATIVA:8080;
}

server {
    listen 80;

    location / {
        proxy_pass http://api;
    }
}
```

O marcador `COR_ATIVA` é substituído pelo nome do serviço da cor que recebe o tráfego. O bloco `upstream` contém um único destino, de modo que toda requisição vai para a cor ativa.

Arquivo completo: [`cenarios/10-blue-green/trocar-cor.sh`, linhas 8 a 22](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/10-blue-green/trocar-cor.sh#L8-L22).

```bash
cor="${1:-}"
if [ "$cor" != "blue" ] && [ "$cor" != "green" ]; then
  echo "Uso: $0 <blue|green>" >&2
  exit 2
fi

pasta="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
temporario="$(mktemp)"
trap 'rm -f "$temporario"' EXIT

sed "s/COR_ATIVA/${cor}/" "${pasta}/nginx.conf.tmpl" > "$temporario"
docker cp "$temporario" roteador:/etc/nginx/conf.d/default.conf
docker exec roteador nginx -t
docker exec roteador nginx -s reload
echo "Roteador apontado para ${cor}."
```

O *script* recebe `blue` ou `green` e gera a configuração com `sed`. Em seguida copia o resultado para o contêiner `roteador` com `docker cp`, valida com `nginx -t` e aplica com `nginx -s reload`. A cópia substitui a montagem de volume e permite rodar o *script* em qualquer máquina com Docker, inclusive onde o diretório do repositório não é visível ao motor de contêineres. O comando `nginx -t` impede que uma configuração inválida chegue ao `reload` e derrube o roteador do cenário 10.

### Troca de cor

Os passos do *job* seguem a ordem da sequência. A verificação direta da cor green antes da troca impede que uma versão defeituosa chegue ao tráfego dos usuários.

Arquivo completo: [`.github/workflows/10-blue-green.yml`, linhas 112 a 126](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/10-blue-green.yml#L112-L126).

```yaml
      - name: Subir a cor blue com a versão em produção e apontar o roteador para ela
        run: |
          docker compose -f cenarios/10-blue-green/compose.yml up -d blue roteador
          cenarios/10-blue-green/trocar-cor.sh blue
          cenarios/10-blue-green/verificar-cor.sh 8081 blue "$VERSAO_BLUE"
      - name: Subir a cor green, ainda inativa, com a versão nova
        run: docker compose -f cenarios/10-blue-green/compose.yml up -d green
      - name: Conferir que cada cor roda o digest da tag promovida
        run: |
          cenarios/08-artefato-unico/conferir-digest.sh "${REGISTRO}-api" producao "$DIGEST_BLUE"
          cenarios/08-artefato-unico/conferir-digest.sh "${REGISTRO}-api" homologacao "$DIGEST_GREEN"
      - name: Verificar a cor green diretamente na porta dela
        run: cenarios/10-blue-green/verificar-cor.sh 8092 green "$VERSAO_GREEN"
      - name: Trocar o roteador para a cor green
        run: cenarios/10-blue-green/trocar-cor.sh green
```

O primeiro passo sobe a cor blue e o roteador, aponta o roteador para blue e confirma pelo roteador que ela responde com a versão anterior. A cor green sobe sem tráfego. O passo seguinte confere, no registro e na imagem baixada pelo Docker, que cada cor roda o *digest* lido pelo *job* `preparar`, o que detecta uma *tag* movida depois da preparação. A cor green é então verificada na porta 8092. Se a versão nova não iniciar ou responder de forma errada, o *job* falha antes de qualquer troca e nenhum usuário é afetado. A troca em si ocorre quando o passo seguinte executa `trocar-cor.sh green` e o roteador passa a enviar todo o tráfego à porta 8080 da cor green.

Arquivo completo: [`cenarios/10-blue-green/verificar-cor.sh`, linhas 15 a 26](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/10-blue-green/verificar-cor.sh#L15-L26).

```bash
resposta=""
for _ in $(seq 1 30); do
  if resposta=$(curl -fsS --max-time 5 "http://127.0.0.1:${porta}/api/v1/versao" 2>/dev/null) \
    && [ "$(jq -r .cor <<< "$resposta")" = "$cor_esperada" ] \
    && [ "$(jq -r .versao <<< "$resposta")" = "$versao_esperada" ]; then
    echo "Porta ${porta}: ${resposta}"
    exit 0
  fi
  sleep 2
done
echo "::error::Porta ${porta}: esperado cor=${cor_esperada} e versao=${versao_esperada}, recebido: ${resposta:-sem resposta}"
exit 1
```

O *script* de verificação consulta `GET /api/v1/versao` com até trinta tentativas de dois segundos e confere os campos `cor` e `versao`. Logo após a troca, uma consulta isolada ainda pode atingir a cor antiga por alguns instantes, pois o NGINX encerra os processos antigos de forma gradual. É por isso que a verificação repete a consulta em vez de aceitar uma única resposta.

### Verificação posterior e reversão

Arquivo completo: [`.github/workflows/10-blue-green.yml`, linhas 127 a 148](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/10-blue-green.yml#L127-L148).

```yaml
      - name: Conferir pelo roteador que a cor green responde
        env:
          SIMULAR_FALHA: ${{ inputs.simular_falha }}
        run: |
          esperada="$VERSAO_GREEN"
          if [ "$SIMULAR_FALHA" = "true" ]; then
            echo "::warning::Falha simulada: a verificação espera uma versão que nenhuma cor serve."
            esperada="versao-inexistente"
          fi
          cenarios/10-blue-green/verificar-cor.sh 8081 green "$esperada"
      - name: Avançar a tag producao para a imagem da cor green
        run: cenarios/08-artefato-unico/promover-tag.sh "${REGISTRO}-api" "$DIGEST_GREEN" producao
      - name: Reverter o roteador para a cor blue
        if: failure()
        run: |
          docker compose -f cenarios/10-blue-green/compose.yml logs green roteador
          cenarios/10-blue-green/trocar-cor.sh blue
          cenarios/10-blue-green/verificar-cor.sh 8081 blue "$VERSAO_BLUE"
          echo "::warning::Reversão concluída: o roteador voltou para a cor blue, a tag producao não mudou e a implantação foi reprovada."
      - name: Remover os contêineres
        if: always()
        run: docker compose -f cenarios/10-blue-green/compose.yml down -v
```

O passo de conferência pelo roteador troca a versão esperada por `versao-inexistente` quando `simular_falha` é verdadeira, o que faz a verificação falhar sem tocar na API. Quando a conferência passa, o passo seguinte chama `promover-tag.sh` do cenário 08 e aponta a *tag* `producao` para o *digest* da cor green. A *tag* só avança depois da última verificação, de modo que uma troca revertida nunca a altera. O passo com `if: failure()` executa quando qualquer passo anterior falhou. Ele mostra os *logs* e chama `trocar-cor.sh blue`. Depois confirma que o roteador voltou a responder com a cor blue e a versão anterior e emite um aviso. O *job* termina como reprovado, porque a implantação não foi concluída. O último passo roda com `if: always()` e remove contêineres e volumes com `docker compose down -v` ao fim de cada execução.

### Arquivos do cenário

| Arquivo | Papel |
| --- | --- |
| [`.github/workflows/10-blue-green.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/10-blue-green.yml) | *Workflow* de troca de cor com reversão automática. |
| [`cenarios/10-blue-green/compose.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/10-blue-green/compose.yml) | Duas cores da API, pelas *tags* `producao` e `homologacao`, o roteador NGINX e a pilha de observabilidade do cenário 18. |
| [`cenarios/08-artefato-unico/conferir-digest.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/08-artefato-unico/conferir-digest.sh) | *Script* do cenário 08 que confere o *digest* de cada cor. |
| [`cenarios/08-artefato-unico/promover-tag.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/08-artefato-unico/promover-tag.sh) | *Script* do cenário 08 que avança a *tag* `producao`. |
| [`cenarios/10-blue-green/nginx.conf.tmpl`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/10-blue-green/nginx.conf.tmpl) | Modelo da configuração do roteador. |
| [`cenarios/10-blue-green/trocar-cor.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/10-blue-green/trocar-cor.sh) | *Script* que aponta o roteador para uma cor. |
| [`cenarios/10-blue-green/verificar-cor.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/10-blue-green/verificar-cor.sh) | *Script* que confere cor e versão com repetição. |
| [`tests/pipelines/test_10_11_implantacao.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/tests/pipelines/test_10_11_implantacao.py) | Testes estruturais dos *workflows* 10 e 11. |

## Como executar

1. Garanta que a versão nova está na *tag* `homologacao`. Depois de um *push* no `main`, o cenário 09 implanta o *commit* e move as *tags* `homologacao` e `producao` para ele. Para que as cores tenham versões diferentes, devolva `producao` a um *commit* anterior com `gh workflow run 08-artefato.yml -f sha=<sha7-anterior> -f ambiente=producao`.
2. Dispare a troca com `gh workflow run 10-blue-green.yml -f sha=<sha7-nova>` e acompanhe com `gh run watch`. O resultado esperado é o job `implantar` verde, com a última verificação mostrando `"cor":"green"` e a versão nova, e a *tag* `producao` apontando para a imagem da versão nova.
3. Para ver a reversão, dispare com a entrada adicional `-f simular_falha=true`. O passo de conferência pelo roteador falha, o passo de reversão aparece como executado, o log mostra o roteador de volta na cor blue, a *tag* `producao` continua na versão anterior e o job termina como reprovado.
4. Para testar o mecanismo fora do GitHub, defina `VERSAO_BLUE` com o *commit* da *tag* `producao` e `VERSAO_GREEN` com o *commit* da *tag* `homologacao`. Depois suba `docker compose -f cenarios/10-blue-green/compose.yml up -d` e execute `cenarios/10-blue-green/trocar-cor.sh green`. A resposta de `curl localhost:8081/api/v1/versao` passa a conter `"cor":"green"`. O `compose.yml` inclui a pilha de observabilidade do cenário 18. Durante a execução local, as requisições de cada cor aparecem no Prometheus em `http://127.0.0.1:9090`, pelo rótulo `app_color`, e os *traces* no Jaeger em `http://127.0.0.1:16686`.
5. Liste os registros de implantação com `gh api repos/arkhibr/devops-fluxos-c3dm/deployments --jq length`. Cada execução do job `implantar` acrescenta um registro ao ambiente `producao`.

## Como levar a prática a um sistema existente

1. Confirme que o sistema aceita duas versões em execução ao mesmo tempo. Mudanças de esquema de banco de dados precisam ser compatíveis com as duas versões, o que normalmente exige separar a alteração do esquema da alteração do código em duas implantações.
2. Coloque na frente do sistema um roteador ou balanceador cujo destino possa ser trocado por configuração, sem reinício. Em ambientes de nuvem esse papel costuma ser de um balanceador de carga ou de um serviço de DNS ponderado.
3. Exponha em cada cópia um ponto de verificação que informe a versão e a cor, como o `GET /api/v1/versao` deste repositório. Use esse ponto antes e depois da troca.
4. Faça cada cor partir da *tag* do ambiente de onde vem a versão, como a *tag* de produção para a cor ativa e a de homologação para a nova, e só avance a *tag* de produção depois da última verificação.
5. Automatize a reversão como parte da esteira, de modo que a volta para a cor anterior não dependa de uma pessoa. Mantenha a cor anterior em execução por um período de observação antes de desligá-la.
6. Registre cada troca como *deployment* no ambiente de produção e proteja esse ambiente com revisores obrigatórios quando o risco do sistema justificar.

## Nível C3DM e fontes

O repositório agrupa o cenário no nível Avançado, que corresponde ao nível Avançado do domínio de implantação do modelo, dedicado à implantação sem parada. A página da [trilha](../../docs/trilha.md) explica como o agrupamento do repositório se relaciona com os níveis do modelo.

As fontes são a descrição do padrão *BlueGreenDeployment* de Martin Fowler (https://martinfowler.com/bliki/BlueGreenDeployment.html), a documentação do NGINX sobre o módulo `upstream` (https://nginx.org/en/docs/http/ngx_http_upstream_module.html) e sobre o controle do processo com `nginx -s reload` (https://nginx.org/en/docs/control.html), além do capítulo sobre implantação do livro *Continuous Delivery*, de Humble e Farley. A referência do livro está na [bibliografia](../../docs/referencia/bibliografia.md).
