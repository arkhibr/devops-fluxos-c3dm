# Implantação canário com análise de proporção e de erros

## Problema que a prática resolve

Uma versão nova pode passar por todos os testes e ainda assim se comportar mal diante do tráfego real. A implantação canário reduz esse risco enviando a ela uma fração pequena das requisições, enquanto a versão estável atende o restante. O nome vem do canário que mineiros levavam às galerias para avisar da presença de gás. Se a fração exposta apresenta problemas, apenas uma parte dos usuários é afetada e a versão nova é retirada. Se não apresenta, o tráfego passa por inteiro para ela, que então se torna a versão estável.

O cenário 10 trocou todo o tráfego de uma cor para outra em um único passo. Este cenário divide o tráfego por pesos e decide a promoção com base em medições. O roteador é o NGINX, um servidor *web* que também encaminha requisições a outros serviços. Ele usa um grupo de destinos chamado *upstream*, no qual cada destino tem um peso, de modo que a proporção entre as requisições segue a proporção entre os pesos. A decisão de promover ou remover depende de três medições. A primeira é a taxa de erro do canário, lida das métricas que a própria API emite pelo OpenTelemetry, conforme o cenário 18. As outras duas vêm de uma amostra de requisições feita com `curl`: a proporção real de requisições atendidas pelo canário e a quantidade de erros.

## Workflow do cenário

O *workflow* `11-canario.yml` só dispara por `workflow_dispatch`, porque uma implantação em produção deve ser uma decisão explícita. Ele declara no nível superior as permissões `contents: read` e `packages: read` e recebe duas entradas de execução manual. A entrada `sha` identifica o *commit* da versão canário, que precisa ser o mesmo da *tag* `homologacao`, ou seja, a versão aprovada em homologação pelo cenário 09. As versões partem das *tags* promovidas no cenário 08: a versão estável roda a imagem da *tag* `producao` e o canário roda a imagem da *tag* `homologacao`. Quando as duas *tags* apontam para a mesma imagem, as versões diferem apenas nas variáveis `APP_COLOR` e `APP_VERSION`. Depois que o canário é promovido a 100 por cento do tráfego, o *job* avança a *tag* `producao` para a imagem dele. A entrada booleana `forcar_erros` sobe o canário com `APP_TAXA_ERRO=0.5`, a injeção de falha descrita no cenário 18, de modo que metade das requisições a ele responde 500. Isso permite observar o caminho de remoção sem alterar o código da API. O `compose.yml` inclui a pilha de observabilidade do cenário 18, com o coletor OpenTelemetry, o Prometheus e o Jaeger, e aponta as duas versões para o coletor. O diagrama mostra o caminho do lançamento entre o gatilho manual e os dois desfechos possíveis do *job* `implantar`.

```mermaid
flowchart TB
    T["Execução manual<br/>sha e forcar_erros"]:::gatilho
    subgraph jp["Job preparar"]
        P["Validar sha e conferir<br/>que é a tag homologacao"]:::etapa
        P2["Ler digest e versão<br/>da tag producao"]:::artefato
    end
    subgraph ji["Job implantar, environment producao"]
        U["Subir estável pela tag producao,<br/>canário pela tag homologacao"]:::etapa
        DG{"Cada versão roda o<br/>digest da sua tag?"}:::verificacao
        W["Pesos 9 para 1<br/>ajustar-pesos.sh"]:::etapa
        A["200 requisições<br/>pelo roteador"]:::etapa
        M{"taxa_erro.py: erro do canário<br/>nas métricas até 5%?"}:::verificacao
        D{"analisar.py aprova<br/>proporção e erros?"}:::verificacao
        PR["Promover canário<br/>weight 1, estável fora"]:::etapa
        PT["Avançar a tag producao<br/>para o digest do canário"]:::artefato
        RM["Remover canário<br/>estável weight 1"]:::etapa
    end
    AM[("Amostras<br/>cor ou erro")]:::artefato
    OK["Canário com<br/>100% do tráfego"]:::sucesso
    X["Job reprovado, estável mantida<br/>e tag producao sem mudança"]:::falha
    T --> P --> P2 --> U --> DG
    DG -- "sim" --> W --> A --> M
    M -- "sim" --> D
    M -- "não" --> RM
    DG -- "não" --> RM
    A -.-> AM
    D -- "sim" --> PR --> PT --> OK
    D -- "não" --> RM --> X

    classDef gatilho fill:#E8F1FB,stroke:#1F5FA8,color:#0B2545
    classDef etapa fill:#FFFFFF,stroke:#5B6B7F,color:#1B2733
    classDef verificacao fill:#FFF6E0,stroke:#B7791F,color:#5A3A00
    classDef sucesso fill:#E6F4EA,stroke:#2E7D32,color:#123B17
    classDef falha fill:#FDECEA,stroke:#C62828,color:#5B1111
    classDef artefato fill:#F3E8FD,stroke:#6A3FB5,color:#2D1457
```

