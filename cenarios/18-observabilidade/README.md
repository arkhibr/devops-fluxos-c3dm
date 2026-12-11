# Observabilidade mínima com OpenTelemetry

## Problema que a prática resolve

Os cenários 10 e 11 colocam uma versão nova em produção, embora até aqui a esteira só saiba se ela funciona pelo que um laço de `curl` consegue observar. Sem registros e medições emitidos pela própria aplicação, uma equipe não sabe quantas requisições falharam, qual rota ficou lenta ou o que aconteceu em uma requisição específica. A observabilidade é a capacidade de responder a essas perguntas a partir dos sinais que o sistema emite. Nos três sinais clássicos, os *logs* registram eventos e as métricas contam e medem grandezas ao longo do tempo, enquanto os *traces* seguem uma requisição pelos componentes que ela atravessa.

O OpenTelemetry é o padrão aberto da CNCF para produzir e transportar esses três sinais. A aplicação é instrumentada uma vez e envia os sinais pelo protocolo OTLP a um coletor. O coletor decide para onde cada sinal vai. Trocar o destino, por exemplo de ferramentas locais para a AWS, muda só a configuração do coletor e não o código da aplicação. Este cenário instrumenta a API .NET, sobe uma pilha local com o coletor, o Prometheus e o Jaeger e faz o canário do cenário 11 decidir a promoção pela taxa de erro lida das métricas.

## Workflow do cenário

O *workflow* `18-observabilidade.yml` roda em *pull requests* e em *pushes* na `main` que alteram a API ou a pasta do cenário. Ele também roda por `workflow_dispatch`. A única permissão é `contents: read`. Ele compila a imagem da API a partir do código sem passar pelo registro e sobe a pilha com o arquivo `compose.api.yml`. A variável `TAXA_ERRO` vale `0.2`, de modo que uma em cada cinco requisições a `/api/v1/versao` responde 500 e as métricas têm erros a contar. A Figura 1 mostra os componentes da pilha e o caminho percorrido por cada sinal até a decisão do canário.

![A API envia logs, métricas e traces ao coletor do OpenTelemetry pelo protocolo OTLP. O coletor distribui os sinais para a própria saída, para o Jaeger e para o Prometheus. O script taxa_erro.py consulta o Prometheus e aprova ou reprova a versão pela taxa de erro.](../../docs/assets/images/c18-sinais-opentelemetry.svg)

*Figura 1 — Caminho dos sinais do OpenTelemetry e decisão pela taxa de erro. Fonte: elaboração própria.*

### Instrumentação da API

O arquivo `apps/api/Api/Observabilidade.cs` registra os três sinais com os pacotes `OpenTelemetry.Extensions.Hosting`, `OpenTelemetry.Instrumentation.AspNetCore` e `OpenTelemetry.Exporter.OpenTelemetryProtocol`.

- **Logs estruturados.** O `AddJsonConsole` grava cada evento como uma linha JSON com nível, categoria, mensagem e campos nomeados. Os escopos trazem o `TraceId` e o `SpanId`, o que liga cada linha de *log* ao *trace* da requisição.
- **Métricas.** A instrumentação do ASP.NET Core emite o histograma `http.server.request.duration`, com a rota, o método e o código de resposta de cada requisição.
- **Traces.** Cada requisição recebida gera um *span* com a rota e o código de resposta.
- **Recurso.** Todos os sinais carregam o nome do serviço `c3dm-api`, a versão de `APP_VERSION`, a cor de `APP_COLOR` no atributo `app.color` e o ambiente de `APP_ENV`.

O envio ao coletor só é ligado quando a variável `OTEL_EXPORTER_OTLP_ENDPOINT` existe. Sem ela, a API roda como antes, o que mantém os testes do cenário 03 e o cenário 07 independentes da pilha. A variável `OTEL_METRIC_EXPORT_INTERVAL` vale `5000` nos arquivos Compose, para que as métricas cheguem ao coletor a cada 5 segundos em vez do padrão de 60.

A variável `APP_TAXA_ERRO`, entre 0 e 1, faz essa fração das requisições a `/api/v1/versao` responder 500. É uma injeção de falha didática, que permite ver o erro nas métricas e no canário sem alterar o código. O padrão é 0 e um valor fora do intervalo impede a API de iniciar.

### Pilha local

| Serviço | Imagem | Papel |
| --- | --- | --- |
| `coletor` | `otel/opentelemetry-collector-contrib:0.166.0` | Recebe OTLP nas portas 4317 e 4318 e entrega métricas ao Prometheus, *traces* ao Jaeger e *logs* à própria saída. |
| `prometheus` | `prom/prometheus:v3.16.0` | Lê as métricas que o coletor expõe na porta 8889 a cada 5 segundos. Interface em `http://127.0.0.1:9090`. |
| `jaeger` | `jaegertracing/jaeger:2.23.0` | Guarda os *traces* em memória. Interface em `http://127.0.0.1:16686`. |

