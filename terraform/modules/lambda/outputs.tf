output "lambda_function_name" {
  description = "Name of the transaction processor Lambda function"
  value       = aws_lambda_function.transaction_processor.function_name
}

output "lambda_function_arn" {
  description = "ARN of the transaction processor Lambda function"
  value       = aws_lambda_function.transaction_processor.arn
}

output "lambda_role_arn" {
  description = "ARN of the Lambda execution role"
  value       = aws_iam_role.lambda_execution_role.arn
}

output "lambda_log_group_name" {
  description = "Name of the Lambda CloudWatch log group"
  value       = aws_cloudwatch_log_group.lambda_logs.name
}

# output "lambda_schedule_rule_name" {
#   description = "Name of the CloudWatch Event Rule for Lambda scheduling"
#   value       = aws_cloudwatch_event_rule.lambda_schedule.name
# }