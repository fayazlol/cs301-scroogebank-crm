variable "project_name" {
  description = "The unique name for this microservice (e.g., 'scrooge-crm-client')."
}
variable "environment" {}
variable "ecs_cluster_name" {
  description = "The name of the shared ECS cluster."
}
variable "vpc_id" {}
variable "private_subnet_ids" {}
variable "ecs_security_group_id" {}

# --- ALB Connection Inputs ---
variable "alb_listener_arn" {
  description = "The ARN of the shared ALB listener to attach rules to."
}
variable "path_pattern" {
  description = "The URL path pattern(s) to route to this service. Can be a single string or a list of strings."
  type        = any  # Allow both string and list(string)
}

# --- Container & Task Inputs ---
variable "container_image" {
  description = "The full URL of the Docker image in ECR."
}
variable "container_port" {
  description = "The port the application listens on inside the container."
}
variable "alb_listener_rule_priority" {
  description = "The priority for the ALB listener rule. Must be unique per listener."
  type        = number
}
variable "task_cpu" {}
variable "task_memory" {}

# --- Database Connection Inputs ---
variable "db_endpoint" {
  description = "The endpoint of the RDS database."
}
variable "db_name" {
  description = "The name of the database."
}
variable "db_username" {
  description = "The username for the database."
}
variable "db_password_secret_arn" {
  description = "The ARN of the Secrets Manager secret for the database password."
  sensitive   = true
}

variable "redis_endpoint" {
  description = "The endpoint for the Redis cache."
  type        = string
  default     = ""
}

variable "redis_port" {
  description = "The port for the Redis cache."
  type        = number
  default     = 6379
}

# --- Auto Scaling Configuration ---
variable "min_capacity" {
  description = "Minimum number of instances for auto scaling"
  type        = number
  default     = 1
}

variable "max_capacity" {
  description = "Maximum number of instances for auto scaling"
  type        = number
  default     = 10
}

variable "cpu_target_value" {
  description = "Target CPU utilization percentage for auto scaling"
  type        = number
  default     = 70
}

variable "memory_target_value" {
  description = "Target memory utilization percentage for auto scaling"
  type        = number
  default     = 80
}

# --- Additional IAM Permissions ---
variable "additional_task_policy_arns" {
  description = "List of additional IAM policy ARNs to attach to the task role (e.g., SES, SQS)"
  type        = list(string)
  default     = []
}

# --- Cognito Authentication Configuration ---
variable "cognito_auth" {
  description = "Cognito authentication configuration for ALB listener rule"
  type = object({
    user_pool_arn              = string
    user_pool_client_id        = string
    user_pool_domain           = string
    on_unauthenticated_request = string
    scope                      = string
    session_cookie_name        = string
    session_timeout            = number
  })
  default = null
}

# --- Cognito Environment Variables ---
variable "cognito_region" {
  description = "AWS region where Cognito User Pool is located"
  type        = string
}

variable "cognito_user_pool_id" {
  description = "Cognito User Pool ID for JWT validation"
  type        = string
}

variable "cognito_client_id" {
  description = "Cognito User Pool Client ID"
  type        = string
}

# --- SQS Queue Configuration ---
variable "email_queue_url" {
  description = "URL of the SQS queue for sending emails"
  type        = string
  default     = ""
}

variable "email_queue_arn" {
  description = "ARN of the SQS queue for sending emails (for IAM permissions)"
  type        = string
  default     = ""
}

variable "sqs_log_queue_url" {
  description = "URL of the SQS queue for application logs"
  type        = string
  default     = ""
}

variable "sqs_log_queue_arn" {
  description = "ARN of the SQS queue for application logs (for IAM permissions)"
  type        = string
  default     = ""
}

variable "sqs_log_dlq_url" {
  description = "URL of the SQS DLQ for failed log messages"
  type        = string
  default     = ""
}

variable "sqs_log_dlq_arn" {
  description = "ARN of the SQS DLQ for failed log messages (for IAM permissions)"
  type        = string
  default     = ""
}

# --- Flask Configuration ---
variable "flask_secret_key" {
  description = "Secret key for Flask session encryption"
  type        = string
  sensitive   = true
}