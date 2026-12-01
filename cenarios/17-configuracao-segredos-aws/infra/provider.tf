# Mesmo provedor do cenário 15, com o endpoint do Secrets Manager acrescentado.
# Com `endpoint_emulador` nulo, o provedor usa os endpoints oficiais da AWS.
provider "aws" {
  region = var.regiao

  s3_use_path_style = var.endpoint_emulador != null

  endpoints {
    s3             = var.endpoint_emulador
    s3control      = var.endpoint_emulador
    secretsmanager = var.endpoint_emulador
    ssm            = var.endpoint_emulador
    sts            = var.endpoint_emulador
  }
}
