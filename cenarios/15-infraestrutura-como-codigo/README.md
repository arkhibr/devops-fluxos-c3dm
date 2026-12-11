# Infraestrutura como código para a AWS com Terraform e emulador

## Problema que a prática resolve

Os cenários 09 a 11 sobem os ambientes como contêineres efêmeros no próprio *runner*. Em uma nuvem real cada ambiente depende de recursos que alguém precisa criar, como *buckets*, parâmetros de configuração e permissões. Quando esses recursos são criados à mão no console, ninguém consegue dizer com segurança como homologação difere de produção, a mudança não passa por revisão e recriar um ambiente depende da memória de quem o montou. A infraestrutura como código resolve o problema ao descrever os recursos em arquivos versionados no repositório. Uma ferramenta compara esses arquivos com o que existe na nuvem e aplica apenas a diferença.

Este cenário usa o Terraform, a ferramenta de infraestrutura como código mais difundida. No Terraform, o comando `plan` calcula o que vai mudar sem alterar nada e o comando `apply` executa exatamente o plano calculado. O arquivo de estado, chamado *state*, guarda a correspondência entre o código e os recursos criados. O plano é o ponto didático central, porque transforma a mudança de infraestrutura em um texto que a equipe revisa no *pull request*, do mesmo modo que revisa o código da aplicação.

