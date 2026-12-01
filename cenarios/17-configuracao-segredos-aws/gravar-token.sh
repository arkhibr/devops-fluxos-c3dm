#!/usr/bin/env bash
# Gera um token aleatório e o grava como valor atual do segredo informado no
# Secrets Manager, sem exibi-lo. É o equivalente, na AWS, ao `gh secret set`
# do cenário 09. O segredo precisa existir: o Terraform o cria.
# Com AWS_ENDPOINT_URL definida, grava no emulador; sem ela, na conta real.
# Uso: gravar-token.sh <nome-do-segredo>
set -euo pipefail

segredo="${1:-}"
if ! [[ "$segredo" =~ ^[A-Za-z0-9/_+=.@-]+$ ]]; then
  echo "Uso: $0 <nome-do-segredo>" >&2
  exit 2
fi

# O valor segue por entrada padrão para não aparecer na lista de processos,
# no terminal nem no log da execução. O `tr` tira a quebra de linha final,
# que viraria parte do token.
openssl rand -hex 20 | tr -d '\n' \
  | aws secretsmanager put-secret-value --secret-id "$segredo" \
      --secret-string file:///dev/stdin --query VersionId --output text \
  | sed "s|^|Nova versão do segredo ${segredo}: |"