A sequência a seguir detalha a análise automática e as duas saídas possíveis. A decisão depende do código de saída dos programas `taxa_erro.py` e `analisar.py`.

```mermaid
sequenceDiagram
    autonumber
    participant W as Workflow
    participant R as Roteador NGINX
    participant E as Versão estável
    participant C as Canário
    participant P as Prometheus
    participant N as analisar.py
    W->>E: Sobe e verifica pela porta 8091
    W->>C: Sobe e verifica pela porta 8092
    W->>W: Confere o digest das tags producao e homologacao
    W->>R: ajustar-pesos.sh weight=9 weight=1
    loop 200 requisições
        W->>R: GET /api/v1/versao
        R->>E: 9 de cada 10
        R->>C: 1 de cada 10
    end
    C-)P: Métricas pelo coletor OpenTelemetry
    W->>P: taxa_erro.py lê a taxa de erro do canário
    W->>N: Amostra com peso 0,10 e tolerância 0,06
    alt Aprovado
        rect rgb(230, 244, 234)
            N-->>W: Taxa e amostra aprovadas
            W->>R: ajustar-pesos.sh fora weight=1
            W->>W: Avança a tag producao para o canário
            Note over R,C: Canário recebe 100%
        end
    else Reprovado
        rect rgb(253, 236, 234)
            N-->>W: Taxa ou amostra reprovada
            W->>R: ajustar-pesos.sh weight=1 fora
            Note over R,E: Estável recebe 100%
        end
    end
```

### Preparação e ambiente de produção

O *job* `preparar` valida o *sha* por variável de ambiente com a expressão `^[0-9a-f]{7,40}$` e resolve o *sha* completo pela API do GitHub. Como no cenário 10, ele reprova a execução se a imagem `sha-<sha7>` não for a mesma da *tag* `homologacao`, lê o *digest* da *tag* `producao` e obtém o *commit* da versão estável pelo rótulo `org.opencontainers.image.revision` da imagem. O *job* `implantar` sobe a versão estável pela *tag* `producao` e o canário pela *tag* `homologacao` e confere com `conferir-digest.sh`, do cenário 08, que cada contêiner roda o *digest* lido na preparação. Ele declara `environment: producao`, que só aceita implantações a partir do ramo `main` conforme a política de ramos do cenário 09. Cada execução gera um registro de *deployment*. O grupo de *concurrency* `implantacao-producao` com `cancel-in-progress: false` é o mesmo dos cenários 09 e 10 e da promoção manual do cenário 08, de modo que dois lançamentos nunca ocorrem ao mesmo tempo e nenhuma outra execução move a *tag* `producao` no meio do lançamento. A permissão `packages: write` do *job* existe para avançar essa *tag* no fim.

### Roteador com pesos

O NGINX distribui as requisições por rotação ponderada com ordem fixa. Cada destino do bloco `upstream` recebe um atributo de peso.

