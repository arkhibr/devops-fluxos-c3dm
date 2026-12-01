# Cada ambiente recebe a mesma infraestrutura pelo módulo `ambiente`. Acrescentar
# um ambiente é acrescentar um nome à variável `ambientes`, sem copiar código.
module "ambiente" {
  source   = "./modulos/ambiente"
  for_each = var.ambientes

  prefixo  = var.prefixo
  ambiente = each.key
}
