output "cloudfront_domain_name" {
  description = "The domain name of the CloudFront distribution."
  value       = module.cloudfront.distribution_domain_name
}

output "alb_dns_name" {
  description = "The DNS name of the Application Load Balancer."
  value       = module.alb.dns_name
}

output "acm_certificate_arn" {
  description = "The ARN of the main ACM certificate."
  value       = aws_acm_certificate.main.arn
}

output "ecr_repository_urls" {
  description = "A map of the ECR repository URLs for each microservice."
  value       = { for k, v in module.ecs_services : k => v.ecr_repository_url }
}

