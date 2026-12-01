terraform {
  required_version = ">= 1.9.0, < 2.0.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  # Sem bloco `backend`, o estado fica no arquivo local terraform.tfstate.
  # Com o emulador isso basta, porque a infraestrutura some ao fim da execução.
  # Para uma conta AWS real, o README mostra o backend S3 com bloqueio de estado.
}
