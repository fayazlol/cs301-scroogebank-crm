# ------------------------------------------------------------------------------
# AWS BACKUP MODULE 
# Backs up only persistent data: Aurora RDS clusters and DynamoDB tables
# ------------------------------------------------------------------------------

locals {
  # Collect all RDS cluster ARNs from database modules
  rds_cluster_arns = [
    for db_name, db_module in module.databases : db_module.db_cluster_arn
  ]

  # Collect all DynamoDB table ARNs from DynamoDB module
  dynamodb_table_arns = [
    module.dynamodb.application_logs_table_arn,
    module.dynamodb.verification_records_table_arn,
    module.dynamodb.transaction_logs_table_arn,
    module.dynamodb.user_activity_table_arn,
    module.dynamodb.sessions_table_arn,
  ]
}

module "backup" {
  source = "./modules/backup"

  # Project configuration
  project_name = var.project_name
  environment  = var.environment

  # Resource ARNs to backup
  rds_cluster_arns    = local.rds_cluster_arns
  dynamodb_table_arns = local.dynamodb_table_arns

  # Backup schedule and retention
  backup_schedule         = "cron(0 0 * * ? *)" # Midnight UTC daily
  backup_retention_days   = 30                   # Keep backups for 30 days
  backup_cold_storage_days = 7                # move to cold storage after a week (saves cost)

  # KMS encryption (optional)
  kms_key_arn = null # Use AWS managed key

  # Common tags
  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "Terraform"
    Service     = "Backup"
  }

  depends_on = [
    module.databases,
    module.dynamodb
  ]
}
