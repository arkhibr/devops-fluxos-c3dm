# Publicação do front-end em S3 por ambiente

## Problema que a prática resolve

A aplicação web do repositório é compilada pelos cenários 04 e 08, que só a executam em contêineres efêmeros e não a levam a nenhum ambiente fora deles. Em uma nuvem real, um *front-end* estático costuma ser publicado em um *bucket* de armazenamento de objetos por ambiente, com uma distribuição de conteúdo na frente. Dois erros são comuns nesse caminho. O primeiro é compilar de novo para cada ambiente, com o endereço e o nome do ambiente gravados no código. A versão que chega à produção deixa de ser a que foi testada em homologação. O segundo é publicar arquivos em uma ordem qualquer, com regras de *cache* iguais para todos, de modo que o navegador fica preso a uma versão antiga ou carrega um `index.html` que aponta para arquivos que ainda não existem.

Este cenário publica a aplicação web nos *buckets* S3 de homologação e de produção criados pelo [cenário 15](../../docs/cenarios/15.md). A pasta `dist/` é gerada uma única vez e os mesmos bytes vão para os dois *buckets*. O nome do *bucket* e o nome do ambiente, que mudam de um ambiente para outro, vêm dos parâmetros do SSM Parameter Store e ficam fora da compilação. Depois de cada publicação, um *script* baixa o `index.html` do *bucket* e confere a versão. É a mesma ideia do artefato único do [cenário 08](../../docs/cenarios/08.md), que lá vale para uma imagem de contêiner e aqui vale para arquivos estáticos.

