output "application_logs_table_name" {
  description = "The name of the application logs DynamoDB table"
  value       = aws_dynamodb_table.application_logs.name
}

output "application_logs_table_arn" {
  description = "The ARN of the application logs DynamoDB table"
  value       = aws_dynamodb_table.application_logs.arn
}

output "verification_records_table_name" {
  description = "The name of the verification records DynamoDB table"
  value       = aws_dynamodb_table.verification_records.name
}

output "verification_records_table_arn" {
  description = "The ARN of the verification records DynamoDB table"
  value       = aws_dynamodb_table.verification_records.arn
}

output "transaction_logs_table_name" {
  description = "The name of the transaction logs DynamoDB table"
  value       = aws_dynamodb_table.transaction_logs.name
}

output "transaction_logs_table_arn" {
  description = "The ARN of the transaction logs DynamoDB table"
  value       = aws_dynamodb_table.transaction_logs.arn
}

output "user_activity_table_name" {
  description = "The name of the user activity DynamoDB table"
  value       = aws_dynamodb_table.user_activity.name
}

output "user_activity_table_arn" {
  description = "The ARN of the user activity DynamoDB table"
  value       = aws_dynamodb_table.user_activity.arn
}

output "sessions_table_name" {
  description = "The name of the sessions DynamoDB table"
  value       = aws_dynamodb_table.sessions.name
}

output "sessions_table_arn" {
  description = "The ARN of the sessions DynamoDB table"
  value       = aws_dynamodb_table.sessions.arn
}