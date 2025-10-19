output "certificate_arn" {
  description = "The ARN of the ACM certificate."
  value       = aws_acm_certificate.main.arn
}

output "domain_validation_options" {
  description = "A list of domain validation options for the certificate."
  value       = aws_acm_certificate.main.domain_validation_options
}

output "validation_options" {
  description = "Domain validation options from the ACM certificate (alias for domain_validation_options)."
  value       = aws_acm_certificate.main.domain_validation_options
}
