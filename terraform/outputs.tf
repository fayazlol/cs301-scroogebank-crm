# Essential outputs only
output "domain_name" {
  value = var.domain_name
}

output "alb_dns_name" {
  value = module.alb.dns_name
}

output "cloudfront_domain_name" {
  value = module.cloudfront.distribution_domain_name
}

output "cognito_user_pool_id" {
  value = module.cognito.user_pool_id
}

output "cognito_frontend_client_id" {
  value = module.cognito.user_pool_client_id
}

output "cognito_identity_pool_id" {
  value = module.cognito.identity_pool_id
}

output "cognito_domain_url" {
  value = module.cognito.cognito_domain_url
}

output "cognito_backend_client_id" {
  value = module.cognito.backend_client_id
}

output "cognito_backend_client_secret" {
  value     = module.cognito.backend_client_secret
  sensitive = true
}

output "cognito_jwks_uri" {
  value = module.cognito.jwks_uri
}

output "route53_name_servers" {
  value = aws_route53_zone.main.name_servers
}

output "frontend_bucket_name" {
  value = module.s3.bucket_ids["frontend"]
}

output "sftp_secret_name" {
  value = aws_secretsmanager_secret.sftp_credentials.name
}
