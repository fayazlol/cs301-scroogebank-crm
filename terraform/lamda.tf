# ------------------------------------------------------------------------------
# LAMBDA FUNCTIONS
# ------------------------------------------------------------------------------

# Transaction Processing Lambda 
module "transaction_lambda" {
  source = "./modules/lambda"

  project_name             = var.project_name
  environment              = var.environment
  lambda_name              = "transaction-processor"
  lambda_handler           = "lambda_handler.lambda_handler"
  
  # Networking
  vpc_id                   = module.network.vpc_id
  private_subnet_ids       = module.network.private_subnet_ids
  lambda_security_group_id = module.network.lambda_security_group_id

  sftp_secret_name         = aws_secretsmanager_secret.sftp_credentials.name
  db_password_secret_arn   = module.databases["user"].db_password_secret_arn

  # Grant permissions to send messages to both queue and DLQ 
  sqs_send_message_arns = [
    module.logging_queue.queue_arn,
    module.logging_queue.dlq_arn
  ]

  # Environment variables for transaction processing
  environment_variables = {
    SFTP_SECRET_NAME       = aws_secretsmanager_secret.sftp_credentials.name
    SFTP_PATH              = var.sftp_path
    DB_ENDPOINT            = module.databases["user"].db_cluster_endpoint
    DB_READER              = module.databases["user"].db_cluster_reader_endpoint
    DB_NAME                = module.databases["user"].db_name
    DB_USERNAME            = var.db_username
    DB_PASSWORD_SECRET_ARN = module.databases["user"].db_password_secret_arn
    SQS_LOG_QUEUE_URL      = module.logging_queue.queue_url
    SQS_LOG_DLQ_URL        = module.logging_queue.dlq_url
    DEFAULT_LIST_LIMIT     = "100"
    CORS_ALLOW_ORIGIN      = "https://${var.domain_name}"
  }

  # EventBridge schedule configuration
  enable_schedule      = false
  # schedule_expression  = "rate(15 minutes)"
  # schedule_description = "Trigger transaction processing Lambda every 15 minutes"

  # Lambda configuration
  lambda_runtime     = "python3.11"
  lambda_timeout     = 300  # 5 minutes
  lambda_memory_size = 256
  log_retention_days = 7

  lambda_tags = {
    Purpose = "Process transaction files from SFTP server"
  }

  # depends_on = [module.databases, module.sftp_server, module.logging_queue]
  depends_on = [module.databases,module.logging_queue]
}

# User Management Lambda 
module "user_lambda" {
  source = "./modules/lambda"

  project_name             = var.project_name
  environment              = var.environment
  lambda_name              = "user-processor"
  lambda_handler           = "lambda_handler.lambda_handler"
  
  # Networking
  vpc_id                   = module.network.vpc_id
  private_subnet_ids       = module.network.private_subnet_ids
  lambda_security_group_id = module.network.lambda_security_group_id

  # IAM permissions for Cognito user management
  enable_cognito_permissions = true
  cognito_user_pool_arn      = module.cognito.user_pool_arn

  # Grant permissions to send messages to both queue and DLQ for logging
  sqs_send_message_arns = [
    module.logging_queue.queue_arn,
    module.logging_queue.dlq_arn
  ]

  # Environment variables for user management
  environment_variables = {
    COGNITO_USER_POOL_ID     = module.cognito.user_pool_id
    COGNITO_CLIENT_ID        = module.cognito.user_pool_client_id
    COGNITO_DOMAIN           = module.cognito.cognito_domain_url
    FLASK_SECRET_KEY         = var.flask_secret_key
    SQS_LOG_QUEUE_URL        = module.logging_queue.queue_url
    SQS_LOG_DLQ_URL          = module.logging_queue.dlq_url
  }

  enable_schedule = false

  # Lambda configuration
  lambda_runtime     = "python3.11"
  lambda_timeout     = 30  
  lambda_memory_size = 256
  log_retention_days = 14  # Longer retention for user management operations

