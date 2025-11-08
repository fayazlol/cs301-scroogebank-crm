# -----------------------------------------------------------------------------
# AWS BACKUP MODULE
# Backs up only persistent data: Aurora RDS clusters and DynamoDB tables
# -----------------------------------------------------------------------------

# -----------------------------------------------------------------------------
# BACKUP VAULT
# Secure storage location for all backup recovery points
# -----------------------------------------------------------------------------
resource "aws_backup_vault" "main" {
  name        = "${var.project_name}-backup-vault-${var.environment}"
  kms_key_arn = var.kms_key_arn

  tags = merge(
    var.common_tags,
    {
      Name        = "${var.project_name}-backup-vault-${var.environment}"
      Environment = var.environment
      Project     = var.project_name
    }
  )
}

# -----------------------------------------------------------------------------
# IAM ROLE FOR AWS BACKUP
# Service role for AWS Backup to access and backup resources
# -----------------------------------------------------------------------------
resource "aws_iam_role" "backup" {
  name = "${var.project_name}-backup-role-${var.environment}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "backup.amazonaws.com"
        }
      }
    ]
  })

  tags = merge(
    var.common_tags,
    {
      Name        = "${var.project_name}-backup-role-${var.environment}"
      Environment = var.environment
      Project     = var.project_name
    }
  )
}

# Attach AWS managed policies for backup and restore operations
resource "aws_iam_role_policy_attachment" "backup_policy" {
  role       = aws_iam_role.backup.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSBackupServiceRolePolicyForBackup"
}

resource "aws_iam_role_policy_attachment" "restore_policy" {
  role       = aws_iam_role.backup.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSBackupServiceRolePolicyForRestores"
}

# -----------------------------------------------------------------------------
# BACKUP PLAN
# Defines backup frequency, retention, and lifecycle policies
# Single plan that backs up both Aurora and DynamoDB daily
# -----------------------------------------------------------------------------
resource "aws_backup_plan" "main" {
  name = "${var.project_name}-backup-plan-${var.environment}"

  rule {
    rule_name         = "daily-backup-rule"
    target_vault_name = aws_backup_vault.main.name
    schedule          = var.backup_schedule  # Daily at midnight UTC by default

    lifecycle {
      delete_after       = var.backup_retention_days
      cold_storage_after = var.backup_cold_storage_days
    }

    recovery_point_tags = merge(
      var.common_tags,
      {
        BackupPlan = "daily-backup"
        Frequency  = "daily"
      }
    )
  }

  tags = merge(
    var.common_tags,
    {
      Name        = "${var.project_name}-backup-plan-${var.environment}"
      Environment = var.environment
      Project     = var.project_name
    }
  )
}

# -----------------------------------------------------------------------------
# BACKUP SELECTIONS
# Defines which resources are included in the backup plan
# -----------------------------------------------------------------------------

# Aurora RDS Clusters Selection
resource "aws_backup_selection" "aurora" {
  count = length(var.rds_cluster_arns) > 0 ? 1 : 0

  name         = "${var.project_name}-aurora-selection-${var.environment}"
  plan_id      = aws_backup_plan.main.id
  iam_role_arn = aws_iam_role.backup.arn

  resources = var.rds_cluster_arns

  selection_tag {
    type  = "STRINGEQUALS"
    key   = "Environment"
    value = var.environment
  }
}

# DynamoDB Tables Selection
resource "aws_backup_selection" "dynamodb" {
  count = length(var.dynamodb_table_arns) > 0 ? 1 : 0

  name         = "${var.project_name}-dynamodb-selection-${var.environment}"
  plan_id      = aws_backup_plan.main.id
  iam_role_arn = aws_iam_role.backup.arn

  resources = var.dynamodb_table_arns

  selection_tag {
    type  = "STRINGEQUALS"
    key   = "Environment"
    value = var.environment
  }
}
