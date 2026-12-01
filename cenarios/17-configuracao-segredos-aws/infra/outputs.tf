output "caminhos_ssm" {
  description = "Caminho do SSM que a API lê em cada ambiente (variável AWS_SSM_CAMINHO)."
  value       = { for nome in var.ambientes : nome => "/${var.prefixo}/${nome}/" }
}

output "segredos" {
  description = "Nome do segredo do token em cada ambiente (variável AWS_SEGREDO_TOKEN)."
  value       = { for nome, segredo in aws_secretsmanager_secret.token_demonstracao : nome => segredo.name }
}
