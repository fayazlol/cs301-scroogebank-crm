variable "project_name" {
  description = "The name of the project"
  type        = string
}

variable "environment" {
  description = "The deployment environment"
  type        = string
}

variable "domain_name" {
  description = "The domain name for OAuth callback URLs"
  type        = string
}

variable "frontend_callback_urls" {
  description = "List of allowed callback URLs for the frontend application"
  type        = list(string)
  default     = []
}

variable "frontend_logout_urls" {
  description = "List of allowed logout URLs for the frontend application"
  type        = list(string)
  default     = []
}

variable "documents_bucket_arn" {
  description = "ARN of the S3 documents bucket for user file access"
  type        = string
}
