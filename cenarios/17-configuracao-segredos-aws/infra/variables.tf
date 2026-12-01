variable "prefixo" {
  description = "Prefixo dos nomes. Em uma conta AWS real, o nome de bucket precisa ser único no mundo inteiro."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]{2,30}[a-z0-9]$", var.prefixo))
    error_message = "O prefixo deve ter de 4 a 32 caracteres: letras minúsculas, números e hífens, sem hífen nas pontas."
  }
}

variable "ambientes" {
  description = "Ambientes que recebem a mesma infraestrutura, um conjunto de recursos por ambiente."
  type        = set(string)
  default     = ["homologacao", "producao"]

  validation {
    condition     = alltrue([for a in var.ambientes : can(regex("^[a-z]+$", a))])
    error_message = "Cada ambiente deve ter apenas letras minúsculas, como homologacao."
  }
}

variable "regiao" {
  description = "Região da AWS."
  type        = string
  default     = "sa-east-1"
}

variable "endpoint_emulador" {
  description = "Endereço do emulador da AWS, como http://localhost:5000. Nulo para usar a AWS real."
  type        = string
  default     = null
}
