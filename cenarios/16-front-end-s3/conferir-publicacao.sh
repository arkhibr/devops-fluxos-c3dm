#!/usr/bin/env bash
# Baixa o que foi publicado no bucket de um ambiente e confere com o artefato.
# Uso: conferir-publicacao.sh <prefixo> <ambiente> <pasta-dist> <versao>
# O endereço do emulador vem de AWS_ENDPOINT_URL; sem essa variável, a AWS CLI
# consulta a conta real.
set -euo pipefail

if [ "$#" -ne 4 ]; then
  echo "Uso: $0 <prefixo> <ambiente> <pasta-dist> <versao>" >&2
  exit 2
fi

prefixo="$1"
ambiente="$2"
dist="$3"
versao="$4"
falhas=0

falhar() {
  echo "::error::$1"
  falhas=$((falhas + 1))
}

bucket=$(aws ssm get-parameter --name "/${prefixo}/${ambiente}/bucket_web" --query Parameter.Value --output text)
baixados=$(mktemp -d)
trap 'rm -rf "$baixados"' EXIT

# A versão que o navegador recebe está no index.html baixado do bucket.
if ! aws s3 cp "s3://${bucket}/index.html" "${baixados}/index.html" --no-progress > /dev/null; then
  falhar "s3://${bucket}/index.html não existe."
else
  publicada=$(sed -n 's/.*<meta name="versao" content="\([^"]*\)".*/\1/p' "${baixados}/index.html")
  if [ "$publicada" = "$versao" ]; then
    echo "ok: ${bucket}/index.html está na versão ${versao}"
  else
    falhar "${bucket}/index.html está na versão '${publicada}', esperado '${versao}'."
  fi

  cache=$(aws s3api head-object --bucket "$bucket" --key index.html --query CacheControl --output text)
  if [ "$cache" = "no-cache" ]; then
    echo "ok: index.html com Cache-Control no-cache"
  else
    falhar "index.html tem Cache-Control '${cache}', esperado no-cache."
  fi
fi

# Cada arquivo do artefato precisa estar no bucket byte a byte, sem recompilação.
total=0
antes=$falhas
while IFS= read -r -d '' arquivo; do
  chave="${arquivo#"${dist}"/}"
  total=$((total + 1))
  if ! aws s3 cp "s3://${bucket}/${chave}" "${baixados}/objeto" --no-progress > /dev/null 2>&1; then
    falhar "s3://${bucket}/${chave} não existe."
  elif ! cmp -s "$arquivo" "${baixados}/objeto"; then
    falhar "s3://${bucket}/${chave} difere do artefato."
  fi
done < <(find "$dist" -type f -print0)
if [ "$falhas" -eq "$antes" ]; then
  echo "ok: ${total} arquivo(s) do artefato idênticos em ${bucket}"
fi

# A configuração vem do ambiente, não do build.
if ! config=$(aws s3 cp "s3://${bucket}/config.json" - 2> /dev/null); then
  falhar "s3://${bucket}/config.json não existe."
else
  if [ "$(jq -r .ambiente <<< "$config")" = "$ambiente" ] && [ "$(jq -r .versao <<< "$config")" = "$versao" ]; then
    echo "ok: config.json = $(jq -c . <<< "$config")"
  else
    falhar "config.json de ${bucket} é $(jq -c . <<< "$config"), esperado ambiente ${ambiente} e versão ${versao}."
  fi
fi

if [ "$falhas" -gt 0 ]; then
  echo "${falhas} verificação(ões) falharam em ${ambiente}." >&2
  exit 1
fi
echo "Publicação de ${ambiente} confere."
