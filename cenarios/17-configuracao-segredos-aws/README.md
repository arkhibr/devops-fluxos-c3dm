# Configuração e segredos da AWS com SSM Parameter Store e Secrets Manager

## Problema que a prática resolve

No [cenário 09](../../docs/cenarios/09.md), a configuração de cada ambiente fica no próprio GitHub. A variável `APP_ENV` é uma *variable* do *environment* e o `TOKEN_DEMONSTRACAO` é um *secret*. A esteira lê esses valores e os entrega ao contêiner como variáveis de ambiente, modelo que funciona enquanto a esteira é a única a implantar. Em uma nuvem, a própria plataforma também reinicia, escala e recria a aplicação sem passar pela esteira. Se a configuração mora no GitHub, cada reinício depende de alguém repassar os valores. Além disso, o segredo passa pela esteira, pelo arquivo do Compose e pelo ambiente do processo. Qualquer um desses três pontos pode expor o valor do segredo em um log.

Na AWS, a configuração fica junto da aplicação, em dois serviços gerenciados. O **SSM Parameter Store** guarda parâmetros organizados em caminhos, como `/c3dm-exemplo/homologacao/app_env`. O **Secrets Manager** guarda segredos cifrados, com histórico de versões e rotação. A aplicação recebe apenas onde procurar e busca os valores ao subir, com a permissão do papel do IAM que a executa. Com isso a esteira deixa de transportar valores sensíveis e a troca do token passa a ser uma operação na AWS, sem novo *deploy* da configuração.

Este cenário mostra esse modelo sem conta AWS, sem custo e sem segredo externo. Ele usa o mesmo emulador e a mesma estrutura Terraform do [cenário 15](../../docs/cenarios/15.md). O Moto roda como contêiner de serviço no *runner* e o Terraform cria nele os parâmetros e os segredos. A API, construída no próprio *job*, lê a configuração do emulador.

## Workflow do cenário

O *workflow* `17-configuracao-segredos.yml` roda em *pull requests* e em *pushes* na `main` que alteram a pasta do cenário, o módulo Terraform do cenário 15 ou a API, além de aceitar execução manual. O único *job*, chamado `ambiente`, roda uma vez para `homologacao` e outra para `producao` por meio de uma matriz. Em cada execução, o *job* usa um emulador próprio para criar a infraestrutura e gravar um token novo. Depois ele sobe a API e confere o resultado.

![Passos do job ambiente, do terraform apply ao conferir-api.sh. O Terraform cria o parâmetro e o segredo no emulador e o gravar-token.sh grava o token. A API lê o SSM Parameter Store e o Secrets Manager ao subir.](../../docs/assets/images/c17-configuracao-segredos.svg)

*Figura 1 — Configuração e segredo lidos pela API no SSM Parameter Store e no Secrets Manager. Fonte: elaboração própria.*

### Comparação com o cenário 09

| Aspecto | Cenário 09, *environments* do GitHub | Cenário 17, SSM e Secrets Manager |
| --- | --- | --- |
| Onde fica `APP_ENV` | *Variable* do *environment* no GitHub | Parâmetro `/c3dm-exemplo/<ambiente>/app_env` no SSM |
| Onde fica o token | *Secret* `TOKEN_DEMONSTRACAO` do *environment* | Segredo `c3dm-exemplo/<ambiente>/token_demonstracao` no Secrets Manager |
| Quem cria a estrutura | Script `configurar-ambientes.sh`, com `gh api` | Terraform, revisado no *pull request* |
| Quem grava o valor do segredo | `gh secret set`, pela entrada padrão | `gravar-token.sh`, com `aws secretsmanager put-secret-value` pela entrada padrão |
| Quem lê os valores | A esteira, por `${{ vars.* }}` e `${{ secrets.* }}` | A própria API, ao subir |
| O que o contêiner recebe | Os valores, como variáveis de ambiente | Só o caminho do SSM e o nome do segredo |
| Quem pode ler o segredo | Quem edita os *workflows* do repositório | Quem tem permissão no IAM sobre aquele segredo |
| Trocar o token | Novo `gh secret set` e nova execução da esteira | Nova versão do segredo e reinício da aplicação |
| Proteção do ambiente | Revisores e política de ramos do *environment* | Fora do escopo aqui. Na conta real, o papel do IAM de cada ambiente |
| Custo e conta | Só o GitHub | Na AWS real, cobrança por segredo e por chamada. Aqui, o emulador |