O alvo é a AWS, embora o repositório não use conta AWS, custo de nuvem nem segredo externo. As APIs da AWS são emuladas no *runner* pelo [Moto](https://github.com/getmoto/moto), um projeto *open source* que responde às mesmas chamadas de S3, SSM e STS que a AWS. O mesmo código Terraform atende o emulador e uma conta real, que diferem apenas no endereço das APIs.

### Por que o Moto e não o LocalStack

O roteiro previa o LocalStack, o emulador mais conhecido. Desde 23 de março de 2026, a imagem `localstack/localstack` exige um *token* de conta para iniciar, inclusive no plano gratuito. A edição comunitária sem conta também deixou de receber atualizações. Usar o LocalStack obrigaria cada pessoa que copia o repositório a criar uma conta e cadastrar o *token* como segredo, o que contraria o objetivo de rodar sem segredo externo. O Moto não exige conta nem *token* e cobre os serviços básicos deste cenário. Em troca, ele emula menos serviços e com menos fidelidade, limitação discutida na seção [Limites do emulador](#limites-do-emulador).

## Workflow do cenário

O *workflow* `15-iac.yml` roda em *pull requests* e em *pushes* na `main` que alteram a pasta do cenário, além de aceitar execução manual. O único *job*, chamado `terraform`, sobe o Moto como contêiner de serviço e executa o Terraform contra ele. Em *pull request*, o *job* verifica a formatação e a validade do código, calcula o plano e o publica no resumo da execução. Na `main`, ele também aplica o plano, confere pela API que os recursos existem e exige que um segundo plano não tenha mudanças.

![Fluxo do job terraform em três faixas. Em pull request e na main, as verificações e o terraform plan publicam o plano no resumo da execução para revisão. Na main, o job também aplica o plano, confere os recursos e exige um novo plano sem mudanças.](../../docs/assets/images/c15-plano-e-aplicacao.svg)

*Figura 1 — Plano e aplicação do Terraform no workflow 15-iac.yml. Fonte: elaboração própria.*

### Infraestrutura descrita

O código fica em `infra/`. A raiz declara o provedor e chama o módulo `ambiente` uma vez para cada nome da variável `ambientes`, que vale `homologacao` e `producao` por padrão. Um módulo é uma pasta de arquivos Terraform reaproveitada com parâmetros diferentes, o que garante que os ambientes recebam a mesma infraestrutura.

Arquivo completo: [`cenarios/15-infraestrutura-como-codigo/infra/main.tf`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/15-infraestrutura-como-codigo/infra/main.tf).

```hcl
module "ambiente" {
  source   = "./modulos/ambiente"
  for_each = var.ambientes

  prefixo  = var.prefixo
  ambiente = each.key
}
```

Cada ambiente recebe os recursos da tabela a seguir. O *bucket* recebe o *front-end* publicado pelo [cenário 16](../../docs/cenarios/16.md) e os parâmetros do SSM Parameter Store equivalem às variáveis de ambiente do [cenário 09](../../docs/cenarios/09.md), agora guardadas na própria AWS.

| Recurso | Nome em `homologacao` | Finalidade |
| --- | --- | --- |
| `aws_s3_bucket` | `c3dm-exemplo-homologacao-web` | Guardar o *front-end* publicado do ambiente. |
| `aws_s3_bucket_versioning` | Mesmo *bucket* | Manter as versões anteriores dos arquivos para permitir a volta. |
| `aws_s3_bucket_public_access_block` | Mesmo *bucket* | Bloquear qualquer acesso público direto. |
| `aws_s3_bucket_server_side_encryption_configuration` | Mesmo *bucket* | Cifrar os objetos em repouso. |
| `aws_ssm_parameter` | `/c3dm-exemplo/homologacao/app_env` | Nome do ambiente, como a variável `APP_ENV`. |
| `aws_ssm_parameter` | `/c3dm-exemplo/homologacao/bucket_web` | Nome do *bucket*, lido pela esteira que publica o *front-end*. |

Os dois ambientes somam 12 recursos. O arquivo [`.terraform.lock.hcl`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/15-infraestrutura-como-codigo/infra/.terraform.lock.hcl) fixa a versão exata do provedor AWS e as somas de verificação dos binários, assim como os SHAs fixam as *actions*. A esteira roda `terraform init -lockfile=readonly`, que falha se alguém mudar a versão do provedor sem atualizar o *lock* no mesmo *pull request*.

### Um código para o emulador e para a AWS real

O provedor recebe o endereço das APIs pela variável `endpoint_emulador`, que vale nulo por padrão e nesse caso faz o provedor usar os endereços oficiais da AWS. Para o emulador, o arquivo `emulador.tfvars` informa o endereço `http://localhost:5000`, que corresponde à porta do Moto no *runner*.

Arquivo completo: [`cenarios/15-infraestrutura-como-codigo/infra/provider.tf`, linhas 4 a 17](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/15-infraestrutura-como-codigo/infra/provider.tf#L4-L17).

```hcl
provider "aws" {
  region = var.regiao

  # O emulador responde em http://localhost:5000 e não tem DNS para
  # <bucket>.localhost, por isso o S3 é acessado pelo caminho da URL.
  s3_use_path_style = var.endpoint_emulador != null

  endpoints {
    s3        = var.endpoint_emulador
    s3control = var.endpoint_emulador
    ssm       = var.endpoint_emulador
    sts       = var.endpoint_emulador
  }
}
```

O provedor não declara credenciais. Ele as lê das variáveis de ambiente `AWS_ACCESS_KEY_ID` e `AWS_SECRET_ACCESS_KEY`, que no *workflow* valem `teste`, porque o Moto aceita qualquer valor. Em uma conta real, essas variáveis dariam lugar à autenticação por OIDC descrita na seção sobre sistemas existentes.

### Emulador e versão do Terraform

O Moto roda como contêiner de serviço do *job*. A imagem é fixada pela *tag* e pelo *digest*, pela mesma razão que as *actions* são fixadas por SHA. A versão do Terraform também é fixada. O *wrapper* da *action* é desligado para que a saída e o código de retorno dos comandos sejam os do próprio Terraform.

Arquivo completo: [`.github/workflows/15-iac.yml`, linhas 28 a 43](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/15-iac.yml#L28-L43).

```yaml
    runs-on: ubuntu-latest
    services:
      # Moto: emulador open source das APIs da AWS, sem conta nem token.
      aws:
        image: motoserver/moto:5.2.6@sha256:344e076f31ad1f5ff1ec4492f741e7d42911d1c7a1ef9b1590f56c340b968513
        ports:
          - 5000:5000
    defaults:
      run:
        working-directory: cenarios/15-infraestrutura-como-codigo/infra
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4.2.2
      - uses: hashicorp/setup-terraform@dfe3c3f87815947d99a8997f908cb6525fc44e9e  # v4.0.1
        with:
          terraform_version: 1.17.2
          terraform_wrapper: false
```

### Plano publicado no *pull request*

O plano é gravado no arquivo `plano.tfplan` e impresso no resumo da execução com `terraform show`. Quem revisa o *pull request* abre a página da execução e lê recurso por recurso o que será criado, alterado ou destruído.

Arquivo completo: [`.github/workflows/15-iac.yml`, linhas 58 a 68](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/15-iac.yml#L58-L68).

```yaml
      - name: Planejar contra o emulador
        run: terraform plan -var-file=../emulador.tfvars -out=plano.tfplan
      - name: Publicar o plano no resumo da execução
        run: |
          {
            echo "## Plano do Terraform"
            echo
            echo '```'
            terraform show -no-color plano.tfplan
            echo '```'
          } >> "$GITHUB_STEP_SUMMARY"
```

O resumo da execução foi escolhido no lugar de um comentário no *pull request* porque não exige a permissão `pull-requests: write`. O *workflow* inteiro roda com `contents: read`. A infraestrutura de destino é o emulador, de modo que nem o `apply` precisa de permissão de escrita no repositório.

### Aplicação, conferência e idempotência na `main`

Os três últimos passos só rodam fora de *pull request*. O `apply` recebe como entrada o arquivo do plano gravado, sem recalcular a partir do código, o que garante que o aplicado é exatamente o que foi impresso no resumo.

Arquivo completo: [`.github/workflows/15-iac.yml`, linhas 69 a 79](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/15-iac.yml#L69-L79).

```yaml
      - name: Aplicar o plano revisado
        if: github.event_name != 'pull_request'
        run: terraform apply plano.tfplan
      - name: Conferir os recursos pela API da AWS
        if: github.event_name != 'pull_request'
        env:
          AWS_ENDPOINT_URL: http://localhost:5000
        run: ../conferir-recursos.sh c3dm-exemplo homologacao producao
      - name: Exigir que um novo plano não tenha mudanças
        if: github.event_name != 'pull_request'
        run: terraform plan -var-file=../emulador.tfvars -detailed-exitcode
```

O *script* `conferir-recursos.sh` não confia na saída do Terraform. Ele consulta a API com a AWS CLI, que já vem instalada no *runner*. Para cada ambiente, o *script* confere que o *bucket* existe com versionamento ligado e acesso público bloqueado e que os dois parâmetros do SSM têm os valores esperados. A variável `AWS_ENDPOINT_URL` aponta a CLI para o emulador, de modo que sem ela o mesmo *script* consultaria a conta real.

O último passo verifica a idempotência, isto é, a propriedade de que aplicar o mesmo código duas vezes produz o mesmo resultado. A opção `-detailed-exitcode` faz o `plan` terminar com código 2 quando há mudança pendente. Logo depois de um `apply`, qualquer mudança indica que o código e a nuvem discordam, por exemplo por um atributo que a API devolve diferente do declarado. Quando isso ocorre, o código de saída 2 reprova o passo e a execução do *workflow* na `main`.

### Limites do emulador

O estado do Terraform fica em um arquivo local que é descartado com o *runner*, assim como os recursos do Moto. Cada execução na `main` cria a infraestrutura do zero. O cenário demonstra a descrição, o plano, a aplicação e a conferência. A evolução de uma infraestrutura que já existe, caso comum em uma conta real, fica fora da demonstração. Por isso o plano publicado sempre mostra 12 recursos a criar, mesmo quando o *pull request* altera um único atributo.

O Moto reproduz as APIs com menos fidelidade que a AWS. A versão 6.23 do provedor AWS passou a ler as *tags* de *bucket* pela API S3 Control, cuja resposta o Moto não preenche. Com *tags* no *bucket*, o teste de idempotência reprovaria toda execução por uma diferença que não existe. Por isso o *bucket* não tem *tags* neste cenário, enquanto os parâmetros do SSM têm. Em uma conta real, as *tags* podem voltar ao *bucket* ou ao bloco `default_tags` do provedor. Permissões do IAM também não são avaliadas pelo Moto, de modo que um erro de permissão só aparece na conta real.

### Arquivos do cenário

| Arquivo | Papel |
| --- | --- |
| [`.github/workflows/15-iac.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/15-iac.yml) | *Workflow* que verifica, planeja e, na `main`, aplica e confere a infraestrutura. |
| [`cenarios/15-infraestrutura-como-codigo/infra/`](https://github.com/arkhibr/devops-fluxos-c3dm/tree/main/cenarios/15-infraestrutura-como-codigo/infra) | Código Terraform da raiz, com provedor, variáveis, saídas e *lock*. |
| [`cenarios/15-infraestrutura-como-codigo/infra/modulos/ambiente/`](https://github.com/arkhibr/devops-fluxos-c3dm/tree/main/cenarios/15-infraestrutura-como-codigo/infra/modulos/ambiente) | Módulo com os recursos de um ambiente. |
| [`cenarios/15-infraestrutura-como-codigo/emulador.tfvars`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/15-infraestrutura-como-codigo/emulador.tfvars) | Valores das variáveis para rodar contra o emulador. |
| [`cenarios/15-infraestrutura-como-codigo/conferir-recursos.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/15-infraestrutura-como-codigo/conferir-recursos.sh) | Conferência dos recursos pela AWS CLI. |
| [`tests/pipelines/test_15_iac.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/tests/pipelines/test_15_iac.py) | Testes estruturais do *workflow* e do código Terraform. |

## Como executar

1. Abra um *pull request* que altere um arquivo de `cenarios/15-infraestrutura-como-codigo/infra/`, por exemplo acrescentando `"desenvolvimento"` ao padrão da variável `ambientes` em `variables.tf`. O *workflow* `15 Infraestrutura como código` roda sozinho.
2. Na página da execução, leia o resumo. O resultado esperado é o título "Plano do Terraform" seguido da lista de recursos e da linha `Plan: 18 to add, 0 to change, 0 to destroy.`, já que três ambientes somam 18 recursos. Os passos de aplicação aparecem como ignorados.
3. Para ver a falha de formatação, troque o alinhamento de um sinal de igual em um arquivo `.tf` e envie. O passo "Conferir a formatação" reprova e mostra a diferença esperada.
4. Depois do *merge*, acompanhe a execução na `main` com `gh run watch`. O passo de conferência lista cada verificação com `ok:` e termina com "Todos os recursos conferem.". O último passo imprime "No changes. Your infrastructure matches the configuration.".
5. Para rodar na máquina local, com Docker e Terraform instalados, suba o emulador com `docker run --rm -d -p 5000:5000 --name moto motoserver/moto:5.2.6`. Exporte `AWS_ACCESS_KEY_ID=teste`, `AWS_SECRET_ACCESS_KEY=teste` e `AWS_REGION=sa-east-1`. Na pasta `infra/`, rode `terraform init`, `terraform plan -var-file=../emulador.tfvars -out=plano.tfplan` e `terraform apply plano.tfplan`. Confira com `AWS_ENDPOINT_URL=http://localhost:5000 ../conferir-recursos.sh c3dm-exemplo homologacao producao`. Ao terminar, rode `docker stop moto` e apague `terraform.tfstate`, que o `.gitignore` já exclui do repositório.
6. Rode `python -m pytest tests/pipelines/test_15_iac.py` para ver os testes estruturais do cenário.

## Como levar a prática a um sistema existente

O mesmo código serve para uma conta AWS real. Os passos abaixo descrevem a mudança, que este repositório não executa por não usar conta AWS.

1. Crie um *bucket* para o estado e troque o estado local pelo *backend* S3 em `versions.tf`. O estado passa a ser compartilhado entre a esteira e as pessoas. A opção `use_lockfile` impede duas aplicações simultâneas sobre esse estado.

    ```hcl
    terraform {
      backend "s3" {
        bucket       = "minha-empresa-terraform-estado"
        key          = "c3dm/infra.tfstate"
        region       = "sa-east-1"
        use_lockfile = true
      }
    }
    ```

2. Crie um arquivo `producao.tfvars` com um `prefixo` próprio da empresa e sem `endpoint_emulador`. O nome de *bucket* precisa ser único em toda a AWS, de modo que `c3dm-exemplo` provavelmente já está em uso.
3. Troque as credenciais fictícias pela federação OIDC entre o GitHub e a AWS. O *job* recebe a permissão `id-token: write`. A *action* `aws-actions/configure-aws-credentials`, fixada por SHA, assume um papel do IAM e recebe da AWS credenciais temporárias sem que haja segredo guardado no repositório. Restrinja a relação de confiança do papel à `main` do repositório.
4. Separe o plano da aplicação. O *job* de `apply` declara um `environment:` com revisores obrigatórios, como no [cenário 09](../../docs/cenarios/09.md). Esse *job* recebe o arquivo `plano.tfplan` como artefato do *job* anterior. Use um grupo de `concurrency` com `cancel-in-progress: false` para serializar as aplicações.
5. Comece importando os recursos que já existem com blocos `import` ou com `terraform import`, em vez de recriá-los. Depois rode periodicamente um `plan -detailed-exitcode` agendado para detectar recursos alterados à mão no console.
6. Inclua o diretório do Terraform no Dependabot com o ecossistema `terraform`, que atualiza o `.terraform.lock.hcl` dentro da faixa declarada em `versions.tf`.

## Fase de adoção e fontes

O cenário pertence à fase 4 da [trilha](../../docs/trilha.md), chamada Artefato, ambientes e infraestrutura. Ele exercita a capacidade *Flexible infrastructure* do DORA, que trata da infraestrutura flexível, porque os recursos de cada ambiente passam a ser criados e recriados a partir do código. O mesmo código apoia a capacidade *Deployment automation*, ou automação da implantação, já que nenhum ambiente depende de passos manuais no console. A capacidade *Continuous delivery*, ou entrega contínua, também é exercitada porque a implantação automática pressupõe ambientes reproduzíveis a partir do repositório. A atividade correspondente do OWASP DSOMM é *Test the cloud configuration*, que trata do teste da configuração da nuvem e fica no nível 2. O cenário confere pela API da AWS a configuração aplicada e exige um segundo plano sem mudanças. A verificação de boas práticas de segurança da configuração, que a atividade também prevê, fica fora do cenário. A numeração dos cenários segue a ordem em que eles foram acrescentados ao roteiro, de modo que o número não indica a fase.

A fonte principal é o livro *Infrastructure as Code*, de Kief Morris, cuja referência completa consta da [bibliografia](../../docs/referencia/bibliografia.md). A documentação do Terraform, em https://developer.hashicorp.com/terraform/docs, descreve os comandos `plan`, `apply` e `fmt` e o arquivo de *lock*. A documentação do Moto, em https://docs.getmoto.org/en/latest/docs/server_mode.html, descreve o modo servidor usado no *runner*. O anúncio da exigência de *token* do LocalStack está em https://blog.localstack.cloud/the-road-ahead-for-localstack/. A página [Modelos de referência](../../docs/modelos-de-referencia.md) descreve o DORA e o OWASP DSOMM e explica o critério usado em cada fase da trilha.
