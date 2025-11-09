# -----------------------------------------------------------------------------
# REQUIRED VARIABLES
# -----------------------------------------------------------------------------

variable "project_name" {
  description = "Name of the project"
  type        = string
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
}

# -----------------------------------------------------------------------------
# BACKUP VAULT CONFIGURATION
# -----------------------------------------------------------------------------

variable "kms_key_arn" {
  description = "ARN of KMS key for encrypting backups. If not provided, AWS managed key will be used."
  type        = string
  default     = null
}

# -----------------------------------------------------------------------------
# BACKUP SCHEDULE (CRON FORMAT)
# -----------------------------------------------------------------------------

variable "backup_schedule" {
  description = "Cron expression for daily backups (UTC)"
  type        = string
  default     = "cron(0 0 * * ? *)" # Midnight UTC daily
}

# -----------------------------------------------------------------------------
# BACKUP RETENTION POLICIES
# -----------------------------------------------------------------------------

variable "backup_retention_days" {
  description = "Number of days to retain backups before deletion"
  type        = number
  default     = 30
}

variable "backup_cold_storage_days" {
  description = "Number of days before moving backups to cold storage (must be at least 90, or null to disable)"
  type        = number
  default     = null
}

# -----------------------------------------------------------------------------
# RESOURCE ARNS TO BACKUP
# -----------------------------------------------------------------------------

variable "rds_cluster_arns" {
  description = "List of RDS cluster ARNs to backup"
  type        = list(string)
  default     = []
}

variable "dynamodb_table_arns" {
  description = "List of DynamoDB table ARNs to backup"
  type        = list(string)
  default     = []
}

# -----------------------------------------------------------------------------
# COMMON TAGS
# -----------------------------------------------------------------------------

variable "common_tags" {
  description = "Common tags to apply to all backup resources"
  type        = map(string)
  default     = {}
}