Os dois modelos não são excludentes. Em uma conta real, a esteira continua usando um *environment* do GitHub para aprovar a implantação e para obter por OIDC o papel do IAM daquele ambiente. O que sai do GitHub são os valores de configuração da aplicação.

### Infraestrutura descrita

O código fica em `infra/` e repete a forma do cenário 15. A raiz chama o módulo `ambiente` do cenário 15 para cada nome da variável `ambientes`, o que cria o *bucket* do *front-end* e os parâmetros `app_env` e `bucket_web` no SSM. Em seguida, a raiz acrescenta um segredo por ambiente, de modo que os dois ambientes somam 14 recursos.

Arquivo completo: [`cenarios/17-configuracao-segredos-aws/infra/main.tf`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/17-configuracao-segredos-aws/infra/main.tf).

```hcl
module "ambiente" {
  source   = "../../15-infraestrutura-como-codigo/infra/modulos/ambiente"
  for_each = var.ambientes

  prefixo  = var.prefixo
  ambiente = each.key
}

resource "aws_secretsmanager_secret" "token_demonstracao" {
  for_each = var.ambientes

  name        = "${var.prefixo}/${each.key}/token_demonstracao"
  description = "Token de demonstração lido pela API do ambiente ${each.key}."
  # ...
}
```

O Terraform cria apenas o segredo, sem nenhum valor gravado nele. O arquivo de estado do Terraform guarda em texto puro tudo o que ele escreve, de modo que um `aws_secretsmanager_secret_version` com o token deixaria o token no estado e no plano. O valor é gravado depois pelo *script* `gravar-token.sh`, que gera 20 *bytes* aleatórios com `openssl` e os envia pela entrada padrão. Como o valor chega pela entrada padrão, o token não aparece em argumento de comando, no terminal nem no log.

```bash
openssl rand -hex 20 | tr -d '\n' \
  | aws secretsmanager put-secret-value --secret-id "$segredo" \
      --secret-string file:///dev/stdin --query VersionId --output text
```

O `tr -d '\n'` é necessário porque o `openssl` termina a saída com uma quebra de linha, que passaria a fazer parte do segredo.

### Como a API lê a configuração

