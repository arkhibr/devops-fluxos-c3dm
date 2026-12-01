#!/usr/bin/env bash
# Confere, antes de promover ou implantar uma imagem, que ela tem as duas atestações exigidas
# pelo cenário 20: a de proveniência (SLSA) e a do SBOM (SPDX). As duas precisam ter sido
# assinadas pelo workflow 08 deste repositório, rodando no main, a partir do commit informado.
# Uso: verificar-atestacao.sh <imagem> <digest> <sha-completo-do-commit>
set -euo pipefail

if [ "$#" -ne 3 ]; then
  echo "Uso: $0 <imagem> <digest> <sha-completo-do-commit>" >&2
  exit 2
fi
imagem="$1"
digest="$2"
sha="$3"

if ! [[ "$digest" =~ ^sha256:[0-9a-f]{64}$ ]]; then
  echo "::error::Digest inválido: ${digest}" >&2
  exit 1
fi
if ! [[ "$sha" =~ ^[0-9a-f]{40}$ ]]; then
  echo "::error::O sha do commit deve ter 40 caracteres hexadecimais: ${sha}" >&2
  exit 1
fi

repositorio="${REPOSITORIO_ATESTACAO:-arkhibr/devops-fluxos-c3dm}"
workflow="${repositorio}/.github/workflows/08-artefato.yml"

declare -A predicados=(
  [proveniencia]="https://slsa.dev/provenance/v1"
  [sbom]="https://spdx.dev/Document/v2.3"
)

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
