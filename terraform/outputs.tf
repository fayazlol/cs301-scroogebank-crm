output "cloudfront_domain_name" {
  description = "The domain name of the CloudFront distribution."
  value       = module.cloudfront.distribution_domain_name
}

output "alb_dns_name" {
  description = "The DNS name of the Application Load Balancer."
  value       = module.alb.dns_name
}

output "acm_certificate_arn_cloudfront" {
  description = "The ARN of the CloudFront ACM certificate."
  value       = module.acm_cloudfront.certificate_arn
}

output "acm_certificate_arn_alb" {
  description = "The ARN of the ALB ACM certificate."
  value       = module.acm_alb.certificate_arn
}

output "ecr_repository_urls" {
  description = "A map of the ECR repository URLs for each microservice."
  value       = { for k, v in module.ecs_services : k => v.ecr_repository_url }
}

# --- Cognito Outputs ---
output "cognito_user_pool_id" {
  description = "The ID of the Cognito User Pool"
  value       = module.cognito.user_pool_id
}

output "cognito_user_pool_client_id" {
  description = "The ID of the Cognito User Pool Client"
  value       = module.cognito.user_pool_client_id
}

output "cognito_identity_pool_id" {
  description = "The ID of the Cognito Identity Pool"
  value       = module.cognito.identity_pool_id
}

output "cognito_domain_url" {
  description = "The full URL for the Cognito hosted UI"
  value       = module.cognito.cognito_domain_url
}

# --- S3 Bucket Outputs ---
output "frontend_bucket_name" {
  description = "The name of the frontend S3 bucket"
  value       = module.s3.bucket_ids["frontend"]
}

output "documents_bucket_name" {
  description = "The name of the documents S3 bucket"
  value       = module.s3.bucket_ids["documents"]
}

# --- Network Outputs ---
output "vpc_id" {
  description = "The ID of the VPC"
  value       = module.network.vpc_id
}

output "database_endpoint" {
  description = "The endpoint of the RDS Aurora database"
  value       = module.database.db_cluster_endpoint
}

# --- Route 53 Outputs ---
output "route53_zone_id" {
  description = "The ID of the Route 53 hosted zone"
  value       = aws_route53_zone.main.zone_id
}

output "route53_name_servers" {
  description = "The name servers for the Route 53 hosted zone (configure these with your domain registrar)"
  value       = aws_route53_zone.main.name_servers
}

output "domain_name" {
  description = "The custom domain name configured for the application"
  value       = var.domain_name
}
