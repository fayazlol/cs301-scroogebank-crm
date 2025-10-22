variable "project_name" {
  description = "Name of the project"
  type        = string
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
}

variable "vpc_id" {
  description = "ID of the VPC"
  type        = string
}

variable "private_subnet_ids" {
  description = "List of private subnet IDs for Lambda"
  type        = list(string)
}

variable "lambda_security_group_id" {
  description = "Security group ID for Lambda functions"
  type        = string
}

variable "lambda_runtime" {
  description = "Lambda runtime version"
  type        = string
  default     = "python3.11"
}

variable "lambda_timeout" {
  description = "Lambda function timeout in seconds"
  type        = number
  default     = 300 # 5 minutes
}

variable "lambda_memory_size" {
  description = "Lambda function memory size in MB"
  type        = number
  default     = 256
}

variable "schedule_expression" {
  description = "CloudWatch Events schedule expression for Lambda trigger"
  type        = string
  default     = "rate(15 minutes)"
}

variable "sftp_secret_name" {
  description = "Name of the Secrets Manager secret for SFTP credentials (optional)"
  type        = string
  default     = ""
}

variable "sftp_path" {
  description = "Remote path on SFTP server where transaction files are stored"
  type        = string
  default     = "/transactions"
}

variable "db_password_secret_arn" {
  description = "ARN of the database password secret (optional)"
  type        = string
  default     = ""
}

variable "db_endpoint" {
  description = "Database endpoint (optional)"
  type        = string
  default     = ""
}

variable "db_reader_endpoint" {
  description = "Database reader (replica) endpoint (optional)"
  type        = string
  default     = ""
}

variable "db_name" {
  description = "Database name (optional)"
  type        = string
  default     = ""
}

variable "db_username" {
  description = "Database username (optional)"
  type        = string
  default     = ""
}
