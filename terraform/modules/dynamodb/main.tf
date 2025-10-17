# -----------------------------------------------------------------------------
# DYNAMODB TABLE FOR APPLICATION LOGS
# Stores all application activity logs for audit and compliance
# -----------------------------------------------------------------------------
resource "aws_dynamodb_table" "application_logs" {
  name           = "${var.project_name}-application-logs-${var.environment}"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "log_id"
  range_key      = "timestamp"

  attribute {
    name = "log_id"
    type = "S"
  }

  attribute {
    name = "timestamp"
    type = "N"
  }

  attribute {
    name = "user_id"
    type = "S"
  }

  attribute {
    name = "action_type"
    type = "S"
  }

  # GSI for querying by user
  global_secondary_index {
    name            = "UserIndex"
    hash_key        = "user_id"
    range_key       = "timestamp"
    projection_type = "ALL"
  }

  # GSI for querying by action type
  global_secondary_index {
    name            = "ActionTypeIndex"
    hash_key        = "action_type"
    range_key       = "timestamp"
    projection_type = "ALL"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }

  lifecycle {
    prevent_destroy = true
  }

  tags = {
    Name        = "${var.project_name}-application-logs-${var.environment}"
    Environment = var.environment
    Critical    = "true"
  }
}

# -----------------------------------------------------------------------------
# DYNAMODB TABLE FOR VERIFICATION RECORDS
# Stores document verification status and history
# -----------------------------------------------------------------------------
resource "aws_dynamodb_table" "verification_records" {
  name           = "${var.project_name}-verification-records-${var.environment}"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "verification_id"
  range_key      = "created_at"

  attribute {
    name = "verification_id"
    type = "S"
  }

  attribute {
    name = "created_at"
    type = "N"
  }

  attribute {
    name = "client_id"
    type = "S"
  }

  attribute {
    name = "status"
    type = "S"
  }

  # GSI for querying by client
  global_secondary_index {
    name            = "ClientIndex"
    hash_key        = "client_id"
    range_key       = "created_at"
    projection_type = "ALL"
  }

  # GSI for querying by status
  global_secondary_index {
    name            = "StatusIndex"
    hash_key        = "status"
    range_key       = "created_at"
    projection_type = "ALL"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }

  lifecycle {
    prevent_destroy = true
  }

  tags = {
    Name        = "${var.project_name}-verification-records-${var.environment}"
    Environment = var.environment
    Critical    = "true"
  }
}

# -----------------------------------------------------------------------------
# DYNAMODB TABLE FOR TRANSACTION LOGS
# Stores all transaction activity and audit trail
# -----------------------------------------------------------------------------
resource "aws_dynamodb_table" "transaction_logs" {
  name           = "${var.project_name}-transaction-logs-${var.environment}"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "transaction_id"
  range_key      = "timestamp"

  attribute {
    name = "transaction_id"
    type = "S"
  }

  attribute {
    name = "timestamp"
    type = "N"
  }

  attribute {
    name = "account_id"
    type = "S"
  }

  attribute {
    name = "transaction_type"
    type = "S"
  }

  # GSI for querying by account
  global_secondary_index {
    name            = "AccountIndex"
    hash_key        = "account_id"
    range_key       = "timestamp"
    projection_type = "ALL"
  }

  # GSI for querying by transaction type
  global_secondary_index {
    name            = "TransactionTypeIndex"
    hash_key        = "transaction_type"
    range_key       = "timestamp"
    projection_type = "ALL"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }

  lifecycle {
    prevent_destroy = true
  }

  tags = {
    Name        = "${var.project_name}-transaction-logs-${var.environment}"
    Environment = var.environment
    Critical    = "true"
  }
}

# -----------------------------------------------------------------------------
# DYNAMODB TABLE FOR USER ACTIVITY
# Stores user login/logout and activity tracking
# -----------------------------------------------------------------------------
resource "aws_dynamodb_table" "user_activity" {
  name           = "${var.project_name}-user-activity-${var.environment}"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "activity_id"
  range_key      = "timestamp"

  attribute {
    name = "activity_id"
    type = "S"
  }

  attribute {
    name = "timestamp"
    type = "N"
  }

  attribute {
    name = "user_id"
    type = "S"
  }

  attribute {
    name = "activity_type"
    type = "S"
  }

  # GSI for querying by user
  global_secondary_index {
    name            = "UserActivityIndex"
    hash_key        = "user_id"
    range_key       = "timestamp"
    projection_type = "ALL"
  }

  # GSI for querying by activity type
  global_secondary_index {
    name            = "ActivityTypeIndex"
    hash_key        = "activity_type"
    range_key       = "timestamp"
    projection_type = "ALL"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }

  lifecycle {
    prevent_destroy = true
  }

  tags = {
    Name        = "${var.project_name}-user-activity-${var.environment}"
    Environment = var.environment
    Critical    = "true"
  }
}

# -----------------------------------------------------------------------------
# DYNAMODB TABLE FOR SESSION MANAGEMENT
# Stores active user sessions and tokens
# -----------------------------------------------------------------------------
resource "aws_dynamodb_table" "sessions" {
  name           = "${var.project_name}-sessions-${var.environment}"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "session_id"

  attribute {
    name = "session_id"
    type = "S"
  }

  attribute {
    name = "user_id"
    type = "S"
  }

  # GSI for querying by user
  global_secondary_index {
    name            = "UserSessionIndex"
    hash_key        = "user_id"
    projection_type = "ALL"
  }

  # TTL for automatic session cleanup
  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }

  tags = {
    Name        = "${var.project_name}-sessions-${var.environment}"
    Environment = var.environment
  }
}