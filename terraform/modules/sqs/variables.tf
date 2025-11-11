variable "project_name" {
  description = "Name of the project"
  type        = string
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
}

variable "queue_name" {
  description = "Name of the SQS queue"
  type        = string
}

# Queue configuration
variable "delay_seconds" {
  description = "Delay in seconds for message delivery"
  type        = number
  default     = 0
}

variable "max_message_size" {
  description = "Maximum message size in bytes (1024-262144)"
  type        = number
  default     = 262144 # 256 KB
}

variable "message_retention_seconds" {
  description = "Message retention period in seconds (60-1209600)"
  type        = number
  default     = 345600 # 4 days
}

variable "receive_wait_time_seconds" {
  description = "Long polling wait time in seconds (0-20)"
  type        = number
  default     = 10 # Enable long polling
}

variable "visibility_timeout_seconds" {
  description = "Visibility timeout in seconds (0-43200)"
  type        = number
  default     = 300 # 5 minutes (match Lambda timeout)
}

# Dead Letter Queue
variable "enable_dlq" {
  description = "Enable dead letter queue"
  type        = bool
  default     = true
}

variable "max_receive_count" {
  description = "Max times a message can be received before going to DLQ"
  type        = number
  default     = 3
}

variable "dlq_message_retention_seconds" {
  description = "DLQ message retention period in seconds"
  type        = number
  default     = 1209600 # 14 days
}

# Security
variable "enable_encryption" {
  description = "Enable SQS managed server-side encryption"
  type        = bool
  default     = true
}

# Access Control
variable "allowed_sender_arns" {
  description = "List of IAM principal ARNs allowed to send messages to the queue"
  type        = list(string)
  default     = []
}

variable "create_queue_policy" {
  description = "Whether to create a queue policy for access control"
  type        = bool
  default     = false
}
