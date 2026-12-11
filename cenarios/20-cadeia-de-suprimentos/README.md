# Segurança da cadeia de suprimentos da imagem com SBOM, varredura e atestação

## Problema que a prática resolve

Os cenários 06 e 07 analisam o código e a aplicação em execução, enquanto o cenário 08 garante que a mesma imagem percorre todos os ambientes. Falta responder a três perguntas sobre a própria imagem. A primeira é o que existe dentro dela, porque a imagem leva os pacotes do sistema operacional da imagem-base e as bibliotecas de terceiros além do código da equipe. A segunda é se algum desses componentes tem vulnerabilidade conhecida, inclusive as publicadas depois que o código foi revisado. A terceira é quem construiu a imagem e a partir de qual *commit*, porque uma imagem enviada ao registro por fora da esteira tem a mesma aparência de uma imagem legítima.

A cadeia de suprimentos de software é o conjunto de etapas e de componentes de terceiros que levam o código até o artefato implantado. O cenário responde às três perguntas com três práticas. O SBOM, sigla de *Software Bill of Materials*, é o inventário dos componentes da imagem no formato aberto SPDX e traz o nome e a versão de cada pacote. A varredura de vulnerabilidades compara esse inventário com bases públicas de vulnerabilidades e reprova a imagem quando encontra uma falha grave que já tem correção. A atestação é uma declaração assinada que liga o *digest* da imagem a um conteúdo. A atestação de proveniência segue o formato SLSA, sigla de *Supply-chain Levels for Software Artifacts*. Ela registra o repositório, o *workflow*, o ramo e o *commit* que produziram a imagem. A atestação do SBOM liga o inventário ao mesmo *digest*.

As assinaturas usam o Sigstore, um serviço público de assinatura que emite um certificado de curta duração a partir da identidade do *workflow* no GitHub Actions, sem chave privada guardada como segredo. Em repositório público, a atestação do GitHub não tem custo e não depende de conta externa. Antes de promover ou de implantar, a esteira confere as atestações e recusa a imagem que não as tiver, de modo que a verificação deixa de ser um relatório e passa a ser uma condição da entrega.

## Workflow do cenário

O cenário não tem *workflow* próprio. A atestação de proveniência só tem valor quando é emitida pelo mesmo *job* que construiu a imagem, então as etapas novas entram no *workflow* `08-artefato.yml`, ao lado da construção. A verificação entra nos dois pontos em que uma imagem muda de ambiente, que são o *job* `promover` do cenário 08 e o *job* `preparar` do cenário 09. A pasta do cenário guarda o *script* `verificar-atestacao.sh`, usado pelos dois. A Figura 1 mostra a ordem das etapas na publicação e os dois pontos de verificação.

![Etapas em três faixas. No pull request, a imagem é construída e varrida sem publicação. No main, ela é publicada, varrida e atestada. Os jobs promover e preparar só seguem quando encontram as atestações do workflow 08 para o commit.](../../docs/assets/images/c20-etapas-publicacao.svg)

*Figura 1 — Etapas de SBOM, varredura e atestação nos workflows 08 e 09. Fonte: elaboração própria.*

A Figura 2 mostra por que uma imagem reprovada na varredura nunca chega a um ambiente, mesmo que já esteja no registro com a *tag* `sha-<sha7>`.

![Sequência de mensagens entre os workflows 08 e 09, o GHCR e a API de atestações. Uma vulnerabilidade alta corrigível encerra o job sem atestação. Com a varredura aprovada, o workflow 09 verifica as atestações antes de mover a tag e implantar.](../../docs/assets/images/c20-sequencia-atestacao.svg)

*Figura 2 — Sequência da publicação até a implantação com verificação das atestações. Fonte: elaboração própria.*

### Varredura no pull request

O *job* `validar-imagem` constrói a imagem sem publicar e a carrega no Docker do *runner* com `load: true`. Em seguida gera o SBOM dessa imagem local e faz a varredura sobre ele. O *pull request* que introduz uma dependência vulnerável é reprovado pelo passo de varredura antes do *merge*, sem que nenhuma imagem seja enviada ao GHCR.