Como no cenário 15, o alvo é a AWS sem que o repositório use conta AWS, custo de nuvem ou segredo externo. O S3 e o SSM são emulados no *runner* pelo [Moto](https://github.com/getmoto/moto), o mesmo emulador do cenário 15, escolhido porque não exige conta nem *token*. Os motivos da troca do LocalStack pelo Moto estão no [README do cenário 15](../../docs/cenarios/15.md#por-que-o-moto-e-nao-o-localstack).

## Workflow do cenário

O *workflow* `16-front-end-s3.yml` roda em *pull requests* e em *pushes* na `main` que alteram a aplicação web, o Terraform do cenário 15 ou a pasta deste cenário, além de aceitar execução manual. Ele tem dois *jobs*. O *job* `construir` compila a aplicação uma vez e guarda a pasta `dist/` como artefato da execução. O *job* `publicar` sobe o Moto, cria os *buckets* e os parâmetros com o Terraform do cenário 15 e publica o artefato em homologação. Fora de *pull request*, ele publica o mesmo artefato em produção. Depois de cada publicação, um passo de conferência baixa os objetos do *bucket* e compara a versão publicada com o *sha* do commit.

![Fluxo em três faixas. O job construir compila uma única vez e guarda o artefato web-dist-s3. O job publicar cria os buckets com o Terraform e publica e confere em homologação. Na main, o mesmo dist segue para produção.](../../docs/assets/images/c16-publicacao-s3.svg)

*Figura 1 — Compilação única e publicação do front-end nos buckets S3. Fonte: elaboração própria.*

### Uma compilação, com a versão do commit

O *job* `construir` é o único que roda `npm run build`, com a variável `VERSAO_WEB` preenchida com o *sha* do commit. Um *plugin* de poucas linhas no arquivo `vite.config.ts` grava esse valor em uma *tag* `<meta name="versao">` do `index.html`. A versão identifica o artefato e por isso faz parte da compilação, enquanto o nome do ambiente fica fora dela e não aparece em nenhum arquivo compilado.

Arquivo completo: [`apps/web/vite.config.ts`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/apps/web/vite.config.ts).

```ts
function versaoNoHtml(): Plugin {
  const versao = process.env.VERSAO_WEB || 'desenvolvimento'
  if (!/^[\w.-]+$/.test(versao)) {
    throw new Error(`VERSAO_WEB inválida: ${versao}. Use letras, números, ponto, hífen ou sublinhado.`)
  }
  return {
    name: 'versao-no-html',
    transformIndexHtml: (html) => html.replace('%VERSAO_WEB%', versao),
  }
}
```

Sem a variável, como no `npm run dev` ou na imagem do cenário 08, a *tag* recebe o valor `desenvolvimento`. O resultado da compilação é guardado como artefato da execução com o nome `web-dist-s3`, que o *job* `publicar` baixa para não compilar de novo.

Arquivo completo: [`.github/workflows/16-front-end-s3.yml`, linhas 47 a 56](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/16-front-end-s3.yml#L47-L56).

```yaml
      - name: Compilar uma única vez, com a versão do commit no index.html
        env:
          VERSAO_WEB: ${{ github.sha }}
        run: npm run build
      - name: Guardar o dist como artefato da execução
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9  # v7.0.2
        with:
          name: web-dist-s3
          path: apps/web/dist
          if-no-files-found: error
```

### A infraestrutura vem do cenário 15

O *job* `publicar` usa a mesma imagem fixada do Moto, a mesma versão do Terraform e o mesmo código de `cenarios/15-infraestrutura-como-codigo/infra`. O Moto guarda tudo em memória e só existe durante o *job*, por isso o *job* aplica o Terraform antes de publicar. Em uma conta real, a infraestrutura já existiria e esse passo sairia deste *workflow*, que ficaria responsável apenas pela publicação.

Arquivo completo: [`.github/workflows/16-front-end-s3.yml`, linhas 89 a 93](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/16-front-end-s3.yml#L89-L93).

```yaml
      - name: Criar os buckets e parâmetros com o Terraform do cenário 15
        working-directory: cenarios/15-infraestrutura-como-codigo/infra
        run: |
          terraform init -lockfile=readonly
          terraform apply -auto-approve -var-file=../emulador.tfvars
```

O *bucket* de cada ambiente é privado, versionado e cifrado, como o cenário 15 o descreve. O versionamento guarda as versões anteriores dos arquivos, o que permite voltar a uma publicação anterior.

### Publicação com a configuração do ambiente

O *script* `publicar.sh` recebe como argumentos o prefixo, o ambiente, a pasta do artefato e a versão. Ele não conhece o nome de nenhum *bucket* e lê o nome do *bucket* e o nome do ambiente nos parâmetros `/<prefixo>/<ambiente>/bucket_web` e `/<prefixo>/<ambiente>/app_env`, que o Terraform do cenário 15 grava. A publicação ocorre em três etapas, cada uma com um cabeçalho `Cache-Control` próprio, na ordem da tabela a seguir.

| Etapa | Arquivos | `Cache-Control` | Motivo |
| --- | --- | --- | --- |
| 1 | Tudo menos o `index.html`, com `aws s3 sync` | `public, max-age=31536000, immutable` | O Vite põe um *hash* do conteúdo no nome desses arquivos. Um nome nunca muda de conteúdo, então o navegador pode guardá-lo por um ano. |
| 2 | `index.html` | `no-cache` | É a porta de entrada da versão. O navegador revalida a cada acesso e vê a versão nova logo depois da publicação. Ele sobe depois dos demais para nunca apontar para um arquivo que ainda não está no *bucket*. |
| 3 | `config.json`, gerado na hora | `no-cache` | Guarda o ambiente e a versão, lidos dos parâmetros, e não da compilação. |

Arquivo completo: [`cenarios/16-front-end-s3/publicar.sh`, linhas 24 a 43](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/16-front-end-s3/publicar.sh#L24-L43).

```bash
parametro() {
  aws ssm get-parameter --name "/${prefixo}/${ambiente}/$1" --query Parameter.Value --output text
}

bucket=$(parametro bucket_web)
app_env=$(parametro app_env)
echo "Ambiente ${app_env}: publicando a versão ${versao} em s3://${bucket}"

# 1. Arquivos com hash no nome: nunca mudam, podem ficar em cache por um ano.
#    Sobem antes do index.html, para que ele nunca aponte para um arquivo ausente.
aws s3 sync "$dist" "s3://${bucket}/" --exclude index.html --no-progress \
  --cache-control "public, max-age=31536000, immutable"

# 2. index.html: o navegador precisa revalidar a cada acesso para ver a versão nova.
aws s3 cp "${dist}/index.html" "s3://${bucket}/index.html" --no-progress \
  --cache-control "no-cache" --content-type "text/html; charset=utf-8"

# 3. Configuração do ambiente, gerada na publicação a partir dos parâmetros.
jq -n --arg ambiente "$app_env" --arg versao "$versao" '{ambiente: $ambiente, versao: $versao}' \
  | aws s3 cp - "s3://${bucket}/config.json" --cache-control "no-cache" --content-type "application/json"
```

O `sync` não usa `--delete`. Os arquivos da versão anterior continuam no *bucket*, de modo que um navegador que ainda tem o `index.html` antigo aberto consegue carregar o que ele pede. A limpeza desses arquivos fica para uma regra de ciclo de vida do *bucket*, assunto da seção sobre sistemas existentes.

Como mostram os cenários 09 e 19, a aplicação de exemplo ainda lê o ambiente da API e não consulta o arquivo `config.json`. O arquivo demonstra o padrão de configuração em tempo de execução, no qual um *front-end* sem API buscaria `/config.json` ao iniciar e deixaria de receber esses valores na compilação.

### Conferência baixando o que foi publicado

O *script* `conferir-publicacao.sh` não confia na saída da publicação. Ele baixa os objetos do *bucket* pela AWS CLI e confere quatro coisas:

1. A versão na *tag* `<meta name="versao">` do `index.html` baixado é o *sha* do commit.
2. O `index.html` tem `Cache-Control: no-cache`.
3. Cada arquivo do artefato existe no *bucket* com os mesmos bytes, comparados com `cmp`, o que prova que nada foi recompilado ou alterado no caminho.
4. O `config.json` traz o ambiente certo e a mesma versão.

Arquivo completo: [`cenarios/16-front-end-s3/conferir-publicacao.sh`, linhas 28 a 36](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/16-front-end-s3/conferir-publicacao.sh#L28-L36).

```bash
# A versão que o navegador recebe está no index.html baixado do bucket.
if ! aws s3 cp "s3://${bucket}/index.html" "${baixados}/index.html" --no-progress > /dev/null; then
  falhar "s3://${bucket}/index.html não existe."
else
  publicada=$(sed -n 's/.*<meta name="versao" content="\([^"]*\)".*/\1/p' "${baixados}/index.html")
  if [ "$publicada" = "$versao" ]; then
    echo "ok: ${bucket}/index.html está na versão ${versao}"
  else
    falhar "${bucket}/index.html está na versão '${publicada}', esperado '${versao}'."
```

### Homologação primeiro, produção só na `main`

Em *pull request*, o *job* publica e confere apenas o ambiente de homologação. Na `main`, ele continua para produção com o mesmo diretório `web-dist` que serviu à publicação em homologação. Como os passos rodam em sequência, uma falha na conferência de homologação impede a publicação em produção.

Arquivo completo: [`.github/workflows/16-front-end-s3.yml`, linhas 94 a 111](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/16-front-end-s3.yml#L94-L111).

```yaml
      - name: Publicar em homologação
        env:
          AWS_ENDPOINT_URL: http://localhost:5000
        run: cenarios/16-front-end-s3/publicar.sh "$PREFIXO" homologacao web-dist "$VERSAO"
      - name: Conferir a publicação em homologação
        env:
          AWS_ENDPOINT_URL: http://localhost:5000
        run: cenarios/16-front-end-s3/conferir-publicacao.sh "$PREFIXO" homologacao web-dist "$VERSAO"
      - name: Publicar em produção o mesmo dist
        if: github.event_name != 'pull_request'
        env:
          AWS_ENDPOINT_URL: http://localhost:5000
        run: cenarios/16-front-end-s3/publicar.sh "$PREFIXO" producao web-dist "$VERSAO"
      - name: Conferir a publicação em produção
        if: github.event_name != 'pull_request'
        env:
          AWS_ENDPOINT_URL: http://localhost:5000
        run: cenarios/16-front-end-s3/conferir-publicacao.sh "$PREFIXO" producao web-dist "$VERSAO"
```

Os dois ambientes ficam no mesmo *job* porque o Moto é um contêiner de serviço do *job* e deixa de existir quando ele termina, de modo que um segundo *job* encontraria um emulador vazio. Em uma conta real, homologação e produção seriam *jobs* separados com um `environment:` cada. O *job* de produção teria revisores obrigatórios, como no [cenário 09](../../docs/cenarios/09.md).

### Limites do emulador

O Moto emula o S3 e o SSM e não emula o CloudFront, por isso o cenário publica nos *buckets* e confere os objetos pela API sem servir o site por HTTP. Os *buckets* continuam privados, como o cenário 15 os criou. Em uma conta real, o acesso dos usuários passaria por uma distribuição do CloudFront com controle de acesso à origem. O Moto também não avalia permissões do IAM, de modo que um erro de permissão na publicação só aparece na conta real.

### Arquivos do cenário

| Arquivo | Papel |
| --- | --- |
| [`.github/workflows/16-front-end-s3.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/16-front-end-s3.yml) | *Workflow* que compila uma vez e publica e confere em homologação e, na `main`, em produção. |
| [`cenarios/16-front-end-s3/publicar.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/16-front-end-s3/publicar.sh) | Publicação de um ambiente, com a configuração lida do SSM. |
| [`cenarios/16-front-end-s3/conferir-publicacao.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/16-front-end-s3/conferir-publicacao.sh) | Conferência que baixa o `index.html` e os demais objetos do *bucket*. |
| [`apps/web/vite.config.ts`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/apps/web/vite.config.ts) e [`apps/web/index.html`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/apps/web/index.html) | Versão do commit gravada no `index.html` durante a compilação. |
| [`cenarios/15-infraestrutura-como-codigo/infra/`](https://github.com/arkhibr/devops-fluxos-c3dm/tree/main/cenarios/15-infraestrutura-como-codigo/infra) | Terraform dos *buckets* e dos parâmetros, reaproveitado do cenário 15. |
| [`tests/pipelines/test_16_front_end_s3.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/tests/pipelines/test_16_front_end_s3.py) | Testes estruturais do *workflow*, dos *scripts* e da versão no `index.html`. |

## Como executar

1. Abra um *pull request* que altere um arquivo de `apps/web/src/`, por exemplo o título em `App.tsx`. O *workflow* `16 Publicação do front-end em S3` roda sozinho. No *job* `publicar`, o passo "Conferir a publicação em homologação" lista cada verificação com `ok:` e termina com "Publicação de homologacao confere.". Os passos de produção aparecem como ignorados.
2. Depois do *merge*, acompanhe a execução na `main` com `gh run watch`. Os dois passos de conferência terminam com "confere." e mostram o mesmo *sha* em `index.html` e em `config.json`, com `"ambiente":"homologacao"` em um e `"ambiente":"producao"` no outro.
3. Para ver a conferência reprovar, troque em `publicar.sh` o `"$versao"` da criação do `config.json` por `"teste"` em um *pull request*. A conferência de homologação aponta a diferença no `config.json` e o *job* para antes de produção.
4. A execução na máquina local exige o Docker, o Terraform e o Node.js, além do `jq` e da AWS CLI. Com essas ferramentas instaladas, suba o emulador com `docker run --rm -d -p 5000:5000 --name moto motoserver/moto:5.2.6`. Exporte `AWS_ACCESS_KEY_ID=teste`, `AWS_SECRET_ACCESS_KEY=teste` e `AWS_REGION=sa-east-1`. Em `cenarios/15-infraestrutura-como-codigo/infra/`, rode `terraform init` e `terraform apply -var-file=../emulador.tfvars`. Em `apps/web/`, rode `npm ci` e `VERSAO_WEB=teste npm run build`. Na raiz do repositório, exporte `AWS_ENDPOINT_URL=http://localhost:5000` e rode `cenarios/16-front-end-s3/publicar.sh c3dm-exemplo homologacao apps/web/dist teste` seguido de `cenarios/16-front-end-s3/conferir-publicacao.sh c3dm-exemplo homologacao apps/web/dist teste`. Ao terminar, rode `docker stop moto` e apague o `terraform.tfstate`.
5. Rode `python -m pytest tests/pipelines/test_16_front_end_s3.py` para ver os testes estruturais do cenário.

## Como levar a prática a um sistema existente

Os passos abaixo descrevem a mudança para uma conta AWS real, que este repositório não executa por não usar conta AWS.

1. Aplique a infraestrutura pelo *workflow* do cenário 15 e retire deste *workflow* o serviço do Moto, a instalação do Terraform e o passo de `apply`. Retire também `AWS_ENDPOINT_URL` e as credenciais fictícias.
2. Autentique por OIDC, como descrito no cenário 15. O papel do IAM da publicação precisa apenas de `s3:PutObject` e `s3:ListBucket` no *bucket* do ambiente e de `ssm:GetParameter` nos parâmetros dele. Use um papel por ambiente, com a relação de confiança restrita ao `environment` correspondente.
3. Separe homologação e produção em dois *jobs*, cada um com `environment:`, `concurrency` com `cancel-in-progress: false` e o *download* do mesmo artefato. Em produção, configure revisores obrigatórios, como no cenário 09.
4. Coloque uma distribuição do CloudFront na frente de cada *bucket*, com controle de acesso à origem, de modo que o *bucket* continue privado. Depois de publicar, invalide apenas `/index.html` e `/config.json`, já que os demais arquivos têm nomes novos a cada versão.
5. Crie no Terraform uma regra de ciclo de vida que expire as versões antigas dos objetos depois de um prazo definido pela equipe. Para voltar a uma versão anterior, publique de novo o artefato daquele commit enquanto o GitHub o mantiver dentro do prazo de retenção de artefatos. Outra opção é restaurar no *bucket* a versão anterior do `index.html`.
6. Para tirar todo valor de ambiente da compilação, faça a aplicação buscar `/config.json` ao iniciar e use os valores lidos no lugar das constantes.

## Fase de adoção e fontes

O cenário pertence à fase 4 da [trilha](../../docs/trilha.md), chamada Artefato, ambientes e infraestrutura. Ele exercita a capacidade *Deployment automation* do DORA, que trata da automação da implantação, porque cada ambiente recebe a publicação e a conferência sem passos manuais. A capacidade *Continuous delivery*, ou entrega contínua, aparece na promoção do mesmo artefato de homologação para produção. A capacidade *Flexible infrastructure*, ou infraestrutura flexível, entra pelos *buckets* e parâmetros criados com o Terraform do cenário 15. No OWASP DSOMM, o cenário corresponde à atividade *Automated deployment process*, que trata do processo de implantação automatizado e fica no nível 1. Ele também corresponde à atividade *Same artifact for environments*, que exige o mesmo artefato em todos os ambientes e fica no nível 4. A numeração dos cenários segue a ordem em que eles foram acrescentados ao roteiro, de modo que o número não indica a fase.

A fonte principal é o livro *Continuous Delivery*, de Jez Humble e David Farley, que defende compilar o artefato uma vez e promovê-lo entre os ambientes. A referência completa do livro consta da [bibliografia](../../docs/referencia/bibliografia.md). A documentação da AWS sobre sites estáticos no S3, em https://docs.aws.amazon.com/AmazonS3/latest/userguide/WebsiteHosting.html, e sobre o controle de acesso à origem do CloudFront, em https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html, descreve o caminho para uma conta real. A documentação do Vite sobre a compilação para produção, em https://vite.dev/guide/build, explica os nomes de arquivo com *hash* que tornam o *cache* longo seguro. A página [Modelos de referência](../../docs/modelos-de-referencia.md) descreve o DORA e o OWASP DSOMM e explica o critério usado em cada fase da trilha.
