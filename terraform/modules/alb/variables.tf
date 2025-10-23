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

# Cognito Authentication Variables
variable "cognito_user_pool_arn" {
  description = "The ARN of the Cognito User Pool for authentication."
  type        = string
  default     = ""
}

variable "cognito_user_pool_client_id" {
  description = "The ID of the Cognito User Pool Client for authentication."
  type        = string
  default     = ""
}

variable "cognito_user_pool_domain" {
  description = "The domain of the Cognito User Pool for authentication."
  type        = string
  default     = ""
}
