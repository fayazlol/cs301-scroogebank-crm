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
  description = "Map of Lambda functions to integrate with ALB. Key is the Lambda name, value contains ARN, function name, path patterns, and priority."
  type = map(object({
    lambda_arn          = string
    lambda_function_name = string
    path_patterns       = list(string)
    priority            = number
  }))
  default = {}
}