Arquivo completo: [`cenarios/11-canario/nginx.conf.tmpl`, linhas 5 a 17](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/11-canario/nginx.conf.tmpl#L5-L17).

```nginx
upstream api {
    server estavel:8080 ESTAVEL max_fails=0;
    server canario:8080 CANARIO max_fails=0;
}

server {
    listen 80;

    location / {
        proxy_pass http://api;
        proxy_next_upstream off;
    }
}
```

O *script* substitui os marcadores `ESTAVEL` e `CANARIO` por `weight=N` ou apaga a linha do destino. A diretiva `max_fails=0` faz o NGINX continuar enviando requisições a um destino que falhou. A diretiva `proxy_next_upstream off` impede a repetição da requisição no outro destino. Sem essas duas diretivas os erros do canário ficariam escondidos e a análise aprovaria uma versão defeituosa do cenário 11.

Arquivo completo: [`cenarios/11-canario/ajustar-pesos.sh`, linhas 15 a 39](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/11-canario/ajustar-pesos.sh#L15-L39).

```bash
for atributo in "$1" "$2"; do
  if ! [[ "$atributo" =~ ^(weight=[1-9][0-9]*|fora)$ ]]; then
    echo "Atributo inválido: ${atributo}" >&2
    exit 2
  fi
done
# ...
# Um destino apagado do upstream deixa de ser resolvido pelo NGINX, o que permite
# remover um canário cujo contêiner já foi parado.
sed -e "s/^\\( *server estavel:8080\\) ESTAVEL /\\1 $1 /" -e "s/^\\( *server canario:8080\\) CANARIO /\\1 $2 /" \
  -e "/server estavel:8080 fora /d" -e "/server canario:8080 fora /d" \
  "${pasta}/nginx.conf.tmpl" > "$temporario"
docker cp "$temporario" roteador:/etc/nginx/conf.d/default.conf
docker exec roteador nginx -t
docker exec roteador nginx -s reload
echo "Roteador ajustado: estavel ${1}, canario ${2}."
```

O *script* valida que cada atributo é `weight=N` ou `fora`. O comando `sed` preenche o modelo, o arquivo é copiado para o contêiner `roteador` com `docker cp`, validado com `nginx -t` e aplicado com `nginx -s reload`. O valor `fora` apaga a linha do destino, o que permite remover um canário cujo contêiner já parou, pois o NGINX não consegue validar um *upstream* com nome que deixou de ser resolvido.

### Distribuição e amostragem

O *job* envia 10 por cento das requisições ao canário e só inicia a amostragem depois que o roteador estabiliza.

Arquivo completo: [`.github/workflows/11-canario.yml`, linhas 138 a 162](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/11-canario.yml#L138-L162).

```yaml
      - name: Enviar 10 por cento das requisições ao canário
        run: |
          cenarios/11-canario/ajustar-pesos.sh weight=9 weight=1
          # Os processos antigos do NGINX encerram aos poucos e respondem 404 por instantes.
          # A amostragem só começa depois de dez respostas seguidas com sucesso.
      # ...
      - name: Gerar 200 requisições pelo roteador
        run: |
          for _ in $(seq 1 200); do
            if cor=$(curl -fsS --max-time 5 http://127.0.0.1:8081/api/v1/versao 2>/dev/null | jq -er .cor); then
              echo "$cor"
            else
              echo erro
            fi
          done > "$RUNNER_TEMP/amostras.txt"
          sort "$RUNNER_TEMP/amostras.txt" | uniq -c
```

A chamada `ajustar-pesos.sh weight=9 weight=1` grava o *upstream* ponderado de 9 para 1. Como os processos antigos do NGINX encerram aos poucos e respondem 404 por instantes, o passo só termina depois de dez respostas seguidas com sucesso, conforme o laço que segue a chamada. Em seguida o *workflow* gera 200 requisições a `GET /api/v1/versao` pelo roteador e grava uma linha por requisição, com a cor informada pela API ou a palavra `erro` quando a requisição falha. Com pesos 9 e 1 a ordem fixa produz 20 requisições ao canário, que correspondem à proporção de 0,10.

### Taxa de erro lida das métricas

Depois da amostragem, o passo `Ler no Prometheus a taxa de erro do canário` chama o programa `taxa_erro.py` do cenário 18. Ele soma no Prometheus as requisições a `/api/v1/versao` com o rótulo `app_color="canario"` e as que responderam 5xx. O passo reprova quando a taxa passa de 5 por cento ou quando as métricas registram menos de 10 requisições do canário. O segundo caso impede que uma versão sem instrumentação, que não emite métricas, seja promovida por falta de dados. A opção `--assentar 12` espera a última exportação da API, feita a cada 5 segundos, e a leitura seguinte do Prometheus, também a cada 5 segundos.

A taxa lida das métricas é a medição que a própria aplicação produz, e não depende de o *workflow* conseguir observar o erro de fora. Em um sistema real a amostra com `curl` deixa de existir e o tráfego dos usuários alimenta as mesmas métricas. A página do cenário 18 descreve a instrumentação, as consultas PromQL e os testes da decisão com dados de exemplo.

### Análise da proporção e dos erros

A função central do programa `analisar.py` reprova em três casos.

Arquivo completo: [`cenarios/11-canario/analisar.py`, linhas 16 a 41](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/11-canario/analisar.py#L16-L41).

```python
def analisar(cores: list[str], erros: int, peso_esperado: float, tolerancia: float) -> dict:
    """Reprova sem amostras, com qualquer erro ou com proporção fora da tolerância."""
    if not cores:
        return {"proporcao_canario": 0.0, "aprovado": False, "motivo": "sem amostras para analisar"}
    proporcao = cores.count(COR_CANARIO) / len(cores)
    if erros > 0:
        return {
            "proporcao_canario": proporcao,
            "aprovado": False,
            "motivo": f"{erros} erro(s) nas requisições, e qualquer erro reprova o canário",
        }
    desvio = abs(proporcao - peso_esperado)
    if desvio > tolerancia:
    # ...
    return {
        "proporcao_canario": proporcao,
        "aprovado": True,
        "motivo": f"proporção do canário {proporcao:.3f} dentro de {peso_esperado:.3f} ± {tolerancia:.3f} e sem erros",
    }
```

Os três casos de reprovação são a ausência de amostras, a presença de qualquer erro e uma proporção do canário que difere do peso esperado por mais que a tolerância. O programa sai com código 1 quando reprova e o passo `analisar.py --peso 0.10 --tolerancia 0.06` herda esse código. A tolerância de 0,06 cobre a variação de um balanceador real, que sorteia o destino de cada requisição entre as versões.

Os testes de `tests/pipelines/test_analisar_canario.py` exercitam a função com listas de cores montadas em memória.

Arquivo completo: [`tests/pipelines/test_analisar_canario.py`, linhas 15 a 22](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/tests/pipelines/test_analisar_canario.py#L15-L22).

```python
def _cores(canario: int, total: int) -> list[str]:
    return ["canario"] * canario + ["estavel"] * (total - canario)


def test_proporcao_dentro_da_tolerancia_aprova():
    r = analisar(_cores(20, 200), erros=0, peso_esperado=0.10, tolerancia=0.06)
    assert r["aprovado"] is True
    assert r["proporcao_canario"] == 0.10
```

O auxiliar monta uma amostra de 200 itens com 20 do canário e o teste confirma a aprovação com a proporção exata de 0,10. Os testes seguintes do mesmo arquivo cobrem a proporção fora da tolerância, a presença de um erro e a lista vazia, que reprovam a análise.

### Promoção e remoção

Arquivo completo: [`.github/workflows/11-canario.yml`, linhas 163 a 185](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/11-canario.yml#L163-L185).

```yaml
      - name: Ler no Prometheus a taxa de erro do canário
        run: >-
          python3 cenarios/18-observabilidade/taxa_erro.py
          --filtro 'app_color="canario"' --limite 0.05 --minimo 10 --aguardar 60 --assentar 12
      - name: Analisar a proporção do canário e os erros
        run: python3 cenarios/11-canario/analisar.py --peso 0.10 --tolerancia 0.06 < "$RUNNER_TEMP/amostras.txt"
      - name: Promover o canário a 100 por cento do tráfego
        run: |
          cenarios/11-canario/ajustar-pesos.sh fora weight=1
          for _ in $(seq 1 15); do
            unicas=$(for _ in $(seq 1 20); do
              curl -fsS --max-time 5 http://127.0.0.1:8081/api/v1/versao | jq -r .cor
            done | sort -u | tr '\n' ' ')
            if [ "$unicas" = "canario " ]; then
              echo "Todo o tráfego está no canário."
              exit 0
            fi
            sleep 2
          done
          echo "::error::Depois da promoção o roteador ainda devolve: ${unicas}"
          exit 1
      - name: Avançar a tag producao para a imagem do canário
        run: cenarios/08-artefato-unico/promover-tag.sh "${REGISTRO}-api" "$DIGEST_CANARIO" producao
```

Se as duas análises aprovam, `ajustar-pesos.sh fora weight=1` apaga a versão estável do *upstream*. O laço seguinte repete a consulta até que as respostas contenham somente a cor `canario`. Só então o passo seguinte chama `promover-tag.sh` do cenário 08 e aponta a *tag* `producao` para o *digest* do canário, de modo que um lançamento reprovado nunca altera a *tag*.

Arquivo completo: [`.github/workflows/11-canario.yml`, linhas 186 a 202](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/11-canario.yml#L186-L202).

```yaml
      - name: Remover o canário e manter a versão estável
        if: failure()
        run: |
          docker compose -f cenarios/11-canario/compose.yml logs canario roteador
          cenarios/11-canario/ajustar-pesos.sh weight=1 fora
          for _ in $(seq 1 15); do
            unicas=$(for _ in $(seq 1 20); do
              curl -fsS --max-time 5 http://127.0.0.1:8081/api/v1/versao | jq -r .cor
            done | sort -u | tr '\n' ' ')
            if [ "$unicas" = "estavel " ]; then
              echo "::warning::Canário removido: o tráfego voltou para a versão estável e a tag producao não mudou."
              exit 0
            fi
            sleep 2
          done
          echo "::error::Depois da remoção o roteador ainda devolve: ${unicas}"
          exit 1
```

O passo com condição de falha executa quando qualquer passo anterior falhou, mostra os *logs* dos contêineres e devolve todo o tráfego à versão estável com o *script* de pesos. Depois confere que todas as respostas voltam a vir da versão estável e termina o *job* como reprovado, porque o lançamento não foi concluído. O último passo roda sempre e remove contêineres e volumes ao fim de cada execução do cenário 11.

O estado do canário não persiste entre execuções, pois cada execução sobe contêineres novos em um *runner* descartável. Os pesos 9 e 1 e a promoção valem apenas durante a execução. Em um ambiente real o roteador permanece ativo entre as execuções e guarda o estado.

### Arquivos do cenário

| Arquivo | Papel |
| --- | --- |
| [`.github/workflows/11-canario.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/11-canario.yml) | *Workflow* de lançamento canário com análise e remoção. |
| [`cenarios/11-canario/compose.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/11-canario/compose.yml) | Versão estável pela *tag* `producao`, canário pela *tag* `homologacao`, roteador e inclusão da pilha de observabilidade. |
| [`cenarios/18-observabilidade/taxa_erro.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/18-observabilidade/taxa_erro.py) | Programa do cenário 18 que lê a taxa de erro do canário no Prometheus. |
| [`cenarios/08-artefato-unico/conferir-digest.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/08-artefato-unico/conferir-digest.sh) | *Script* do cenário 08 que confere o *digest* de cada versão. |
| [`cenarios/08-artefato-unico/promover-tag.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/08-artefato-unico/promover-tag.sh) | *Script* do cenário 08 que avança a *tag* `producao`. |
| [`cenarios/11-canario/nginx.conf.tmpl`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/11-canario/nginx.conf.tmpl) | Modelo do *upstream* ponderado. |
| [`cenarios/11-canario/ajustar-pesos.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/11-canario/ajustar-pesos.sh) | *Script* que regrava os pesos e recarrega o NGINX. |
| [`cenarios/11-canario/analisar.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/11-canario/analisar.py) | Análise da proporção e dos erros da amostra. |
| [`tests/pipelines/test_analisar_canario.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/tests/pipelines/test_analisar_canario.py) | Testes da função de análise. |
| [`tests/pipelines/test_10_11_implantacao.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/tests/pipelines/test_10_11_implantacao.py) | Testes estruturais dos *workflows* 10 e 11. |

## Como executar

1. Garanta que a versão canário está na *tag* `homologacao` e que a imagem dela foi compilada de um *commit* que já contém a instrumentação do cenário 18. Uma imagem anterior não emite métricas e o passo da taxa de erro reprova por falta de dados. Depois de um *push* no `main`, o cenário 09 implanta o *commit* e move as *tags* `homologacao` e `producao` para ele. Para que as versões sejam diferentes, devolva `producao` a um *commit* anterior com `gh workflow run 08-artefato.yml -f sha=<sha7-estavel> -f ambiente=producao`.
2. Dispare o lançamento com `gh workflow run 11-canario.yml -f sha=<sha7-canario>` e acompanhe com `gh run watch`. O resultado esperado é o job `implantar` verde, com 20 respostas `canario` e 180 respostas `estavel` na amostra, seguidas da promoção e do avanço da *tag* `producao` para a imagem do canário.
3. Para ver a remoção do canário, dispare com a entrada adicional `-f forcar_erros=true`. Cerca de metade das 20 requisições ao canário responde 500, a amostra passa a conter linhas `erro` e o passo da taxa de erro reprova com uma taxa perto de 50 por cento, acima do limite de 5 por cento. O passo de remoção aparece como executado, a *tag* `producao` continua na versão estável e o job termina como reprovado.
4. Para exercitar a análise sem Docker, execute `printf 'canario\nestavel\n' | python3 cenarios/11-canario/analisar.py --peso 0.5 --tolerancia 0.1`. O programa imprime o resultado em JSON e o código de saída informa a decisão.
5. Execute `python -m pytest tests/pipelines/test_analisar_canario.py` para ver os casos de aprovação e de reprovação da análise.

## Como levar a prática a um sistema existente

1. Escolha as medições que decidem a promoção. Este repositório usa a taxa de erro lida das métricas, a proporção e a contagem de erros da amostra porque a API é mínima. Em um sistema real acrescentam-se latência, taxa de erros por rota e indicadores de negócio, comparados entre canário e versão estável.
2. Defina a fração inicial e o tempo de observação com base no volume de tráfego. Frações pequenas exigem tempo suficiente para que a amostra tenha significado estatístico.
3. Use um roteador que permita pesos por configuração. Servem a esse papel um balanceador de carga em nuvem, uma malha de serviços ou um *ingress* de Kubernetes. Automatize a mudança de pesos na esteira.
4. Faça a versão estável e o canário partirem das *tags* de produção e de homologação e só avance a *tag* de produção depois da promoção completa, como no cenário 10.
5. Automatize a remoção do canário em falha, de modo que a volta ao estado anterior não dependa de uma pessoa. Aumente a fração em etapas de 10, 25, 50 e 100 por cento quando o risco justificar.
6. Garanta que as duas versões convivam com o mesmo banco de dados e com as mesmas mensagens, como no cenário 10.

## Nível C3DM e fontes

O repositório agrupa o cenário no nível Avançado, que corresponde ao nível Avançado do domínio de implantação do modelo, dedicado à implantação sem parada. A página da [trilha](../../docs/trilha.md) explica como o agrupamento do repositório se relaciona com os níveis do modelo.

As fontes são a descrição do padrão *CanaryRelease* de Danilo Sato, publicada por Martin Fowler (https://martinfowler.com/bliki/CanaryRelease.html), a documentação do NGINX sobre o módulo `upstream` e a diretiva `weight` (https://nginx.org/en/docs/http/ngx_http_upstream_module.html) e o capítulo sobre implantação do livro *Continuous Delivery*, de Humble e Farley. A referência do livro está na [bibliografia](../../docs/referencia/bibliografia.md).
