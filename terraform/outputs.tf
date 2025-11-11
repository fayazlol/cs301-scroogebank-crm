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

output "cloudfront_distribution_id" {
  value = module.cloudfront.distribution_id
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

output "cognito_jwks_uri" {
  value       = module.cognito.jwks_uri
  description = "JWKS URI for backend JWT validation"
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

# ------------------------------------------------------------------------------
# SES OUTPUTS
# ------------------------------------------------------------------------------
output "ses_domain_identity_arn" {
  value       = module.ses.domain_identity_arn
  description = "ARN of the SES domain identity for sending emails"
}

output "ses_verified_domain" {
  value       = module.ses.verified_domain
  description = "Verified domain for sending emails"
}

output "ses_configuration_set_name" {
  value       = module.ses.configuration_set_name
  description = "SES configuration set name for email tracking"
}

output "ses_send_email_policy_arn" {
  value       = module.ses.ses_send_email_policy_arn
  description = "IAM policy ARN for Lambda functions to send emails"
}

output "ses_smtp_endpoint" {
  value       = module.ses.ses_smtp_endpoint
  description = "SMTP endpoint for the region"
}

output "ses_sns_topic_arn" {
  value       = module.ses.sns_topic_arn
  description = "SNS topic ARN for SES bounce/complaint notifications"
}

output "ses_email_templates" {
  value       = module.ses.email_templates
  description = "Map of SES email template names"
}

# ------------------------------------------------------------------------------
# EMAIL QUEUE OUTPUTS
# ------------------------------------------------------------------------------
output "email_queue_url" {
  value       = module.email_queue.queue_url
  description = "URL of the email queue for sending messages"
}

output "email_queue_arn" {
  value       = module.email_queue.queue_arn
  description = "ARN of the email queue"
}
