output "cloudfront_domain_name" {
  description = "The domain name of the CloudFront distribution."
  value       = module.cloudfront.distribution_domain_name
}

output "alb_dns_name" {
  description = "The DNS name of the Application Load Balancer."
  value       = module.alb.dns_name
}

output "alb_listener_arn" {
  description = "The ARN of the ALB HTTP listener"
  value       = module.alb.listener_arn
}

output "acm_certificate_arn_cloudfront" {
  description = "The ARN of the CloudFront ACM certificate."
  value       = module.acm_cloudfront.certificate_arn
}

output "acm_certificate_arn_alb" {
  description = "The ARN of the ALB ACM certificate."
  value       = module.acm_alb.certificate_arn
}

# output "ecr_repository_urls" {
#   description = "A map of the ECR repository URLs for each microservice."
#   value       = { for k, v in module.ecs_services : k => v.ecr_repository_url }
# }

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

# output "database_endpoint" {
#   description = "The endpoint of the RDS Aurora database"
#   value       = module.database.db_cluster_endpoint
# }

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

# --- SFTP Server Outputs ---
# output "sftp_server_instance_id" {
#   description = "The ID of the SFTP server EC2 instance"
#   value       = try(module.sftp_server.sftp_instance_id, "")
# }

# output "sftp_server_private_ip" {
#   description = "The private IP address of the SFTP server"
#   value       = try(module.sftp_server.sftp_private_ip, "")
# }

# output "sftp_connection_command" {
#   description = "SSH connection command for SFTP server (requires key pair)"
#   value       = try(module.sftp_server.sftp_connection_command, "")
# }

# output "sftp_transactions_path" {
#   description = "Path where transaction files are stored on SFTP server"
#   value       = try(module.sftp_server.sftp_transactions_path, var.domain_name)
# }

# --- Lambda Outputs ---
output "transaction_lambda_function_name" {
  description = "The name of the transaction processing Lambda function"
  value       = try(module.transaction_lambda.lambda_function_name, "")
}

output "transaction_lambda_function_arn" {
  description = "The ARN of the transaction processing Lambda function"
  value       = try(module.transaction_lambda.lambda_function_arn, "")
}

# output "transaction_lambda_schedule_rule" {
#   description = "The CloudWatch Event Rule name for Lambda scheduling"
#   value       = try(module.transaction_lambda.lambda_schedule_rule_name, "")
# }

# # --- ECS/ECR helpful outputs for frontend/backend developers (best-effort) ---
# output "ecr_repository_urls" {
#   description = "A map of the ECR repository URLs for each microservice (if present)."
#   value       = try({ for k, v in module.ecs_services : k => v.ecr_repository_url }, {})
# }

# output "ecs_service_arns" {
#   description = "A map of ECS service ARNs (if present)."
#   value       = try({ for k, v in module.ecs_services : k => v.service_arn }, {})
# }

# --- SFTP Secret Management ---
output "sftp_secret_name" {
  description = "Name of the SFTP credentials secret in Secrets Manager"
  value       = aws_secretsmanager_secret.sftp_credentials.name
}

output "sftp_secret_arn" {
  description = "ARN of the SFTP credentials secret in Secrets Manager"
  value       = aws_secretsmanager_secret.sftp_credentials.arn
}