  lambda_tags = {
    Purpose = "Manage admin and agent users in Cognito"
  }

  depends_on = [module.cognito, module.logging_queue]
}

# User Authentication Lambda 
module "user_auth_lambda" {
  source = "./modules/lambda"

  project_name             = var.project_name
  environment              = var.environment
  lambda_name              = "user-auth"
  lambda_handler           = "lambda_handler.lambda_handler"
  
  # Networking
  vpc_id                   = module.network.vpc_id
  private_subnet_ids       = module.network.private_subnet_ids
  lambda_security_group_id = module.network.lambda_security_group_id

  # IAM permissions for Cognito (read-only for OAuth)
  enable_cognito_permissions = true
  cognito_user_pool_arn      = module.cognito.user_pool_arn

  environment_variables = {
    COGNITO_BASE_URL       = module.cognito.cognito_domain_url
    COGNITO_CLIENT_ID      = module.cognito.user_pool_client_id
    COGNITO_CLIENT_SECRET  = module.cognito.user_pool_client_secret
    COGNITO_USER_POOL_ID   = module.cognito.user_pool_id
    OAUTH_LOGOUT_URI       = "https://${var.domain_name}/"
    OAUTH_REDIRECT_URI     = "https://${var.domain_name}/authorize"
    OAUTH_SCOPES           = "openid profile"
    FLASK_SECRET_KEY       = var.flask_secret_key
  }

  enable_schedule = false

  # Lambda configuration
  lambda_runtime     = "python3.11"
  lambda_timeout     = 30  
  lambda_memory_size = 256
  log_retention_days = 14

  lambda_tags = {
    Purpose = "Handle OAuth authentication callbacks"
  }

  depends_on = [module.cognito]
}

module "log_lambda" {
  source = "./modules/lambda"

  project_name             = var.project_name
  environment              = var.environment
  lambda_name              = "log-processor"
  lambda_handler           = "lambda_handler.lambda_handler"
  
  # Networking
  vpc_id                   = module.network.vpc_id
  private_subnet_ids       = module.network.private_subnet_ids
  lambda_security_group_id = module.network.lambda_security_group_id

  # IAM permissions for DynamoDB
  enable_dynamodb_permissions = true
  dynamodb_table_arns = [
    module.dynamodb.application_logs_table_arn,
    module.dynamodb.user_activity_table_arn,
    module.dynamodb.transaction_logs_table_arn,
    "${module.dynamodb.application_logs_table_arn}/index/*",
    "${module.dynamodb.user_activity_table_arn}/index/*",
    "${module.dynamodb.transaction_logs_table_arn}/index/*"
  ]

  # SQS trigger configuration
  sqs_queue_arns       = [module.logging_queue.queue_arn]
  sqs_batch_size       = 10  # Process 10 messages at a time
  sqs_max_concurrency  = 100  # Support 100 concurrent agents

  # Environment variables for log processing
  environment_variables = {
    APPLICATION_LOGS_TABLE = module.dynamodb.application_logs_table_name
    USER_ACTIVITY_TABLE    = module.dynamodb.user_activity_table_name
    TRANSACTION_LOGS_TABLE = module.dynamodb.transaction_logs_table_name
  }

  enable_schedule = false

  # Lambda configuration
  lambda_runtime     = "python3.11"
  lambda_timeout     = 300  
  lambda_memory_size = 512  
  log_retention_days = 14  

  lambda_tags = {
    Purpose = "Process application logs and store in DynamoDB"
    Feature = "Logging and Audit Trail"
  }

  depends_on = [module.dynamodb, module.logging_queue]
}

# Mailer Lambda (consumes email queue and sends via SES)
module "mailer_lambda" {
  source = "./modules/lambda"

  project_name             = var.project_name
  environment              = var.environment
  lambda_name              = "mailer"
  lambda_handler           = "lambda_handler.lambda_handler"
  
  # Networking
  vpc_id                   = module.network.vpc_id
  private_subnet_ids       = module.network.private_subnet_ids
  lambda_security_group_id = module.network.lambda_security_group_id

