# ------------------------------------------------------------------------------
# MICROSERVICES LAYER
# This block iterates over the 'microservices' map and creates a dedicated
# ECS service and ALB target group for each one.
# ------------------------------------------------------------------------------
locals {
  database_mapping = {
    "client" = {
      db_endpoint            = module.databases["client"].db_cluster_endpoint
      db_name                = module.databases["client"].db_name
      db_password_secret_arn = module.databases["client"].db_password_secret_arn
      redis_endpoint         = module.databases["client"].redis_endpoint
      redis_port             = module.databases["client"].redis_port
    }
    "account" = {
      db_endpoint            = module.databases["user"].db_cluster_endpoint
      db_name                = module.databases["user"].db_name
      db_password_secret_arn = module.databases["user"].db_password_secret_arn
      redis_endpoint         = module.databases["user"].redis_endpoint
      redis_port             = module.databases["user"].redis_port
    }
  }
}

# # A single, shared ECS cluster to host all our microservices.
resource "aws_ecs_cluster" "main" {
  name = "${var.project_name}-cluster-${var.environment}"
}

module "ecs_services" {
  source   = "./modules/ecs"
  for_each = var.microservices # This creates one module instance per service

  # --- General Info ---
  project_name          = "${var.project_name}-${each.key}" 
  environment           = var.environment
  ecs_cluster_name      = aws_ecs_cluster.main.name
  vpc_id                = module.network.vpc_id
  private_subnet_ids    = module.network.private_subnet_ids
  ecs_security_group_id = module.network.ecs_security_group_id

  # --- ALB Connection Info ---
  alb_listener_arn           = module.alb.listener_arn
  path_pattern               = each.value.path_pattern
  alb_listener_rule_priority = each.value.priority

  # --- Cognito Authentication ---
  cognito_auth = {
    user_pool_arn              = module.cognito.user_pool_arn
    user_pool_client_id        = module.cognito.user_pool_client_id
    user_pool_domain           = module.cognito.user_pool_domain
    on_unauthenticated_request = "authenticate"
    scope                      = "openid profile"
    session_cookie_name        = "AWSELBAuthSessionCookie"
    session_timeout            = 3600
  }

  # --- Cognito Environment Variables ---
  cognito_region        = var.aws_region
  cognito_user_pool_id  = module.cognito.user_pool_id
  cognito_client_id     = module.cognito.user_pool_client_id

  # --- Container & Task Info ---
  container_image = each.value.container_image
  container_port  = each.value.container_port
  task_cpu        = each.value.task_cpu
  task_memory     = each.value.task_memory

  # --- Database Connection Info (mapped per service) ---
  db_endpoint            = local.database_mapping[each.key].db_endpoint
  db_name                = local.database_mapping[each.key].db_name
  db_username            = var.db_username
  db_password_secret_arn = local.database_mapping[each.key].db_password_secret_arn
  redis_endpoint         = local.database_mapping[each.key].redis_endpoint
  redis_port             = local.database_mapping[each.key].redis_port

  # --- SQS Queue Configuration (only for client service) ---
  email_queue_url = each.key == "client" ? module.email_queue.queue_url : ""
  email_queue_arn = each.key == "client" ? module.email_queue.queue_arn : ""
  
  # --- SQS Log Queue Configuration (for all services) ---
  sqs_log_queue_url = module.logging_queue.queue_url
  sqs_log_queue_arn = module.logging_queue.queue_arn
  sqs_log_dlq_url   = module.logging_queue.dlq_url != null ? module.logging_queue.dlq_url : ""
  sqs_log_dlq_arn   = module.logging_queue.dlq_arn != null ? module.logging_queue.dlq_arn : ""

  # --- Auto Scaling Configuration ---
  min_capacity        = 1    # Minimum number of tasks
  max_capacity        = 10   # Maximum number of tasks
  cpu_target_value    = 70   # CPU utilization target (percentage)
  memory_target_value = 80   # Memory utilization target (percentage)
}

# ------------------------------------------------------------------------------
# SFTP SERVER FOR TRANSACTION FILES
# ------------------------------------------------------------------------------
module "sftp_server" {
  source = "./modules/sftp"

  project_name         = var.project_name
  environment          = var.environment
  vpc_id               = module.network.vpc_id
  private_subnet_ids   = module.network.private_subnet_ids
  instance_type        = "t2.micro"
  sftp_secret_id       = aws_secretsmanager_secret.sftp_credentials.id
  
  # Allow access from VPC and Lambda security group
  allowed_cidr_blocks  = [module.network.vpc_cidr]
}

# # ------------------------------------------------------------------------------
# # SECRETS MANAGER SECRET FOR SFTP CREDENTIALS
# # ------------------------------------------------------------------------------
resource "aws_secretsmanager_secret" "sftp_credentials" {
  name                    = "sftp-transaction-ingest-key"
  description             = "SFTP credentials for transaction file processing"
  recovery_window_in_days = 7

  tags = {
    Name        = "${var.project_name}-${var.environment}-sftp-secret"
    Environment = var.environment
    Project     = var.project_name
    Purpose     = "SFTP authentication for transaction processing"
  }
}

# ------------------------------------------------------------------------------
# SECRETS MANAGER SECRET FOR GEMINI API KEY
# ------------------------------------------------------------------------------
resource "aws_secretsmanager_secret" "gemini_api_key" {
  name                    = "gemini-api-key"
  description             = "Google Gemini API key for AI assistant chatbot"
  recovery_window_in_days = 7

  tags = {
    Name        = "${var.project_name}-${var.environment}-gemini-secret"
    Environment = var.environment
    Project     = var.project_name
    Purpose     = "AI assistant chatbot authentication"
  }
}