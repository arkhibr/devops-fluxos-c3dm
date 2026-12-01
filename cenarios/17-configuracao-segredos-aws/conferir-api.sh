#!/usr/bin/env bash
# Confere a API em execução em URL_API (padrão http://127.0.0.1:8080) contra a configuração do
# ambiente guardada na AWS:
#   1. /api/v1/versao devolve o ambiente gravado no SSM;
#   2. /api/v1/acesso aceita o token do Secrets Manager e recusa outro valor;
#   3. o token não aparece no log do contêiner.
# Uso: conferir-api.sh <prefixo> <ambiente> <arquivo-compose>
set -euo pipefail

prefixo="${1:-}"
ambiente="${2:-}"
compose="${3:-}"
if [ -z "$prefixo" ] || [ -z "$ambiente" ] || [ ! -f "$compose" ]; then
  echo "Uso: $0 <prefixo> <ambiente> <arquivo-compose>" >&2
  exit 2
fi
url="${URL_API:-http://127.0.0.1:8080}"
falhas=0

ok() { echo "ok: $1"; }
falha() { echo "::error::$1"; falhas=$((falhas + 1)); }

esperado=$(aws ssm get-parameter --name "/${prefixo}/${ambiente}/app_env" --query Parameter.Value --output text)
resposta=$(curl -fsS "${url}/api/v1/versao")
echo "Resposta de /api/v1/versao: ${resposta}"
recebido=$(jq -r .ambiente <<< "$resposta")
if [ "$recebido" = "$esperado" ] && [ "$recebido" = "$ambiente" ]; then
  ok "a API informa o ambiente ${recebido}, lido do SSM"
else
  falha "Esperado ambiente=${esperado}, recebido ambiente=${recebido}."
fi

token=$(aws secretsmanager get-secret-value --secret-id "${prefixo}/${ambiente}/token_demonstracao" \
  --query SecretString --output text)
# A partir daqui, o runner troca o valor por *** se ele aparecer no log.
echo "::add-mask::${token}"

codigo=$(curl -sS -o /dev/null -w '%{http_code}' -H "X-Token-Demonstracao: ${token}" "${url}/api/v1/acesso")
if [ "$codigo" = "200" ]; then ok "o token do Secrets Manager é aceito"; else falha "Com o token certo, esperado 200, recebido ${codigo}."; fi

codigo=$(curl -sS -o /dev/null -w '%{http_code}' -H "X-Token-Demonstracao: token-errado" "${url}/api/v1/acesso")
if [ "$codigo" = "401" ]; then ok "um token diferente é recusado"; else falha "Com token errado, esperado 401, recebido ${codigo}."; fi

if docker compose -f "$compose" logs --no-color 2>&1 | grep -qF -- "$token"; then
  falha "O token aparece no log do contêiner."
else
  ok "o token não aparece no log do contêiner"
fi

if [ "$falhas" -gt 0 ]; then
  echo "${falhas} verificação(ões) falharam."
  exit 1
fi
echo "A API do ambiente ${ambiente} confere com a configuração da AWS."
