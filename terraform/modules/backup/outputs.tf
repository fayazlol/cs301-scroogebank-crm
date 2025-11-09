# -----------------------------------------------------------------------------
# BACKUP VAULT OUTPUTS
# -----------------------------------------------------------------------------

output "backup_vault_name" {
  description = "Name of the backup vault"
  value       = aws_backup_vault.main.name
}

output "backup_vault_arn" {
  description = "ARN of the backup vault"
  value       = aws_backup_vault.main.arn
}

output "backup_vault_id" {
  description = "ID of the backup vault"
  value       = aws_backup_vault.main.id
}

output "backup_vault_recovery_points" {
  description = "Number of recovery points in the backup vault"
  value       = aws_backup_vault.main.recovery_points
}

# -----------------------------------------------------------------------------
# BACKUP PLAN OUTPUTS
# -----------------------------------------------------------------------------

output "backup_plan_id" {
  description = "ID of the backup plan"
  value       = aws_backup_plan.main.id
}

output "backup_plan_arn" {
  description = "ARN of the backup plan"
  value       = aws_backup_plan.main.arn
}

output "backup_plan_version" {
  description = "Version of the backup plan"
  value       = aws_backup_plan.main.version
}

# -----------------------------------------------------------------------------
# IAM ROLE OUTPUTS
# -----------------------------------------------------------------------------

output "backup_role_arn" {
  description = "ARN of the AWS Backup service IAM role"
  value       = aws_iam_role.backup.arn
}

output "backup_role_name" {
  description = "Name of the AWS Backup service IAM role"
  value       = aws_iam_role.backup.name
}

output "backup_role_id" {
  description = "ID of the AWS Backup service IAM role"
  value       = aws_iam_role.backup.id
}

# -----------------------------------------------------------------------------
# RESOURCE COUNT OUTPUTS
# -----------------------------------------------------------------------------

output "rds_clusters_backed_up" {
  description = "Number of RDS clusters configured for backup"
  value       = length(var.rds_cluster_arns)
}

output "dynamodb_tables_backed_up" {
  description = "Number of DynamoDB tables configured for backup"
  value       = length(var.dynamodb_table_arns)
}

# -----------------------------------------------------------------------------
# CONFIGURATION SUMMARY
# -----------------------------------------------------------------------------

output "backup_configuration_summary" {
  description = "Summary of backup configuration"
  value = {
    vault_name            = aws_backup_vault.main.name
    vault_arn             = aws_backup_vault.main.arn
    backup_plan           = aws_backup_plan.main.name
    retention_days        = var.backup_retention_days
    cold_storage_days     = var.backup_cold_storage_days
    rds_clusters_count    = length(var.rds_cluster_arns)
    dynamodb_tables_count = length(var.dynamodb_table_arns)
  }
}
