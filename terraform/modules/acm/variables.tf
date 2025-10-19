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

variable "validation_record_fqdns" {
  description = "List of FQDNs for DNS validation records (from Route53)"
  type        = list(string)
  default     = []
}
