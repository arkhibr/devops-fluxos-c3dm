output "bucket_web" {
  description = "Nome do bucket do front-end."
  value       = aws_s3_bucket.web.bucket
}

output "parametros" {
  description = "Nomes dos parâmetros publicados no SSM."
  value       = [aws_ssm_parameter.app_env.name, aws_ssm_parameter.bucket_web.name]
}
