locals {
  nome_bucket = "${var.prefixo}-${var.ambiente}-web"
  raiz_ssm    = "/${var.prefixo}/${var.ambiente}"
  tags = {
    projeto        = var.prefixo
    ambiente       = var.ambiente
    gerenciado_por = "terraform"
  }
}

# Bucket que guardará o front-end publicado do ambiente. Ele fica sem tags de
# propósito: desde a versão 6.23, o provedor AWS lê as tags de bucket pela API
# S3 Control, que o emulador Moto não reproduz. Com tags, todo plano mostraria
# uma alteração inexistente. Em uma conta real, as tags podem voltar aqui.
resource "aws_s3_bucket" "web" {
  bucket = local.nome_bucket
}

# O versionamento guarda as versões anteriores dos arquivos e permite voltar atrás.
resource "aws_s3_bucket_versioning" "web" {
  bucket = aws_s3_bucket.web.id

  versioning_configuration {
    status = "Enabled"
  }
}

# Nenhum acesso público direto ao bucket. A publicação para usuários, quando
# existir, passa por uma distribuição na frente dele.
resource "aws_s3_bucket_public_access_block" "web" {
  bucket = aws_s3_bucket.web.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "web" {
  bucket = aws_s3_bucket.web.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Configuração não sensível do ambiente, lida pela aplicação ou pela esteira.
resource "aws_ssm_parameter" "app_env" {
  name        = "${local.raiz_ssm}/app_env"
  description = "Nome do ambiente, equivalente à variável APP_ENV do cenário 09."
  type        = "String"
  value       = var.ambiente
  tags        = local.tags
}

resource "aws_ssm_parameter" "bucket_web" {
  name        = "${local.raiz_ssm}/bucket_web"
  description = "Bucket onde a esteira publica o front-end do ambiente."
  type        = "String"
  value       = aws_s3_bucket.web.bucket
  tags        = local.tags
}