Arquivo completo: [`.github/workflows/08-artefato.yml`, linhas 53 a 74](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/08-artefato.yml#L53-L74).

```yaml
      - name: Construir a imagem sem publicar
        uses: docker/build-push-action@c3c9e263c25d99ce0380d002d59b67737d91b0dc  # v7.4.0
        with:
          context: apps/${{ matrix.componente }}
          push: false
          load: true
          tags: c3dm-${{ matrix.componente }}:pr
      - name: Gerar o SBOM da imagem local
        uses: anchore/sbom-action@dfcb83b97731532d72be422cbc51ee64adb6fd56  # v0.24.4
        with:
          image: c3dm-${{ matrix.componente }}:pr
          format: spdx-json
          output-file: sbom.spdx.json
          upload-artifact: false
      - name: Reprovar vulnerabilidade alta ou crítica com correção disponível
        uses: anchore/scan-action@11983a512817154c80a9db660c1a184be7513ed6  # v7.4.3
        with:
          sbom: sbom.spdx.json
          severity-cutoff: high
          only-fixed: true
          fail-build: true
          output-format: table
```

O SBOM é gerado pelo Syft por meio da *action* `anchore/sbom-action`, enquanto a varredura é feita pelo Grype por meio da `anchore/scan-action`. As duas ferramentas são de código aberto, rodam no *runner* e não exigem conta nem *token*. A varredura analisa o próprio SBOM, sem ler a imagem diretamente, para que o inventário analisado seja exatamente o que será atestado. A opção `severity-cutoff: high` reprova as severidades alta e crítica. A opção `only-fixed: true` limita a reprovação às vulnerabilidades que já têm versão corrigida, porque uma falha sem correção não pode ser resolvida pela equipe e bloquearia a esteira sem oferecer ação possível. A tabela com todas as vulnerabilidades encontradas, inclusive as que não reprovam, aparece no *log* do passo.

### SBOM, varredura e atestação na publicação

No *job* `publicar`, as etapas novas usam como referência o *digest* devolvido pela construção, sem recorrer à *tag*. Desse modo o inventário, a varredura e as atestações se referem ao conteúdo exato que foi publicado.

Arquivo completo: [`.github/workflows/08-artefato.yml`, linhas 104 a 143](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/08-artefato.yml#L104-L143).

```yaml
      - name: Construir e publicar a imagem uma única vez
        id: construir
        # ...
      - name: Gerar o SBOM da imagem publicada, pelo digest
        uses: anchore/sbom-action@dfcb83b97731532d72be422cbc51ee64adb6fd56  # v0.24.4
        with:
          image: ${{ env.REGISTRO }}-${{ matrix.componente }}@${{ steps.construir.outputs.digest }}
          # ...
          artifact-name: sbom-${{ matrix.componente }}.spdx.json
      - name: Reprovar vulnerabilidade alta ou crítica com correção disponível
        # ...
      - name: Atestar a proveniência da imagem aprovada na varredura
        uses: actions/attest@1e69f48acb82d1966a394da916b4c1698aa569d6  # v4.2.2
        with:
          subject-name: ${{ env.REGISTRO }}-${{ matrix.componente }}
          subject-digest: ${{ steps.construir.outputs.digest }}
          push-to-registry: true
      - name: Atestar o SBOM da imagem aprovada na varredura
        uses: actions/attest@1e69f48acb82d1966a394da916b4c1698aa569d6  # v4.2.2
        with:
          subject-name: ${{ env.REGISTRO }}-${{ matrix.componente }}
          subject-digest: ${{ steps.construir.outputs.digest }}
          sbom-path: sbom.spdx.json
          push-to-registry: true
```

A regra do cenário está na ordem dos passos, porque as atestações só são emitidas depois da varredura aprovada. Quando a varredura reprova, a imagem fica sem atestação no registro com a *tag* `sha-<sha7>`, porque a publicação já ocorreu. Essa imagem não chega a nenhum ambiente, porque o cenário 09 só dispara depois de uma execução do 08 com sucesso e porque a promoção manual confere as atestações. O SBOM de cada componente também fica disponível como artefato da execução, com o nome `sbom-api.spdx.json` ou `sbom-web.spdx.json`.

A *action* `actions/attest` emite a atestação de proveniência quando recebe apenas a imagem e a atestação do SBOM quando recebe também `sbom-path`. Com `push-to-registry: true`, cada atestação é gravada na API de atestações do GitHub e também no GHCR, ao lado da imagem. O *job* recebe três permissões a mais, que são a `id-token: write` para obter a identidade do *workflow* usada pelo Sigstore, a `attestations: write` para gravar as atestações e a `artifact-metadata: write` para registrar a imagem como artefato do repositório.

### Verificação antes de promover e de implantar

O *script* `verificar-atestacao.sh` recebe a imagem, o *digest* e o *sha* completo do *commit*. Ele exige as duas atestações e restringe quem pode tê-las emitido.

Arquivo completo: [`cenarios/20-cadeia-de-suprimentos/verificar-atestacao.sh`, linhas 33 a 45](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/20-cadeia-de-suprimentos/verificar-atestacao.sh#L33-L45).

```bash
for nome in proveniencia sbom; do
  if ! gh attestation verify "oci://${imagem}@${digest}" \
    --repo "$repositorio" \
    --signer-workflow "$workflow" \
    --source-ref refs/heads/main \
    --source-digest "$sha" \
    --predicate-type "${predicados[$nome]}" \
    --deny-self-hosted-runners >&2; then
    echo "::error::A imagem ${imagem}@${digest} não tem atestação de ${nome} válida do workflow 08 para o commit ${sha}." >&2
    exit 1
  fi
  echo "Atestação de ${nome} conferida para ${imagem}@${digest}."
done
```

O comando `gh attestation verify` busca as atestações do *digest* e confere a assinatura do Sigstore, enquanto cada uma das opções a seguir restringe o conjunto de atestações que a verificação aceita. A `--signer-workflow` recusa as atestações emitidas por qualquer *workflow* do repositório que não seja o `08-artefato.yml`. A `--source-ref` exige que a construção tenha rodado no ramo `main` e recusa as construções feitas em qualquer outro ramo. A `--source-digest` exige que a imagem tenha sido construída a partir do *commit* que se quer implantar. A `--deny-self-hosted-runners` recusa construções feitas fora dos *runners* hospedados pelo GitHub. A `--predicate-type` escolhe entre a proveniência SLSA e o SBOM SPDX.

O *job* `promover` do cenário 08 resolve o *sha* completo pela API do GitHub, lê o *digest* de `sha-<sha7>` de cada componente e confere as atestações antes de mover a *tag*. A *tag* do ambiente é então criada sobre o *digest* conferido, sem passar pela *tag* `sha-<sha7>`, para que nenhuma outra execução troque a imagem entre a verificação e a promoção.

Arquivo completo: [`.github/workflows/08-artefato.yml`, linhas 183 a 195](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/08-artefato.yml#L183-L195).

```yaml
      - name: Conferir as atestações de proveniência e de SBOM antes de promover
        id: atestacao
        env:
          SHA: ${{ steps.entradas.outputs.sha }}
          SHA7: ${{ steps.entradas.outputs.sha7 }}
          GH_TOKEN: ${{ github.token }}
        run: |
          for componente in api web; do
            imagem="${REGISTRO}-${componente}"
            digest=$(cenarios/08-artefato-unico/digest.sh "${imagem}:sha-${SHA7}")
            cenarios/20-cadeia-de-suprimentos/verificar-atestacao.sh "$imagem" "$digest" "$SHA"
            echo "digest_${componente}=${digest}" >> "$GITHUB_OUTPUT"
          done
```

No cenário 09, o *job* `preparar` faz a mesma verificação para a imagem da API logo depois de ler o *digest*, antes dos *jobs* `homologacao` e `producao`. A verificação vale para os dois gatilhos do cenário 09, inclusive a execução manual com um *sha* antigo.

Arquivo completo: [`.github/workflows/09-ambientes.yml`, linhas 67 a 72](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml#L67-L72).

```yaml
      - name: Conferir as atestações de proveniência e de SBOM antes de implantar
        env:
          SHA: ${{ steps.resolver.outputs.sha }}
          DIGEST: ${{ steps.imagem.outputs.digest }}
          GH_TOKEN: ${{ github.token }}
        run: cenarios/20-cadeia-de-suprimentos/verificar-atestacao.sh "${REGISTRO}-api" "$DIGEST" "$SHA"
```

Os dois *workflows* recebem a permissão `attestations: read`, suficiente para consultar as atestações. Os cenários 10 e 11 não repetem a verificação, porque implantam apenas imagens que já passaram pelo cenário 09 ou pela promoção manual.

### Correção da imagem-base do front-end

Na preparação do cenário, a varredura da imagem-base do front-end teria reprovado a imagem web. A imagem-base `nginxinc/nginx-unprivileged:1.29-alpine` é publicada com pacotes do Alpine que tinham vulnerabilidades altas e críticas já corrigidas em versões novas, entre eles `libssl3`, `libcrypto3` e `brotli-libs`. O `apps/web/Dockerfile` passou a atualizar os pacotes durante a construção com `apk upgrade --no-cache` e devolve o usuário sem privilégios logo em seguida. O episódio ilustra o motivo do cenário, porque a imagem ficou vulnerável por causa da imagem-base sem que o código da equipe tivesse mudado.

Arquivo completo: [`apps/web/Dockerfile`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/apps/web/Dockerfile).

```dockerfile
FROM nginxinc/nginx-unprivileged:1.29-alpine
USER root
RUN apk upgrade --no-cache
USER 101
```

Como a imagem é construída uma única vez, a atualização não quebra o artefato único do cenário 08. O que muda é que duas construções do mesmo *commit* em dias diferentes podem conter versões diferentes de pacotes, que o SBOM atestado registra para cada imagem.

### Arquivos do cenário

| Arquivo | Papel |
| --- | --- |
| [`cenarios/20-cadeia-de-suprimentos/verificar-atestacao.sh`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/cenarios/20-cadeia-de-suprimentos/verificar-atestacao.sh) | *Script* que exige as atestações de proveniência e de SBOM emitidas pelo *workflow* 08 no `main` para o *commit* informado. |
| [`.github/workflows/08-artefato.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/08-artefato.yml) | Varredura no *pull request*. SBOM, varredura e atestações na publicação. Verificação na promoção manual. |
| [`.github/workflows/09-ambientes.yml`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/.github/workflows/09-ambientes.yml) | Verificação das atestações antes de implantar em homologação e produção. |
| [`apps/web/Dockerfile`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/apps/web/Dockerfile) | Atualização dos pacotes da imagem-base do front-end. |
| [`tests/pipelines/test_20_cadeia_suprimentos.py`](https://github.com/arkhibr/devops-fluxos-c3dm/blob/main/tests/pipelines/test_20_cadeia_suprimentos.py) | Testes da ordem das etapas, das permissões e do *script* de verificação com um `gh` simulado. |

## Como executar

1. Abra um *pull request* que altere `apps/` e acompanhe o *job* `validar-imagem` do *workflow* `08 Artefato único`. O passo de varredura mostra a tabela de vulnerabilidades encontradas e é aprovado quando nenhuma delas é alta ou crítica com correção.
2. Para ver a reprovação, troque no `apps/web/Dockerfile` a linha `RUN apk upgrade --no-cache` por um comentário e abra um *pull request* de teste. A varredura volta a reprovar enquanto a imagem-base não for atualizada pelo fornecedor. Descarte o *pull request* depois.
3. Depois do *merge*, abra a execução do *job* `publicar` e confira no resumo da execução as atestações emitidas e os artefatos `sbom-api.spdx.json` e `sbom-web.spdx.json`. A página *Attestations* do repositório lista as mesmas atestações.
4. Confira a atestação localmente, com o *digest* da imagem: `gh attestation verify oci://ghcr.io/arkhibr/devops-fluxos-c3dm-api@<digest> --repo arkhibr/devops-fluxos-c3dm --signer-workflow arkhibr/devops-fluxos-c3dm/.github/workflows/08-artefato.yml`. Acrescente `--predicate-type https://spdx.dev/Document/v2.3` para conferir a do SBOM. Enquanto o pacote for privado, autentique o Docker no GHCR antes, com `gh auth token | docker login ghcr.io -u <usuario> --password-stdin` e um *token* com o escopo `read:packages`.
5. Acompanhe o *workflow* `09 Ambientes`. O passo `Conferir as atestações de proveniência e de SBOM antes de implantar` do *job* `preparar` mostra as duas atestações conferidas.
6. Para ver a recusa, execute a promoção manual com o *sha* de um *commit* publicado antes deste cenário, usando o comando `gh workflow run 08-artefato.yml -f sha=<sha7-antigo> -f ambiente=homologacao`. Como a imagem desse *commit* existe sem atestação, o *job* `promover` é reprovado antes de mover a *tag*.

## Como levar a prática a um sistema existente

1. Comece pelo SBOM e pela varredura em modo informativo, com `fail-build: false`, por algumas semanas. A lista inicial costuma ser longa, de modo que a equipe precisa de tempo para atualizar imagens-base e dependências antes de a varredura reprovar a esteira.
2. Ative a reprovação com `severity-cutoff: high` e `only-fixed: true`. Para uma vulnerabilidade que não se aplica ao sistema, registre a exceção com o motivo e uma data de revisão em um arquivo de configuração do Grype versionado no repositório, sem baixar o limite que vale para as demais vulnerabilidades.
3. Emita as atestações no mesmo *job* que constrói e publica, logo depois da varredura. Uma atestação emitida por outro *job* ou por outro *workflow* não prova que a imagem saiu daquela construção.
4. Confira as atestações em todo ponto que move uma imagem para um ambiente, com o *workflow* assinante, o ramo e o *commit* fixados. A verificação sem essas restrições aceita qualquer imagem assinada pelo repositório.
5. Na AWS, o mesmo controle pode ser feito na entrada do *cluster*. O Amazon ECR faz a varredura das imagens enviadas ao registro, enquanto no EKS as políticas de admissão do Kyverno ou do Sigstore *policy-controller* recusam imagens sem atestação válida. Em repositório privado, a atestação do GitHub exige o plano Enterprise Cloud.

## Fase de adoção e fontes

O cenário pertence à fase 4 da [trilha](../../docs/trilha.md), chamada Artefato, ambientes e infraestrutura. A fase inclui o cenário porque ele verifica a imagem publicada pelo cenário 08 antes de cada implantação. Ele exercita a capacidade *Pervasive security* do DORA, que trata da segurança presente em todo o ciclo de entrega. A verificação das atestações antes de cada implantação também integra as capacidades *Continuous delivery* e *Deployment automation*, que tratam da entrega contínua e da automação da implantação. No OWASP DSOMM, o cenário corresponde à atividade *SBOM of components*, que trata do inventário dos componentes e fica no nível 2. Ele também corresponde à atividade *Evaluation of the trust of used components*, que trata da avaliação da confiança nos componentes usados e fica no nível 2. A referência para a proveniência é a trilha de *build* do SLSA v1.2. A documentação do GitHub sobre atestações de artefatos afirma que a atestação, por si só, oferece o nível 2 de *build* do SLSA v1.0. A mesma página indica que o nível 3 exige construir o artefato em um *workflow* reutilizável que isole a construção do *workflow* que o chama. Como o cenário 08 constrói a imagem no próprio *workflow*, o cenário corresponde ao nível 2 de *build*.

As fontes são a documentação de atestações de artefatos do GitHub (https://docs.github.com/actions/security-for-github-actions/using-artifact-attestations/using-artifact-attestations-to-establish-provenance-for-builds), a do comando `gh attestation verify` (https://cli.github.com/manual/gh_attestation_verify), a especificação de proveniência do SLSA (https://slsa.dev/spec/v1.0/provenance), a especificação SPDX (https://spdx.dev/) e a documentação do Syft (https://github.com/anchore/syft) e do Grype (https://github.com/anchore/grype). A página [Modelos de referência](../../docs/modelos-de-referencia.md) descreve o DORA e o OWASP DSOMM e explica o critério usado em cada fase da trilha. A afirmação sobre os níveis do SLSA está na página de conceitos de atestações de artefatos do GitHub, em https://docs.github.com/en/actions/concepts/security/artifact-attestations, e a trilha de *build* do SLSA v1.2 está descrita em https://slsa.dev/spec/v1.2/build-track-basics.
