#!/usr/bin/env bash
# Aponta a tag de um ambiente para um digest já publicado, sem reconstruir a imagem,
# e confere no registro que a tag passou a apontar para esse digest.
# Quando executado no GitHub Actions, grava em GITHUB_OUTPUT o digest para o qual a
# tag apontava antes, em `anterior`, vazio se a tag não existia. Esse valor permite
# devolver a tag ao estado anterior se a implantação falhar.
# Uso: promover-tag.sh <imagem> <digest> <homologacao|producao>
set -euo pipefail

if [ "$#" -ne 3 ]; then
  echo "Uso: $0 <imagem> <digest> <homologacao|producao>" >&2
  exit 2
fi
imagem="$1"
digest="$2"
ambiente="$3"
pasta="$(dirname "$0")"

if ! [[ "$digest" =~ ^sha256:[0-9a-f]{64}$ ]]; then
  echo "::error::Digest inválido: ${digest}" >&2
  exit 1
fi
case "$ambiente" in
  homologacao | producao) ;;
  *)
    echo "::error::Ambiente inválido: ${ambiente}. Use homologacao ou producao." >&2
    exit 1
    ;;
esac

anterior=$("$pasta/digest.sh" "${imagem}:${ambiente}" 2>/dev/null || true)
docker buildx imagetools create -t "${imagem}:${ambiente}" "${imagem}@${digest}"
atual=$("$pasta/digest.sh" "${imagem}:${ambiente}")
if [ "$atual" != "$digest" ]; then
  echo "::error::A tag ${ambiente} aponta para ${atual}, esperado ${digest}." >&2
  exit 1
fi
echo "Tag ${ambiente}: ${anterior:-(nova)} -> ${digest}"
if [ -n "${GITHUB_OUTPUT:-}" ]; then
  echo "anterior=${anterior}" >> "$GITHUB_OUTPUT"
fi
