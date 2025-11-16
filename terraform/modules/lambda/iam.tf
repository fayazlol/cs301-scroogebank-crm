
# -----------------------------------------------------------------------------
# IAM ROLE FOR LAMBDA EXECUTION
# -----------------------------------------------------------------------------
resource "aws_iam_role" "lambda_execution_role" {
  name = "${var.project_name}-${var.environment}-${var.lambda_name}-role"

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
    Name        = "${var.project_name}-${var.environment}-${var.lambda_name}-role"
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

# Custom policy for accessing AWS services
resource "aws_iam_role_policy" "lambda_custom_policy" {
  name = "${var.project_name}-${var.environment}-${var.lambda_name}-policy"
  role = aws_iam_role.lambda_execution_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat(
      # Secrets Manager access (if secrets are provided)
      length(local.lambda_secret_arns) > 0 ? [{
        Effect = "Allow"
        Action = [
          "secretsmanager:GetSecretValue"
        ]
        Resource = local.lambda_secret_arns
      }] : [],

      # CloudWatch Logs (always needed)
      [{
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = [
          "arn:aws:logs:*:*:log-group:/aws/lambda/*",
          "arn:aws:logs:*:*:log-group:/aws/lambda/*:*"
        ]
      }],

      # Cognito permissions (if enabled)
      var.enable_cognito_permissions ? [{
        Effect = "Allow"
        Action = [
          "cognito-idp:AdminCreateUser",
          "cognito-idp:AdminDeleteUser",
          "cognito-idp:AdminUpdateUserAttributes",
          "cognito-idp:AdminGetUser",
          "cognito-idp:AdminListGroupsForUser",
          "cognito-idp:AdminAddUserToGroup",
          "cognito-idp:AdminRemoveUserFromGroup",
          "cognito-idp:ListUsers",
          "cognito-idp:ListUsersInGroup",
          "cognito-idp:AdminDisableUser",
          "cognito-idp:AdminEnableUser"
        ]
        Resource = var.cognito_user_pool_arn
      }] : [],

      # SQS permissions (if queues are configured for triggering)
      length(var.sqs_queue_arns) > 0 ? [{
        Effect = "Allow"
        Action = [
          "sqs:ReceiveMessage",
          "sqs:DeleteMessage",
          "sqs:GetQueueAttributes",
          "sqs:SendMessage"
        ]
        Resource = var.sqs_queue_arns
      }] : [],

      # SQS send-only permissions (for queues this Lambda sends to but isn't triggered by)
      length(var.sqs_send_message_arns) > 0 ? [{
        Effect = "Allow"
        Action = [
          "sqs:SendMessage",
          "sqs:GetQueueAttributes"
        ]
        Resource = var.sqs_send_message_arns
      }] : [],

      # DynamoDB permissions (if enabled)
      var.enable_dynamodb_permissions ? [{
        Effect = "Allow"
        Action = [
          "dynamodb:PutItem",
          "dynamodb:GetItem",
          "dynamodb:UpdateItem",
          "dynamodb:Query",
          "dynamodb:Scan",
          "dynamodb:BatchWriteItem"
        ]
        Resource = var.dynamodb_table_arns
      }] : []
    )
  })
}

# -----------------------------------------------------------------------------
# ATTACH ADDITIONAL IAM POLICIES
# Allows attaching pre-created policies like SES, S3, etc.
# -----------------------------------------------------------------------------
resource "aws_iam_role_policy_attachment" "additional_policies" {
  count      = length(var.additional_iam_policy_arns)
  role       = aws_iam_role.lambda_execution_role.name
  policy_arn = var.additional_iam_policy_arns[count.index]
}