O coletor transforma `app.color` no rótulo `app_color` das métricas. A contagem de requisições aparece no Prometheus como `http_server_request_duration_seconds_count`.

### Leitura da taxa de erro

O programa `taxa_erro.py` consulta o Prometheus e devolve um JSON com o total de requisições, os erros, a taxa e a decisão. As consultas são as seguintes, com o filtro opcional de rótulos antes da rota.

```promql
sum(http_server_request_duration_seconds_count{app_color="canario",http_route="/api/v1/versao"})
sum(http_server_request_duration_seconds_count{app_color="canario",http_route="/api/v1/versao",http_response_status_code=~"5.."})
```

A decisão reprova a versão quando a taxa passa do limite e também quando as métricas registram menos requisições que o mínimo. O segundo caso evita aprovar uma versão só porque ela não emitiu métricas. Como a API exporta em intervalos e o Prometheus lê em outro intervalo, o programa repete a consulta até o mínimo aparecer ou o tempo de `--aguardar` acabar. A opção `--assentar` espera mais alguns segundos depois do mínimo e lê de novo, para incluir a última exportação.

### Passos do workflow

1. Sobe a API e a pilha e espera `/health` responder.
2. Gera 200 requisições a `/api/v1/versao` e conta as respostas 500 vistas pelo cliente.
3. Lê a taxa de erro com limite de 50 por cento e exige que as métricas registrem ao menos as 200 requisições e os erros que o cliente viu.
4. Roda o mesmo programa com limite de 5 por cento e exige que ele reprove, o que comprova que a decisão funciona nos dois sentidos.
5. Confere que o Jaeger recebeu *traces* do serviço `c3dm-api`.
6. Confere que a linha de *log* da falha injetada é JSON com nível `Warning` e com o `TraceId`. Confere também que o coletor recebeu os *logs* enviados pela API.
7. Valida o arquivo `coletor-aws.yaml` com o comando `validate` do coletor, sem credenciais nem conta AWS.

### Uso no canário do cenário 11

Os arquivos Compose dos cenários 10 e 11 incluem a pilha com `include:` e apontam as versões da API para o coletor. No cenário 11, o passo `Ler no Prometheus a taxa de erro do canário` roda antes da análise de proporção.

```yaml
      - name: Ler no Prometheus a taxa de erro do canário
        run: >-
          python3 cenarios/18-observabilidade/taxa_erro.py
          --filtro 'app_color="canario"' --limite 0.05 --minimo 10 --aguardar 60 --assentar 12
```

Com a entrada `forcar_erros`, o canário sobe com `APP_TAXA_ERRO=0.5`. A taxa lida das métricas fica então perto de 50 por cento, o que leva à remoção do canário. A imagem da *tag* `homologacao` precisa ter sido compilada de um *commit* que já contém esta instrumentação. Uma imagem anterior não emite métricas, de modo que a análise reprova por falta de dados.

### Arquivos do cenário

| Arquivo | Papel |
| --- | --- |
| [`.github/workflows/18-observabilidade.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/18-observabilidade.yml) | *Workflow* que sobe a pilha e verifica os três sinais. |
| [`apps/api/Api/Observabilidade.cs`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/apps/api/Api/Observabilidade.cs) | Registro do OpenTelemetry, dos *logs* JSON e da injeção de falha. |
| [`cenarios/18-observabilidade/compose.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/18-observabilidade/compose.yml) | Pilha com coletor, Prometheus e Jaeger, incluída pelos cenários 10 e 11. |
| [`cenarios/18-observabilidade/compose.api.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/18-observabilidade/compose.api.yml) | API compilada do código e ligada à pilha. |
| [`cenarios/18-observabilidade/coletor.yaml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/18-observabilidade/coletor.yaml) | Configuração do coletor para a execução local. |
| [`cenarios/18-observabilidade/coletor-aws.yaml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/18-observabilidade/coletor-aws.yaml) | Configuração do coletor para CloudWatch e X-Ray. |
| [`cenarios/18-observabilidade/prometheus.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/18-observabilidade/prometheus.yml) | Coleta das métricas expostas pelo coletor. |
| [`cenarios/18-observabilidade/taxa_erro.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/18-observabilidade/taxa_erro.py) | Consulta ao Prometheus e decisão pela taxa de erro. |
| [`tests/pipelines/test_18_observabilidade.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/tests/pipelines/test_18_observabilidade.py) | Testes da decisão com dados de exemplo e da ligação com os cenários 10 e 11. |

## Como executar

