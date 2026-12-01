#!/usr/bin/env bash
# Confere, pela API da AWS, que os recursos descritos no Terraform existem.
# Uso: conferir-recursos.sh <prefixo> <ambiente> [<ambiente> ...]
# O endereço do emulador vem de AWS_ENDPOINT_URL. Sem essa variável, a AWS CLI
# consulta a conta real das credenciais do ambiente.
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "Uso: $0 <prefixo> <ambiente> [<ambiente> ...]" >&2
  exit 2
fi

prefixo="$1"
shift
falhas=0

falhar() {
  echo "::error::$1"
  falhas=$((falhas + 1))
}

for ambiente in "$@"; do
  bucket="${prefixo}-${ambiente}-web"

  if aws s3api head-bucket --bucket "$bucket" > /dev/null 2>&1; then
    echo "ok: bucket ${bucket} existe"
  else
    falhar "O bucket ${bucket} não existe."
    continue
  fi

  versionamento=$(aws s3api get-bucket-versioning --bucket "$bucket" --query Status --output text)
  [ "$versionamento" = "Enabled" ] && echo "ok: versionamento ligado em ${bucket}" \
    || falhar "O versionamento de ${bucket} está '${versionamento}', esperado Enabled."

  bloqueios=$(aws s3api get-public-access-block --bucket "$bucket" \
    --query 'PublicAccessBlockConfiguration.[BlockPublicAcls,BlockPublicPolicy,IgnorePublicAcls,RestrictPublicBuckets]' \
    --output text)
  [ "$bloqueios" = "True	True	True	True" ] && echo "ok: acesso público bloqueado em ${bucket}" \
    || falhar "O bloqueio de acesso público de ${bucket} está incompleto: ${bloqueios}."

  for chave in app_env bucket_web; do
    nome="/${prefixo}/${ambiente}/${chave}"
    if ! valor=$(aws ssm get-parameter --name "$nome" --query Parameter.Value --output text 2> /dev/null); then
      falhar "O parâmetro ${nome} não existe no SSM."
      continue
    fi
    case "$chave" in
      app_env) esperado="$ambiente" ;;
      bucket_web) esperado="$bucket" ;;
    esac
    [ "$valor" = "$esperado" ] && echo "ok: ${nome} = ${valor}" \
      || falhar "O parâmetro ${nome} vale '${valor}', esperado '${esperado}'."
  done
done

if [ "$falhas" -gt 0 ]; then
  echo "${falhas} verificação(ões) falharam." >&2
  exit 1
fi
echo "Todos os recursos conferem."
