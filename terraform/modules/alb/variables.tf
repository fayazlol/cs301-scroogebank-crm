variable "project_name" {
  description = "The name of the project."
  type        = string
}

variable "environment" {
  description = "The deployment environment."
  type        = string
}

variable "vpc_id" {
  description = "The ID of the VPC to deploy the ALB into."
  type        = string
}

variable "public_subnet_ids" {
  description = "A list of public subnet IDs for the ALB."
  type        = list(string)
}

variable "alb_security_group_id" {
  description = "The ID of the security group to attach to the ALB."
  type        = string
}

variable "acm_certificate_arn" {
  description = "The ARN of the ACM certificate for the ALB's HTTPS listener."
  type        = string
  default     = ""
}

variable "lambda_integrations" {
  description = "Map of Lambda functions to integrate with ALB. Key is the Lambda name, value contains ARN, function name, path patterns, priority, and optional Cognito auth."
  type = map(object({
    lambda_arn           = string
    lambda_function_name = string
    path_patterns        = list(string)
    priority             = number
    cognito_auth         = optional(object({
      user_pool_arn              = string
      user_pool_client_id        = string
      user_pool_domain           = string
      on_unauthenticated_request = optional(string, "authenticate")
      scope                      = optional(string, "openid profile")
      session_cookie_name        = optional(string, "AWSELBAuthSessionCookie")
      session_timeout            = optional(number, 604800)
    }))
  }))
  default = {}
}

variable "default_cognito_auth" {
  description = "Default Cognito authentication configuration for the HTTPS listener default action."
  type = object({
    user_pool_arn              = string
    user_pool_client_id        = string
    user_pool_domain           = string
    on_unauthenticated_request = optional(string, "authenticate")
    scope                      = optional(string, "openid profile")
    session_cookie_name        = optional(string, "AWSELBAuthSessionCookie")
    session_timeout            = optional(number, 604800)
  })
}
