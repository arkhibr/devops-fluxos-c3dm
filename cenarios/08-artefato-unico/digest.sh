#!/usr/bin/env bash
# Imprime o digest do manifesto que uma referência aponta no registro, no formato
# sha256:<64 caracteres hexadecimais>. A referência pode ser imagem:tag ou imagem@digest.
# Uso: digest.sh <referencia>
set -euo pipefail

if [ "$#" -ne 1 ]; then
  echo "Uso: $0 <referencia>" >&2
  exit 2
fi
referencia="$1"

if ! digest=$(docker buildx imagetools inspect "$referencia" --format '{{json .Manifest.Digest}}' 2>/dev/null); then
  echo "::error::A referência ${referencia} não existe no registro." >&2
  exit 1
fi
digest="${digest//\"/}"
if ! [[ "$digest" =~ ^sha256:[0-9a-f]{64}$ ]]; then
  echo "::error::Digest inesperado para ${referencia}: ${digest}" >&2
  exit 1
fi
echo "$digest"