1. Com Docker e Docker Compose 2.20 ou posterior, suba a API e a pilha com `TAXA_ERRO=0.2 docker compose -f cenarios/18-observabilidade/compose.api.yml up -d --build`.
2. Gere tráfego com `for i in $(seq 1 100); do curl -s -o /dev/null http://127.0.0.1:8080/api/v1/versao; done`.
3. Leia a taxa de erro com `python3 cenarios/18-observabilidade/taxa_erro.py --limite 0.05`. O resultado esperado é um JSON com cerca de 20 por cento de erros e `"aprovado": false`, com código de saída 1. Com `--limite 0.5` a decisão aprova.
4. Abra `http://127.0.0.1:9090` e consulte `http_server_request_duration_seconds_count` para ver as séries por rota e código de resposta.
5. Abra `http://127.0.0.1:16686`, escolha o serviço `c3dm-api` e abra um *trace* com erro. Compare o identificador do *trace* com o campo `TraceId` da linha de *log* mostrada por `docker compose -f cenarios/18-observabilidade/compose.api.yml logs api`.
6. Remova tudo com `docker compose -f cenarios/18-observabilidade/compose.api.yml down -v`.
7. Rode `python -m pytest tests/pipelines/test_18_observabilidade.py` para ver os testes da decisão com dados de exemplo.

## Como levar a prática a um sistema existente

1. Instrumente a aplicação com o SDK do OpenTelemetry da linguagem dela e com as bibliotecas de instrumentação do *framework* *web* e dos clientes de banco e de HTTP. Defina `service.name` e `service.version` no recurso, porque é por eles que os sinais são filtrados.
2. Faça os *logs* saírem em formato estruturado e com o identificador do *trace*. A correlação entre *log* e *trace* é o que encurta a investigação de um erro.
3. Envie os sinais a um coletor e não direto ao destino. A aplicação conhece só o endereço OTLP, enquanto a escolha da ferramenta fica na configuração do coletor.
4. Use como critério automático nas implantações progressivas uma métrica de saúde por serviço, como a taxa de respostas 5xx. Defina antes o limite e o mínimo de requisições. Sem mínimo, uma versão que não recebeu tráfego ou não emite métricas seria aprovada.
5. Para levar o coletor à AWS, troque a imagem pela distribuição ADOT, publicada como `public.ecr.aws/aws-observability/aws-otel-collector`. Depois disso, aplique a configuração `coletor-aws.yaml`. Nela as métricas vão ao CloudWatch no formato EMF, os *traces* vão ao X-Ray e os *logs* ao CloudWatch Logs. A API continua igual e só muda o valor de `OTEL_EXPORTER_OTLP_ENDPOINT`, que passa a apontar para o coletor da AWS. No ECS, o coletor roda como contêiner auxiliar da mesma tarefa, de modo que a API usa `http://localhost:4317`. No EKS, ele roda como *DaemonSet* ou *sidecar*. A região vem da variável `AWS_REGION` e as credenciais vêm da função IAM da tarefa ou do *pod*, que precisa das permissões de escrita no CloudWatch, no CloudWatch Logs e no X-Ray. Nenhuma chave de acesso entra no arquivo.
6. Com as métricas no CloudWatch, a decisão do canário passa a consultar o CloudWatch em vez do Prometheus, ou usa os alarmes do CloudWatch na reversão automática do CodeDeploy. O critério continua sendo a taxa de erro abaixo do limite com um mínimo de requisições.

## Fase de adoção e fontes

O cenário pertence à fase 5 da [trilha](../../docs/trilha.md), chamada Liberação progressiva, ao lado dos cenários 10 e 11. Ele exercita a capacidade *Monitoring and observability* do DORA, que trata do monitoramento e da observabilidade, porque a aplicação passa a emitir os três sinais por um padrão aberto. No OWASP DSOMM, o cenário corresponde à atividade *Simple application metrics*, que trata das métricas simples da aplicação e fica no nível 1. Ele também corresponde à atividade *Centralized application logging*, que trata do registro centralizado dos *logs* da aplicação e fica no nível 2. Na execução local os *logs* chegam apenas à saída do próprio coletor, de modo que a centralização prevista nessa atividade só ocorre no caminho para o CloudWatch Logs configurado em `coletor-aws.yaml`. A taxa de erro lida do Prometheus é a medida que o canário do [cenário 11](../../docs/cenarios/11.md) usa para decidir a promoção de uma versão.

A especificação e a documentação do OpenTelemetry estão em https://opentelemetry.io/docs/. As convenções semânticas das métricas HTTP, que definem `http.server.request.duration`, estão em https://opentelemetry.io/docs/specs/semconv/http/http-metrics/. A distribuição ADOT e os exportadores para CloudWatch e X-Ray estão descritos em https://aws-otel.github.io/docs/introduction. A página de [métricas](../../docs/referencia/metricas.md) e a [bibliografia](../../docs/referencia/bibliografia.md) trazem as demais referências do roteiro. A página [Modelos de referência](../../docs/modelos-de-referencia.md) descreve o DORA e o OWASP DSOMM e explica o critério usado em cada fase da trilha.
