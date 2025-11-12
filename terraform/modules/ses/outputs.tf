# -----------------------------------------------------------------------------
# SES MODULE - OUTPUTS
# Exported values for use in other modules
# -----------------------------------------------------------------------------

output "domain_identity_arn" {
  description = "ARN of the SES domain identity"
  value       = aws_ses_domain_identity.main.arn
}

output "domain_identity_verification_token" {
  description = "Domain verification token"
  value       = aws_ses_domain_identity.main.verification_token
}

output "dkim_tokens" {
  description = "DKIM tokens for email authentication"
  value       = aws_ses_domain_dkim.main.dkim_tokens
}

output "verified_domain" {
  description = "Verified domain name for sending emails"
  value       = aws_ses_domain_identity.main.domain
}

output "from_email_arn" {
  description = "ARN of the from email identity (if created)"
  value       = var.from_email != "" ? aws_ses_email_identity.from[0].arn : null
}

output "configuration_set_name" {
  description = "Name of the SES configuration set"
  value       = var.create_configuration_set ? aws_ses_configuration_set.main[0].name : null
}

output "configuration_set_arn" {
  description = "ARN of the SES configuration set"
  value       = var.create_configuration_set ? aws_ses_configuration_set.main[0].arn : null
}

output "ses_send_email_policy_arn" {
  description = "ARN of the IAM policy for sending emails via SES"
  value       = aws_iam_policy.ses_send_email.arn
}

output "ses_smtp_endpoint" {
  description = "SMTP endpoint for the region"
  value       = "email-smtp.${data.aws_region.current.name}.amazonaws.com"
}

output "sns_topic_arn" {
  description = "ARN of the SNS topic for SES events (bounces/complaints)"
  value       = var.create_configuration_set ? aws_sns_topic.ses_events[0].arn : null
}

output "sns_topic_name" {
  description = "Name of the SNS topic for SES events"
  value       = var.create_configuration_set ? aws_sns_topic.ses_events[0].name : null
}

output "email_templates" {
  description = "Map of email template names"
  value = {
    client_verified              = aws_ses_template.client_verified.name
    client_welcome               = aws_ses_template.client_welcome.name
    client_updated               = aws_ses_template.client_updated.name
    client_deleted               = aws_ses_template.client_deleted.name
    client_verification_rejected = aws_ses_template.client_verification_rejected.name
  }
}
