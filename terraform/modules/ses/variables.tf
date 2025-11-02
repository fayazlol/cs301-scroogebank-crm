# -----------------------------------------------------------------------------
# SES MODULE - VARIABLES
# Simple Email Service configuration for sending verification emails
# -----------------------------------------------------------------------------

variable "project_name" {
  description = "Name of the project"
  type        = string
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
}

variable "domain_name" {
  description = "Domain name for email sending (e.g., crm.itsag1t3.com)"
  type        = string
}

variable "from_email" {
  description = "From email address (e.g., noreply@crm.itsag1t3.com)"
  type        = string
  default     = ""
}

variable "route53_zone_id" {
  description = "Route53 zone ID for domain verification"
  type        = string
}

variable "create_configuration_set" {
  description = "Whether to create an SES configuration set for tracking"
  type        = bool
  default     = true
}

variable "tags" {
  description = "Additional tags for SES resources"
  type        = map(string)
  default     = {}
}
