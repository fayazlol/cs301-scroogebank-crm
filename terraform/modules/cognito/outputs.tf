output "user_pool_id" {
  description = "The ID of the Cognito User Pool"
  value       = aws_cognito_user_pool.main.id
}

output "user_pool_arn" {
  description = "The ARN of the Cognito User Pool"
  value       = aws_cognito_user_pool.main.arn
}

output "user_pool_endpoint" {
  description = "The endpoint of the Cognito User Pool"
  value       = aws_cognito_user_pool.main.endpoint
}

output "user_pool_client_id" {
  description = "The ID of the Cognito User Pool Client"
  value       = aws_cognito_user_pool_client.frontend.id
}

output "user_pool_client_secret" {
  description = "The secret of the Cognito User Pool Client"
  value       = aws_cognito_user_pool_client.frontend.client_secret
  sensitive   = true
}

output "identity_pool_id" {
  description = "The ID of the Cognito Identity Pool"
  value       = aws_cognito_identity_pool.main.id
}

output "user_pool_domain" {
  description = "The domain prefix for the Cognito hosted UI"
  value       = aws_cognito_user_pool_domain.main.domain
}

output "cognito_domain_url" {
  description = "The full URL for the Cognito hosted UI"
  value       = "https://${aws_cognito_user_pool_domain.main.domain}.auth.${data.aws_region.current.name}.amazoncognito.com"
}

output "authenticated_role_arn" {
  description = "ARN of the IAM role for authenticated users"
  value       = aws_iam_role.cognito_authenticated.arn
}

output "admin_group_role_arn" {
  description = "ARN of the IAM role for admin group"
  value       = aws_iam_role.cognito_admin_group.arn
}

output "agent_group_role_arn" {
  description = "ARN of the IAM role for agent group"
  value       = aws_iam_role.cognito_agent_group.arn
}

# Backend API Client outputs for JWT validation
output "backend_client_id" {
  description = "The ID of the backend API client for token validation"
  value       = aws_cognito_user_pool_client.backend_api.id
}

output "backend_client_secret" {
  description = "The secret of the backend API client"
  value       = aws_cognito_user_pool_client.backend_api.client_secret
  sensitive   = true
}

output "jwt_issuer" {
  description = "JWT issuer URL for token validation"
  value       = "https://cognito-idp.${data.aws_region.current.name}.amazonaws.com/${aws_cognito_user_pool.main.id}"
}

output "jwks_uri" {
  description = "JWKS URI for JWT public key verification"
  value       = "https://cognito-idp.${data.aws_region.current.name}.amazonaws.com/${aws_cognito_user_pool.main.id}/.well-known/jwks.json"
}

output "api_resource_server_id" {
  description = "Resource server identifier for API scopes"
  value       = aws_cognito_resource_server.api.identifier
}

# Data source to get current region
data "aws_region" "current" {}
