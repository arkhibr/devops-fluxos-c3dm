# A configuração não sensível vem do mesmo módulo do cenário 15: bucket do
# front-end e parâmetros /<prefixo>/<ambiente>/app_env e bucket_web no SSM.
module "ambiente" {
  source   = "../../15-infraestrutura-como-codigo/infra/modulos/ambiente"
  for_each = var.ambientes

  prefixo  = var.prefixo
  ambiente = each.key
}

# O segredo de cada ambiente, equivalente ao TOKEN_DEMONSTRACAO do cenário 09.
# O Terraform cria só o recipiente. O valor é gravado fora dele, pelo script
# gravar-token.sh, para não ficar no código nem no arquivo de estado, que
# guarda em texto puro tudo o que o Terraform escreve.
resource "aws_secretsmanager_secret" "token_demonstracao" {
  for_each = var.ambientes

  name        = "${var.prefixo}/${each.key}/token_demonstracao"
  description = "Token de demonstração lido pela API do ambiente ${each.key}."

  tags = {
    projeto        = var.prefixo
    ambiente       = each.key
    gerenciado_por = "terraform"
  }
}
