#!/usr/bin/env bash
# Confere que a tag de um ambiente aponta para o digest aprovado, tanto no registro
# quanto na imagem que o Docker baixou para executar os contêineres.
# A segunda conferência detecta uma tag movida entre a promoção e a implantação.
# Uso: conferir-digest.sh <imagem> <tag> <digest>
set -euo pipefail

if [ "$#" -ne 3 ]; then
  echo "Uso: $0 <imagem> <tag> <digest>" >&2
  exit 2
fi
imagem="$1"
tag="$2"
esperado="$3"
pasta="$(dirname "$0")"

no_registro=$("$pasta/digest.sh" "${imagem}:${tag}")
if [ "$no_registro" != "$esperado" ]; then
  echo "::error::No registro, ${imagem}:${tag} aponta para ${no_registro}, esperado ${esperado}." >&2
  exit 1
fi

# O armazenamento clássico do Docker guarda o digest do registro em RepoDigests.
# O armazenamento do containerd usa o próprio digest como identificador da imagem.
local_=$(docker image inspect "${imagem}:${tag}" --format '{{.Id}}{{range .RepoDigests}} {{.}}{{end}}')
for referencia in $local_; do
  if [ "$referencia" = "$esperado" ] || [ "$referencia" = "${imagem}@${esperado}" ]; then
    echo "${imagem}:${tag} em execução: ${esperado}"
    exit 0
  fi
done
echo "::error::A imagem local ${imagem}:${tag} não corresponde a ${esperado}: ${local_}" >&2
exit 1
