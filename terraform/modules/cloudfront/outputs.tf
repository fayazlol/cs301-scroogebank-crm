output "distribution_id" {
  description = "The ID of the CloudFront distribution."
  value       = aws_cloudfront_distribution.main.id
}

output "distribution_arn" {
  description = "The ARN of the CloudFront distribution."
  value       = aws_cloudfront_distribution.main.arn
}

output "distribution_domain_name" {
  description = "The domain name of the CloudFront distribution."
  value       = aws_cloudfront_distribution.main.domain_name
}

output "domain_name" {
  description = "The domain name of the CloudFront distribution (alias for distribution_domain_name)."
  value       = aws_cloudfront_distribution.main.domain_name
}

output "hosted_zone_id" {
  description = "The CloudFront Route 53 zone ID (always Z2FDTNDATAQYW2 for all CloudFront distributions)."
  value       = aws_cloudfront_distribution.main.hosted_zone_id
}
