# IAM Role for Lambda Execution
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

# Custom policy for accessing Secrets Manager and other AWS services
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
      
      [{
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      }],
      
      # Cognito permissions (if enabled)
      var.enable_cognito_permissions ? [{
        Effect = "Allow"
        Action = [
				"cognito-idp:AdminCreateUser",
				"cognito-idp:AdminGetUser",
				"cognito-idp:AdminUpdateUserAttributes",
				"cognito-idp:AdminDisableUser",
				"cognito-idp:AdminInitiateAuth",
				"cognito-idp:AdminResetUserPassword",
				"cognito-idp:ListUsers",
				"cognito-idp:AdminAddUserToGroup",
				"cognito-idp:AdminRemoveUserFromGroup",
				"cognito-idp:ListGroups",
				"cognito-idp:AdminListGroupsForUser"
        ]
        Resource = var.cognito_user_pool_arn
      }] : []
    )
  })
}