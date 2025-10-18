variable "project_name" {
  description = "The name of the project."
  type        = string
}

variable "environment" {
  description = "The deployment environment."
  type        = string
}

variable "domain_name" {
  description = "The custom domain name for the CloudFront distribution (e.g., crm.example.com)."
  type        = string
}

variable "s3_bucket_regional_domain_name" {
  description = "The regional domain name of the S3 bucket hosting the frontend."
  type        = string
}

variable "alb_dns_name" {
  description = "The DNS name of the Application Load Balancer for the API origin."
  type        = string
}

variable "acm_certificate_arn" {
  description = "The ARN of the ACM certificate to use for CloudFront (must be in us-east-1)."
  type        = string
}

