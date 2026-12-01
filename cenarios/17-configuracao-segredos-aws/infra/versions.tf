terraform {
  required_version = ">= 1.9.0, < 2.0.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  # Estado local, como no cenário 15: a infraestrutura do emulador some ao fim
  # da execução. Para uma conta real, veja o backend S3 no README do cenário 15.
}
