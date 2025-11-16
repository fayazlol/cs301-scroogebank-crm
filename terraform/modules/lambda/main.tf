locals {
  lambda_secret_arns = concat(
    var.db_password_secret_arn != "" ? [var.db_password_secret_arn] : [],
    var.sftp_secret_name != "" ? ["arn:aws:secretsmanager:${data.aws_region.current.name}:${data.aws_caller_identity.current.account_id}:secret:${var.sftp_secret_name}*"] : [],
    var.additional_secret_arns
  )
}

# -----------------------------------------------------------------------------
# LAMBDA FUNCTION
# -----------------------------------------------------------------------------

# Create a minimal placeholder ZIP for initial deployment
data "archive_file" "placeholder_zip" {
  type        = "zip"
  output_path = "${path.module}/placeholder.zip"

  source {
    content  = "def lambda_handler(event, context): return {'statusCode': 200, 'body': 'Placeholder - deploy via GitHub Actions'}"
    filename = "lambda_handler.py"
  }
}

# Lambda Function
resource "aws_lambda_function" "main" {
  function_name = "${var.project_name}-${var.environment}-${var.lambda_name}"
  role          = aws_iam_role.lambda_execution_role.arn
  handler       = var.lambda_handler
  runtime       = var.lambda_runtime
  timeout       = var.lambda_timeout
  memory_size   = var.lambda_memory_size
  architectures = ["x86_64"]

  # Code will be deployed via GitHub Actions workflow
  # This just creates the function with a placeholder
  filename         = data.archive_file.placeholder_zip.output_path
  source_code_hash = data.archive_file.placeholder_zip.output_base64sha256

  # Lifecycle to prevent Terraform from overwriting code deployed by CI/CD
  lifecycle {
    ignore_changes = [
      source_code_hash,
      filename
    ]
  }

  vpc_config {
    subnet_ids         = var.private_subnet_ids
    security_group_ids = [var.lambda_security_group_id]
  }

  environment {
    variables = var.environment_variables
  }

  tracing_config {
    mode = "Active"
  }

  tags = merge(
    {
      Name        = "${var.project_name}-${var.environment}-${var.lambda_name}"
      Environment = var.environment
      Project     = var.project_name
    },
    var.lambda_tags
  )

  depends_on = [
    aws_iam_role_policy_attachment.lambda_basic_execution,
    aws_iam_role_policy_attachment.lambda_vpc_execution,
    aws_iam_role_policy.lambda_custom_policy,
    aws_cloudwatch_log_group.lambda_logs
  ]
}

# CloudWatch Log Group for Lambda
resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${var.project_name}-${var.environment}-${var.lambda_name}"
  retention_in_days = var.log_retention_days

  tags = {
    Name        = "${var.project_name}-${var.environment}-${var.lambda_name}-logs"
    Environment = var.environment
    Project     = var.project_name
  }
}

# CloudWatch Event Rule for scheduled execution (optional)
resource "aws_cloudwatch_event_rule" "lambda_schedule" {
  count               = var.enable_schedule ? 1 : 0
  name                = "${var.project_name}-${var.environment}-${var.lambda_name}-schedule"
  description         = var.schedule_description
  schedule_expression = var.schedule_expression

  tags = {
    Name        = "${var.project_name}-${var.environment}-${var.lambda_name}-schedule"
    Environment = var.environment
    Project     = var.project_name
  }
}

# CloudWatch Event Target
resource "aws_cloudwatch_event_target" "lambda_target" {
  count     = var.enable_schedule ? 1 : 0
  rule      = aws_cloudwatch_event_rule.lambda_schedule[0].name
  target_id = "${var.lambda_name}ScheduleTarget"
  arn       = aws_lambda_function.main.arn
}

# Lambda Permission for CloudWatch Events
resource "aws_lambda_permission" "allow_cloudwatch" {
  count         = var.enable_schedule ? 1 : 0
  statement_id  = "AllowExecutionFromCloudWatch"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.main.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.lambda_schedule[0].arn
}

# -----------------------------------------------------------------------------
# SQS EVENT SOURCE MAPPING
# Triggers Lambda from SQS queue messages
# -----------------------------------------------------------------------------
resource "aws_lambda_event_source_mapping" "sqs_trigger" {
  count            = length(var.sqs_queue_arns)
  event_source_arn = var.sqs_queue_arns[count.index]
  function_name    = aws_lambda_function.main.arn
  batch_size       = var.sqs_batch_size
  enabled          = true

  # For FIFO queues or when you want ordered processing
  # function_response_types = ["ReportBatchItemFailures"]

  scaling_config {
    maximum_concurrency = var.sqs_max_concurrency
  }
}

data "aws_region" "current" {}

data "aws_caller_identity" "current" {}