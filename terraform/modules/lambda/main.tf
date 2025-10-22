# IAM Role for Lambda Execution
resource "aws_iam_role" "lambda_execution_role" {
  name = "${var.project_name}-${var.environment}-transaction-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name        = "${var.project_name}-${var.environment}-transaction-lambda-role"
    Environment = var.environment
    Project     = var.project_name
  }
}

# Basic Lambda execution policy
resource "aws_iam_role_policy_attachment" "lambda_basic_execution" {
  role       = aws_iam_role.lambda_execution_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# VPC execution policy for Lambda
resource "aws_iam_role_policy_attachment" "lambda_vpc_execution" {
  role       = aws_iam_role.lambda_execution_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

# Custom policy for accessing Secrets Manager and other AWS services
resource "aws_iam_role_policy" "lambda_custom_policy" {
  name = "${var.project_name}-${var.environment}-transaction-lambda-policy"
  role = aws_iam_role.lambda_execution_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "secretsmanager:GetSecretValue"
        ]
        Resource = local.lambda_secret_arns
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      }
    ]
  })
}

locals {
  lambda_secret_arns = concat(
    var.db_password_secret_arn != "" ? [var.db_password_secret_arn] : [],
    var.sftp_secret_name != "" ? ["arn:aws:secretsmanager:${data.aws_region.current.name}:${data.aws_caller_identity.current.account_id}:secret:${var.sftp_secret_name}*"] : []
  )
}

# Create a minimal placeholder ZIP for initial deployment
data "archive_file" "placeholder_zip" {
  type        = "zip"
  output_path = "${path.module}/placeholder.zip"
  
  source {
    content  = "def lambda_handler(event, context): return {'statusCode': 200, 'body': 'Placeholder - deploy via GitHub Actions'}"
    filename = "lambda_handler.py"
  }
}

# Lambda Function for Transaction Processing
resource "aws_lambda_function" "transaction_processor" {
  function_name    = "${var.project_name}-${var.environment}-transaction-processor"
  role             = aws_iam_role.lambda_execution_role.arn
  handler          = "lambda_handler.lambda_handler"
  runtime          = var.lambda_runtime
  timeout          = var.lambda_timeout
  memory_size      = var.lambda_memory_size
  architectures    = ["x86_64"]

  # Code will be deployed via GitHub Actions workflow
  # This just creates the function with a placeholder
  filename         = data.archive_file.placeholder_zip.output_path
  source_code_hash = data.archive_file.placeholder_zip.output_base64sha256

  vpc_config {
    subnet_ids         = var.private_subnet_ids
    security_group_ids = [var.lambda_security_group_id]
  }

  environment {
    variables = {
      SFTP_SECRET_NAME = var.sftp_secret_name
      SFTP_PATH        = var.sftp_path
      DB_ENDPOINT      = var.db_endpoint
      DB_READER        = var.db_reader_endpoint
      DB_NAME          = var.db_name
      DB_USERNAME      = var.db_username
      DB_PASSWORD_SECRET_ARN = var.db_password_secret_arn
    }
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-transaction-processor"
    Environment = var.environment
    Project     = var.project_name
    Purpose     = "Process transaction files from SFTP server"
  }

  depends_on = [
    aws_iam_role_policy_attachment.lambda_basic_execution,
    aws_iam_role_policy_attachment.lambda_vpc_execution,
    aws_iam_role_policy.lambda_custom_policy,
    aws_cloudwatch_log_group.lambda_logs
  ]
}

# CloudWatch Log Group for Lambda
resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${var.project_name}-${var.environment}-transaction-processor"
  retention_in_days = 7

  tags = {
    Name        = "${var.project_name}-${var.environment}-transaction-lambda-logs"
    Environment = var.environment
    Project     = var.project_name
  }
}

# CloudWatch Event Rule for scheduled execution
resource "aws_cloudwatch_event_rule" "lambda_schedule" {
  name                = "${var.project_name}-${var.environment}-transaction-schedule"
  description         = "Trigger transaction processing Lambda every 15 minutes"
  schedule_expression = var.schedule_expression

  tags = {
    Name        = "${var.project_name}-${var.environment}-transaction-schedule"
    Environment = var.environment
    Project     = var.project_name
  }
}

# CloudWatch Event Target
resource "aws_cloudwatch_event_target" "lambda_target" {
  rule      = aws_cloudwatch_event_rule.lambda_schedule.name
  target_id = "TransactionProcessorTarget"
  arn       = aws_lambda_function.transaction_processor.arn
}

# Lambda Permission for CloudWatch Events
resource "aws_lambda_permission" "allow_cloudwatch" {
  statement_id  = "AllowExecutionFromCloudWatch"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.transaction_processor.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.lambda_schedule.arn
}

data "aws_region" "current" {}

data "aws_caller_identity" "current" {}

# Optional lookup of SFTP secret (user will create secret manually). We try to find the secret by name if provided.
# data "aws_secretsmanager_secret" "sftp_secret" {
#   count = var.sftp_secret_name != "" ? 1 : 0
#   name  = var.sftp_secret_name
# }