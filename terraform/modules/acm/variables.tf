variable "domain_name" {
  description = "The custom domain name for the ACM certificate."
  type        = string
}

variable "project_name" {
  description = "The name of the project."
  type        = string
}

variable "environment" {
  description = "The deployment environment."
  type        = string
}
