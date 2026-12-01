#!/usr/bin/env bash
# Publica o front-end já compilado no bucket de um ambiente.
# Uso: publicar.sh <prefixo> <ambiente> <pasta-dist> <versao>
# O bucket e o nome do ambiente vêm dos parâmetros do SSM criados pelo
# cenário 15, e não do build nem do workflow. O endereço do emulador vem de
# AWS_ENDPOINT_URL; sem essa variável, a AWS CLI usa a conta real.
set -euo pipefail

if [ "$#" -ne 4 ]; then
  echo "Uso: $0 <prefixo> <ambiente> <pasta-dist> <versao>" >&2
  exit 2
fi

prefixo="$1"
ambiente="$2"
dist="$3"
versao="$4"

if [ ! -f "${dist}/index.html" ]; then
  echo "::error::${dist}/index.html não existe. Baixe o artefato web-dist antes de publicar."
  exit 1
fi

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

echo "Publicado: s3://${bucket}/index.html e s3://${bucket}/config.json"
