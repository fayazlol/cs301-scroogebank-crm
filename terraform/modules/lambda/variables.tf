# Core configuration
variable "project_name" {
  description = "Name of the project"
  type        = string
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
}

variable "lambda_name" {
  description = "Name of the Lambda function (e.g., 'transaction-processor', 'user-processor')"
  type        = string
}

variable "lambda_handler" {
  description = "Lambda function handler (e.g., 'lambda_handler.lambda_handler')"
  type        = string
  default     = "lambda_handler.lambda_handler"
}

# Networking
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

# Lambda configuration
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

variable "environment_variables" {
  description = "Environment variables for the Lambda function"
  type        = map(string)
  default     = {}
}

variable "lambda_tags" {
  description = "Additional tags for the Lambda function"
  type        = map(string)
  default     = {}
}

variable "log_retention_days" {
  description = "CloudWatch log retention in days"
  type        = number
  default     = 7
}

# EventBridge schedule (optional)
variable "enable_schedule" {
  description = "Enable CloudWatch Events scheduled trigger"
  type        = bool
  default     = false
}

variable "schedule_expression" {
  description = "CloudWatch Events schedule expression for Lambda trigger"
  type        = string
  default     = "rate(15 minutes)"
}

variable "schedule_description" {
  description = "Description for the EventBridge schedule"
  type        = string
  default     = "Scheduled Lambda execution"
}

# IAM permissions
variable "sftp_secret_name" {
  description = "Name of the Secrets Manager secret for SFTP credentials (optional)"
  type        = string
  default     = ""
}

variable "db_password_secret_arn" {
  description = "ARN of the database password secret (optional)"
  type        = string
  default     = ""
}

variable "enable_cognito_permissions" {
  description = "Enable Cognito admin permissions for user management"
  type        = bool
  default     = false
}

variable "cognito_user_pool_arn" {
  description = "ARN of the Cognito User Pool (required if enable_cognito_permissions is true)"
  type        = string
  default     = ""
}

# SQS configuration
variable "sqs_queue_arns" {
  description = "List of SQS queue ARNs that trigger this Lambda (creates event source mappings)"
  type        = list(string)
  default     = []
}

variable "sqs_send_message_arns" {
  description = "List of SQS queue ARNs this Lambda can send messages to (IAM permissions only, no triggers)"
  type        = list(string)
  default     = []
}

variable "sqs_batch_size" {
  description = "Maximum number of messages to retrieve from SQS in a single batch"
  type        = number
  default     = 10
}

variable "sqs_max_concurrency" {
  description = "Maximum concurrent Lambda executions for SQS processing"
  type        = number
  default     = 5
}

# DynamoDB permissions
variable "enable_dynamodb_permissions" {
  description = "Enable DynamoDB read/write permissions"
  type        = bool
  default     = false
}

variable "dynamodb_table_arns" {
  description = "List of DynamoDB table ARNs to grant access to"
  type        = list(string)
  default     = []
}

# Additional IAM policies
variable "additional_iam_policy_arns" {
  description = "List of additional IAM policy ARNs to attach to the Lambda execution role"
  type        = list(string)
  default     = []
}

# Additional Secrets Manager secrets
variable "additional_secret_arns" {
  description = "List of additional Secrets Manager secret ARNs to grant read access to"
  type        = list(string)
  default     = []
}