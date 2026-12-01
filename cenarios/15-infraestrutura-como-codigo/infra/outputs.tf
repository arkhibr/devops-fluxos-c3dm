output "buckets_web" {
  description = "Bucket do front-end de cada ambiente."
  value       = { for nome, ambiente in module.ambiente : nome => ambiente.bucket_web }
}

output "parametros" {
  description = "Parâmetros de configuração publicados no SSM, por ambiente."
  value       = { for nome, ambiente in module.ambiente : nome => ambiente.parametros }
}