A API usa o pacote oficial [`Amazon.Extensions.Configuration.SystemsManager`](https://github.com/aws/aws-dotnet-extensions-configuration), que transforma parâmetros do SSM em configuração do ASP.NET Core. O código fica em `apps/api/Api/ConfiguracaoAws.cs` e só age quando recebe as variáveis `AWS_SSM_CAMINHO` e `AWS_SEGREDO_TOKEN`. Sem elas, a API se comporta como nos cenários 09 a 11.

Arquivo completo: [`apps/api/Api/ConfiguracaoAws.cs`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/apps/api/Api/ConfiguracaoAws.cs).

```csharp
var caminho = configuracao["AWS_SSM_CAMINHO"];
if (!string.IsNullOrWhiteSpace(caminho))
{
    configuracao.AddSystemsManager(caminho);
}

var segredo = configuracao["AWS_SEGREDO_TOKEN"];
if (!string.IsNullOrWhiteSpace(segredo))
{
    configuracao.AddSystemsManager(fonte =>
    {
        fonte.Path = PrefixoSecretsManager + segredo;
        fonte.ParameterProcessor = new ProcessadorToken();
    });
}
```

O caminho `/c3dm-exemplo/homologacao/` traz o parâmetro `app_env` como a chave `app_env`. Como as chaves de configuração do .NET não diferenciam maiúsculas de minúsculas, o endpoint `/api/v1/versao` continua lendo `APP_ENV`, sem nenhuma mudança. O segredo é lido pelo prefixo `/aws/reference/secretsmanager/`, pelo qual o SSM entrega segredos do Secrets Manager. O `ProcessadorToken` grava o valor na chave `APP_TOKEN_DEMONSTRACAO`, a mesma que o cenário 09 usa. Assim, a aplicação não sabe de onde o valor veio, porque entre o cenário 09 e o cenário 17 muda apenas a origem da configuração.

As duas fontes são obrigatórias. Se o emulador ou a AWS não responderem, ou se o parâmetro ou o segredo não existirem, a API não sobe e o erro aparece no log do contêiner. Subir com configuração incompleta seria pior, porque a falha só apareceria na primeira requisição.

### Uso do token sem expô-lo

Para mostrar que o token chegou à API sem devolvê-lo em nenhuma resposta, a API ganhou o endpoint `/api/v1/acesso`. Ele responde 200 só quando o cabeçalho `X-Token-Demonstracao` traz o mesmo valor do token, 401 quando traz outro e 503 quando a API não tem token configurado. A comparação usa `CryptographicOperations.FixedTimeEquals` sobre o *hash* dos dois valores e leva o mesmo tempo para qualquer entrada, o que impede descobrir o token pela medida do tempo de resposta.

### O que o contêiner recebe

O arquivo `compose.yml` não tem nenhum valor do ambiente, porque o contêiner recebe apenas o caminho do SSM, o nome do segredo e a região. Por usar o emulador, ele recebe também o endereço do Moto e credenciais fictícias.

Arquivo completo: [`cenarios/17-configuracao-segredos-aws/compose.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/17-configuracao-segredos-aws/compose.yml).

```yaml
    environment:
      ASPNETCORE_HTTP_PORTS: "8080"
      AWS_SSM_CAMINHO: /${PREFIXO:?defina PREFIXO}/${AMBIENTE:?defina AMBIENTE com homologacao ou producao}/
      AWS_SEGREDO_TOKEN: ${PREFIXO}/${AMBIENTE}/token_demonstracao
      AWS_REGION: ${AWS_REGION:?defina AWS_REGION}
      AWS_ENDPOINT_URL: ${AWS_ENDPOINT_URL:?defina AWS_ENDPOINT_URL com o endereço do emulador}
      AWS__AuthenticationRegion: ${AWS_REGION}
```

A variável `AWS__AuthenticationRegion` só é necessária com o emulador. Quando o endereço das APIs é trocado por `AWS_ENDPOINT_URL`, o SDK da AWS para .NET assina as chamadas como `us-east-1`. Sem essa variável, o Moto procuraria os parâmetros na região errada, porque separa os dados por região. O contêiner usa a rede do *host* configurada com `network_mode: host` para alcançar o Moto em `localhost:5000`, da mesma forma que os passos do *job*.

### Conferência

O *script* `conferir-api.sh` confere três coisas contra a API em execução.

1. O endpoint `/api/v1/versao` devolve o ambiente gravado no SSM, que precisa ser o mesmo ambiente da matriz.
2. O endpoint `/api/v1/acesso` aceita o token lido do Secrets Manager e recusa outro valor.
3. O token não aparece no log do contêiner.

Para usar o token na verificação, o *script* precisa lê-lo. Antes de qualquer uso, ele registra o valor com `::add-mask::`, comando que faz o *runner* trocar o valor por `***` em todo o log da execução.

### Limites do emulador

O Moto não avalia permissões do IAM. Neste cenário qualquer chamada lê qualquer segredo, de modo que o isolamento entre homologação e produção não é demonstrado. Na conta real, esse isolamento é o ganho principal do modelo. A seção sobre sistemas existentes mostra a política que o garante. O Moto também não cifra os segredos com KMS e não executa rotação. Cada execução cria tudo do zero, como no cenário 15, de modo que o cenário não mostra a troca do token com a aplicação já em execução.

### Arquivos do cenário

| Arquivo | Papel |
| --- | --- |
| [`.github/workflows/17-configuracao-segredos.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/17-configuracao-segredos.yml) | *Workflow* com um *job* por ambiente: infraestrutura, token, API e conferência. |
| [`cenarios/17-configuracao-segredos-aws/infra/`](https://github.com/arkhibr/devops-fluxos-c3dm/tree/main/cenarios/17-configuracao-segredos-aws/infra) | Terraform que reaproveita o módulo do cenário 15 e cria os segredos. |
| [`cenarios/17-configuracao-segredos-aws/gravar-token.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/17-configuracao-segredos-aws/gravar-token.sh) | Gera o token e o grava no Secrets Manager sem exibi-lo. |
| [`cenarios/17-configuracao-segredos-aws/compose.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/17-configuracao-segredos-aws/compose.yml) | Sobe a API com o caminho do SSM e o nome do segredo. |
| [`cenarios/17-configuracao-segredos-aws/conferir-api.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/17-configuracao-segredos-aws/conferir-api.sh) | Confere ambiente, token e log da API. |
| [`apps/api/Api/ConfiguracaoAws.cs`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/apps/api/Api/ConfiguracaoAws.cs) | Leitura da configuração no SSM e no Secrets Manager. |
| [`apps/api/Api.Tests/ConfiguracaoAwsTests.cs`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/apps/api/Api.Tests/ConfiguracaoAwsTests.cs) | Testes de unidade do endpoint `/api/v1/acesso` e da leitura do segredo. |
| [`tests/pipelines/test_17_configuracao_segredos.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/tests/pipelines/test_17_configuracao_segredos.py) | Testes estruturais do *workflow*, do Terraform e dos *scripts*. |

## Como executar

1. Abra um *pull request* que altere um arquivo do cenário ou da API. O *workflow* `17 Configuração e segredos da AWS` roda sozinho, com dois *jobs*, `ambiente (homologacao)` e `ambiente (producao)`.
2. Na página de cada *job*, abra o passo "Conferir ambiente, token e log". O resultado esperado é a resposta de `/api/v1/versao` com o ambiente do *job*, quatro linhas `ok:` e a frase final "A API do ambiente ... confere com a configuração da AWS.". A linha que registra a máscara aparece como `::add-mask::***`, sem o token.
3. Para ver a API recusar uma configuração incompleta, remova a linha do `gravar-token.sh` no *workflow* em um *pull request*. Nesse caso o segredo existe sem nenhum valor gravado. A API não sobe e o passo "Subir a API" mostra no log do contêiner o erro do SSM ao buscar o segredo.
4. Para rodar na máquina local com Docker e Terraform instalados, suba o emulador com `docker run --rm -d -p 5000:5000 --name moto motoserver/moto:5.2.6`. Exporte as credenciais fictícias `AWS_ACCESS_KEY_ID=teste` e `AWS_SECRET_ACCESS_KEY=teste` e a região `AWS_REGION=sa-east-1`. Exporte também `AWS_ENDPOINT_URL=http://localhost:5000`, `PREFIXO=c3dm-exemplo` e `AMBIENTE=homologacao`. Na pasta `infra/`, rode `terraform init` e `terraform apply -var-file=../emulador.tfvars`. Na raiz do repositório, rode `cenarios/17-configuracao-segredos-aws/gravar-token.sh c3dm-exemplo/homologacao/token_demonstracao`, `docker build -t c3dm-api:local apps/api` e `docker compose -f cenarios/17-configuracao-segredos-aws/compose.yml up -d`. Confira com `cenarios/17-configuracao-segredos-aws/conferir-api.sh c3dm-exemplo homologacao cenarios/17-configuracao-segredos-aws/compose.yml`. A rede do *host* usada pelo Compose funciona no Linux. No Docker Desktop, ela precisa estar habilitada nas configurações. Ao terminar, rode `docker compose ... down`, `docker stop moto` e apague `infra/terraform.tfstate`.
5. Rode `python -m pytest tests/pipelines/test_17_configuracao_segredos.py` para ver os testes estruturais e `dotnet test apps/api/Api.slnx` para os testes de unidade da API.

## Como levar a prática a um sistema existente

O mesmo código serve para uma conta AWS real. Os passos abaixo descrevem a mudança, que este repositório não executa por não usar conta AWS.

1. Crie os parâmetros e segredos com o Terraform, como aqui, usando o *backend* S3 descrito no [cenário 15](../../docs/cenarios/15.md). Grave o valor dos segredos fora do Terraform, por um *script* como o `gravar-token.sh` executado por quem tem a permissão, ou ative a rotação automática do Secrets Manager.
2. Dê à aplicação um papel do IAM por ambiente, como o *task role* do ECS ou o papel da instância, com leitura apenas do próprio caminho e do próprio segredo. O papel de homologação não consegue ler produção.

    ```json
    {
      "Version": "2012-10-17",
      "Statement": [
        {
          "Effect": "Allow",
          "Action": "ssm:GetParametersByPath",
          "Resource": "arn:aws:ssm:sa-east-1:<conta>:parameter/minha-app/producao/*"
        },
        {
          "Effect": "Allow",
          "Action": "ssm:GetParameter",
          "Resource": "arn:aws:ssm:sa-east-1:<conta>:parameter/aws/reference/secretsmanager/minha-app/producao/*"
        },
        {
          "Effect": "Allow",
          "Action": "secretsmanager:GetSecretValue",
          "Resource": "arn:aws:secretsmanager:sa-east-1:<conta>:secret:minha-app/producao/*"
        }
      ]
    }
    ```

3. Retire do ambiente do contêiner as credenciais, `AWS_ENDPOINT_URL` e `AWS__AuthenticationRegion`. O SDK obtém credenciais temporárias do papel e usa os endereços oficiais. Ficam apenas `AWS_SSM_CAMINHO`, `AWS_SEGREDO_TOKEN` e `AWS_REGION`. No ECS, a definição da tarefa também pode injetar o segredo como variável de ambiente pelo campo `secrets` com `valueFrom`, sem mudar o código. A leitura pela aplicação tem a vantagem de não deixar o valor no ambiente do processo.
4. Na aplicação .NET, acrescente o pacote `Amazon.Extensions.Configuration.SystemsManager` e a chamada `AddSystemsManager` antes de `builder.Build()`. Use a opção `ReloadAfter` se quiser que a aplicação perceba um token trocado sem reiniciar.
5. Remova do GitHub as *variables* e os *secrets* de aplicação que migraram para a AWS. Mantenha no *environment* do GitHub só o que a esteira usa para implantar, como o papel do IAM assumido por OIDC e os revisores obrigatórios.

## Fase de adoção e fontes

O cenário pertence à fase 4 da [trilha](../../docs/trilha.md), chamada Artefato, ambientes e infraestrutura. Ele exercita a capacidade *Pervasive security* do DORA, que trata da segurança presente em todo o ciclo de entrega, porque o segredo deixa de atravessar a esteira e passa a ser lido pela própria aplicação. A capacidade *Deployment automation*, ou automação da implantação, aparece na configuração de cada ambiente disponível sem passos manuais. O Terraform que cria parâmetros e segredos por ambiente apoia ainda as capacidades *Flexible infrastructure* e *Continuous delivery*, que tratam da infraestrutura flexível e da entrega contínua. No OWASP DSOMM, o cenário corresponde à atividade *Environment depending configuration parameters (secrets)*, que trata dos parâmetros de configuração que variam por ambiente e fica no nível 2. Ele também corresponde à atividade *Handover of confidential parameters*, que trata da entrega dos parâmetros confidenciais à aplicação e fica no nível 3. A numeração dos cenários segue a ordem em que eles foram acrescentados ao roteiro, de modo que o número não indica a fase.

A documentação do SSM Parameter Store, em https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-parameter-store.html, descreve os caminhos hierárquicos e a referência a segredos do Secrets Manager. A documentação do Secrets Manager está em https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html. O pacote de configuração para .NET está descrito em https://github.com/aws/aws-dotnet-extensions-configuration. O emulador e a escolha do Moto no lugar do LocalStack estão explicados no [cenário 15](../../docs/cenarios/15.md). A página [Modelos de referência](../../docs/modelos-de-referencia.md) descreve o DORA e o OWASP DSOMM e explica o critério usado em cada fase da trilha.