  # IAM permissions for SES
  additional_iam_policy_arns = [
    module.ses.ses_send_email_policy_arn
  ]

  # SQS trigger configuration - consumes from email queue
  sqs_queue_arns       = [module.email_queue.queue_arn]
  sqs_batch_size       = 10  # Process 10 email requests at a time
  sqs_max_concurrency  = 50  # Support concurrent email sending

  # Environment variables for email sending
  environment_variables = {
    SES_FROM_EMAIL          = "noreply@${var.domain_name}"
    SES_CONFIGURATION_SET   = module.ses.configuration_set_name
    FROM_EMAIL              = "noreply@${var.domain_name}"
  }

  enable_schedule = false

  # Lambda configuration
  lambda_runtime     = "python3.11"
  lambda_timeout     = 60  # 1 minute for email sending
  lambda_memory_size = 256
  log_retention_days = 14

  lambda_tags = {
    Purpose = "Send emails via SES from queue"
    Service = "Email"
  }

  depends_on = [module.ses, module.email_queue]
}

# ------------------------------------------------------------------------------
# AI ASSISTANT CHATBOT LAMBDA
# Provides AI-powered navigation assistance for CRM users
# ------------------------------------------------------------------------------
module "assistant_lambda" {
  source = "./modules/lambda"

  project_name             = var.project_name
  environment              = var.environment
  lambda_name              = "assistant-chatbot"
  lambda_handler           = "lambda_handler.lambda_handler"
  
  # Networking - Lambda needs internet access for Gemini API
  vpc_id                   = module.network.vpc_id
  private_subnet_ids       = module.network.private_subnet_ids
  lambda_security_group_id = module.network.lambda_security_group_id

  # Grant permission to read Gemini API key from Secrets Manager
  additional_secret_arns = [
    data.aws_secretsmanager_secret.gemini_api_key.arn
  ]

  # Environment variables for AI assistant
  environment_variables = {
    GOOGLE_API_KEY_SECRET_NAME = data.aws_secretsmanager_secret.gemini_api_key.name
    GEMINI_MODEL               = "gemini-2.5-flash"
    GEMINI_TEMPERATURE         = "0.7"
    CORS_ALLOW_ORIGIN          = "https://${var.domain_name}"
    LOG_LEVEL                  = "INFO"
  }

  # No scheduled events needed (ALB-triggered only)
  enable_schedule = false

  # Lambda configuration
  lambda_runtime     = "python3.11"
  lambda_timeout     = 30   # 30 seconds for API response
  lambda_memory_size = 512  # More memory for AI processing
  log_retention_days = 14

  lambda_tags = {
    Purpose = "AI assistant chatbot for CRM navigation"
    Service = "Assistant"
    Feature = "AI-Powered Help"
  }
}

# ------------------------------------------------------------------------------
# LOGGING INFRASTRUCTURE (Feature 3)
# SQS queue for log messages + Lambda processor + DynamoDB storage
# ------------------------------------------------------------------------------

# SQS Queue for Application Logs
module "logging_queue" {
  source = "./modules/sqs"

  project_name = var.project_name
  environment  = var.environment
  queue_name   = "${var.project_name}-application-logs-queue-${var.environment}"

  # Queue configuration for logging
  visibility_timeout_seconds = 900  # 
  message_retention_seconds  = 345600  # 4 days
  receive_wait_time_seconds  = 10  # Long polling enabled
  max_message_size           = 262144  # 256 KB

  # Dead letter queue for failed log processing
  enable_dlq                      = true
  max_receive_count               = 3
  dlq_message_retention_seconds   = 1209600  # 14 days

  # Encryption
  enable_encryption = true

  create_queue_policy = true
  allowed_sender_arns = [
    module.ecs_services["client"].task_role_arn,
    module.ecs_services["account"].task_role_arn
    # Note: Lambda functions (transaction_lambda, user_lambda) have IAM permissions
    # via sqs_send_message_arns parameter, so they don't need to be in the queue policy
    # to avoid circular dependency
  ]
}
