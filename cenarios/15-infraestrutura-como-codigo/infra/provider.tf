# O mesmo código atende o emulador e uma conta AWS real. A única diferença é o
# endereço das APIs: com `endpoint_emulador` nulo, o provedor usa os endpoints
# oficiais da AWS e as credenciais do ambiente. As credenciais nunca ficam aqui.
provider "aws" {
  region = var.regiao

  # O emulador responde em http://localhost:5000 e não tem DNS para
  # <bucket>.localhost, por isso o S3 é acessado pelo caminho da URL.
  s3_use_path_style = var.endpoint_emulador != null

  endpoints {
    s3        = var.endpoint_emulador
    s3control = var.endpoint_emulador
    ssm       = var.endpoint_emulador
    sts       = var.endpoint_emulador
  }
}
