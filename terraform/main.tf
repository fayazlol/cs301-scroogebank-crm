# ------------------------------------------------------------------------------
# TERRAFORM STATE MANAGEMENT & NETWORKING
# These foundational modules are created once for the entire environment.
# ------------------------------------------------------------------------------
# module "terraform_state_s3" {
#   source      = "./modules/s3"
#   bucket_name = "scrooge-crm-g9-tfstate-bucket"
# }

# module "terraform_state_dynamodb" {
#   source     = "./modules/dynamodb"
#   table_name = "scrooge-crm-tf-locks"
# }

module "network" {
  source             = "./modules/network"
  project_name       = var.project_name
  environment        = var.environment
  vpc_cidr           = var.vpc_cidr
  availability_zones = var.availability_zones
}

# ------------------------------------------------------------------------------
# DATA LAYER (DYNAMODB TABLES)
# ------------------------------------------------------------------------------
module "dynamodb" {
  source       = "./modules/dynamodb"
  project_name = var.project_name
  environment  = var.environment
}

# ------------------------------------------------------------------------------
# SHARED SSL/TLS CERTIFICATES
# ------------------------------------------------------------------------------

# Certificate for CloudFront - MUST be in us-east-1
# Created FIRST to get validation options
module "acm_cloudfront" {
  source = "./modules/acm"
  # This tells Terraform to use the provider alias configured for us-east-1
  providers = {
    aws = aws.us-east-1
  }

  project_name              = var.project_name
  environment               = var.environment
  domain_name               = var.domain_name
  # Enable validation now that DNS is propagated
  validation_record_fqdns   = values(aws_route53_record.cert_validation)[*].fqdn
}

# Certificate for ALB - MUST be in the same region as the ALB (ap-southeast-1)
module "acm_alb" {
  source = "./modules/acm"

  project_name              = var.project_name
  environment               = var.environment
  domain_name               = var.domain_name
  # Don't validate yet - will be done manually after DNS is configured
  validation_record_fqdns   = []
}

# Route 53 DNS Management
# Creates validation records after ACM certificates are created
resource "aws_route53_zone" "main" {
  name = var.domain_name

  tags = {
    Name        = "${var.project_name}-hosted-zone-${var.environment}"
    Environment = var.environment
    Project     = var.project_name
  }

  lifecycle {
    prevent_destroy = true
  }
}

# ACM Validation Records for CloudFront certificate
resource "aws_route53_record" "cert_validation" {
  for_each = {
    for dvo in module.acm_cloudfront.validation_options : dvo.domain_name => {
      name   = dvo.resource_record_name
      record = dvo.resource_record_value
      type   = dvo.resource_record_type
    }
  }

  allow_overwrite = true
  name            = each.value.name
  records         = [each.value.record]
  ttl             = 60
  type            = each.value.type
  zone_id         = aws_route53_zone.main.zone_id
}

# CloudFront Alias Record - points domain to CloudFront
resource "aws_route53_record" "cloudfront" {
  zone_id = aws_route53_zone.main.zone_id
  name    = var.domain_name
  type    = "A"

  alias {
    name                   = module.cloudfront.domain_name
    zone_id                = module.cloudfront.hosted_zone_id
    evaluate_target_health = false
  }
}

# ------------------------------------------------------------------------------
# DATA & CACHING LAYER
# Three separate databases for each microservice
# ------------------------------------------------------------------------------

# User Service Database (with Redis cache)
# module "user_database" {
#   source                  = "./modules/database"
#   project_name            = var.project_name
#   environment             = var.environment
#   database_subnet_ids     = module.network.database_subnet_ids
#   db_security_group_id    = module.network.db_security_group_id
#   redis_security_group_id = module.network.redis_security_group_id
#   vpc_id                  = module.network.vpc_id
  
#   service_name            = "user"
#   db_name                 = "userservice"
#   db_username             = var.db_username
#   db_password             = var.db_password
#   enable_redis            = true
#   enable_read_replica     = true
# }

# # Client Service Database (with Redis cache)
# module "client_database" {
#   source                  = "./modules/database"
#   project_name            = var.project_name
#   environment             = var.environment
#   database_subnet_ids     = module.network.database_subnet_ids
#   db_security_group_id    = module.network.db_security_group_id
#   redis_security_group_id = module.network.redis_security_group_id
#   vpc_id                  = module.network.vpc_id
  
#   service_name            = "client"
#   db_name                 = "clientservice"
#   db_username             = var.db_username
#   db_password             = var.db_password
#   enable_redis            = true
#   enable_read_replica     = true
# }

# Transaction Service Database (read replica only, no cache)
module "transaction_database" {
  source                  = "./modules/database"
  project_name            = var.project_name
  environment             = var.environment
  database_subnet_ids     = module.network.database_subnet_ids
  db_security_group_id    = module.network.db_security_group_id
  redis_security_group_id = module.network.redis_security_group_id
  vpc_id                  = module.network.vpc_id
  
  service_name            = "transaction"
  db_name                 = "transactionservice"
  db_username             = var.db_username
  db_password             = var.db_password
  enable_redis            = false  # No ElastiCache for transaction service
  enable_read_replica     = true
}


# ------------------------------------------------------------------------------
# SHARED APPLICATION INFRASTRUCTURE (ALB & ECS Cluster)
# ------------------------------------------------------------------------------
module "alb" {
  source                = "./modules/alb"
  project_name          = var.project_name
  environment           = var.environment
  vpc_id                = module.network.vpc_id
  public_subnet_ids     = module.network.public_subnet_ids
  alb_security_group_id = module.network.alb_security_group_id
  # Pass the ARN from the regional 'acm_alb' module
  acm_certificate_arn   = module.acm_alb.certificate_arn
  
  # Cognito authentication parameters
  cognito_user_pool_arn       = module.cognito.user_pool_arn
  cognito_user_pool_client_id = module.cognito.user_pool_client_id
  cognito_user_pool_domain    = module.cognito.user_pool_domain
}

# ------------------------------------------------------------------------------
# SHARED S3 BUCKETS (for Application Content)
# ------------------------------------------------------------------------------
module "s3" {
  source = "./modules/s3"

  buckets = {
    "frontend" = {
      name       = "${var.project_name}-frontend-bucket-${var.environment}"
      is_website = true
    },
    "documents" = {
      name       = "${var.project_name}-documents-bucket-${var.environment}"
      is_website = false
    }
  }
}

# ------------------------------------------------------------------------------
# EDGE LAYER (CLOUDFRONT)
# Creates the CDN for the frontend and the WAF for security.
# ------------------------------------------------------------------------------
module "cloudfront" {
  source = "./modules/cloudfront"
  providers = { aws = aws.us-east-1 }

  project_name                   = var.project_name
  environment                    = var.environment
  domain_name                    = var.domain_name
  s3_bucket_regional_domain_name = module.s3.bucket_regional_domain_names["frontend"]
  alb_dns_name                   = module.alb.dns_name
  # Pass the ARN from the global 'acm_cloudfront' module
  acm_certificate_arn            = module.acm_cloudfront.certificate_arn
}

# ------------------------------------------------------------------------------
# AUTHENTICATION & AUTHORIZATION (COGNITO)
# User authentication, authorization, and identity management
# ------------------------------------------------------------------------------
module "cognito" {
  source = "./modules/cognito"

  project_name            = var.project_name
  environment             = var.environment
  frontend_callback_urls  = var.cognito_callback_urls
  frontend_logout_urls    = var.cognito_logout_urls
  documents_bucket_arn    = module.s3.bucket_arns["documents"]
}

# ------------------------------------------------------------------------------
# MICROSERVICES LAYER
# This block iterates over the 'microservices' map and creates a dedicated
# ECS service and ALB target group for each one.
# ------------------------------------------------------------------------------

# A single, shared ECS cluster to host all our microservices.
# resource "aws_ecs_cluster" "main" {
#   name = "${var.project_name}-cluster-${var.environment}"
# }

# module "ecs_services" {
#   source   = "./modules/ecs"
#   for_each = var.microservices # This creates one module instance per service

#   # --- General Info ---
#   project_name          = "${var.project_name}-${each.key}" 
#   environment           = var.environment
#   ecs_cluster_name      = aws_ecs_cluster.main.name
#   vpc_id                = module.network.vpc_id
#   private_subnet_ids    = module.network.private_subnet_ids
#   ecs_security_group_id = module.network.ecs_security_group_id

#   # --- ALB Connection Info ---
#   alb_listener_arn           = module.alb.listener_arn
#   path_pattern               = each.value.path_pattern
#   alb_listener_rule_priority = each.value.priority

#   # --- Container & Task Info ---
#   container_image = each.value.container_image
#   container_port  = each.value.container_port
#   task_cpu        = each.value.task_cpu
#   task_memory     = each.value.task_memory

#   # --- Database Connection Info (passed to the container) ---
#   db_endpoint            = module.database.db_cluster_endpoint
#   db_name                = module.database.db_name
#   db_username            = var.db_username
#   db_password_secret_arn = module.database.db_password_secret_arn
#   redis_endpoint         = module.database.redis_endpoint
#   redis_port             = module.database.redis_port

#   # --- Auto Scaling Configuration ---
#   min_capacity        = 1    # Minimum number of tasks
#   max_capacity        = 10   # Maximum number of tasks
#   cpu_target_value    = 70   # CPU utilization target (percentage)
#   memory_target_value = 80   # Memory utilization target (percentage)
# }

# ------------------------------------------------------------------------------
# SFTP SERVER FOR TRANSACTION FILES
# ------------------------------------------------------------------------------
module "sftp_server" {
  source = "./modules/sftp"

  project_name         = var.project_name
  environment          = var.environment
  vpc_id               = module.network.vpc_id
  private_subnet_ids   = module.network.private_subnet_ids
  instance_type        = "t3.micro"
  sftp_secret_id       = aws_secretsmanager_secret.sftp_credentials.id
  
  # Allow access from VPC and Lambda security group
  allowed_cidr_blocks  = [module.network.vpc_cidr]
}

# # ------------------------------------------------------------------------------
# # SECRETS MANAGER SECRET FOR SFTP CREDENTIALS
# # ------------------------------------------------------------------------------
resource "aws_secretsmanager_secret" "sftp_credentials" {
  name                    = "sftp/transaction-ingest-key"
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
# SSM PARAMETERS FOR SFTP CONFIGURATION (COMMENTED FOR FUTURE USE)
# ------------------------------------------------------------------------------
# resource "aws_ssm_parameter" "sftp_secret_name" {
#   name  = "/${var.project_name}/${var.environment}/sftp/secret-name"
#   type  = "String"
#   value = aws_secretsmanager_secret.sftp_credentials.name
#   description = "Name of the Secrets Manager secret containing SFTP credentials"

#   tags = {
#     Name        = "${var.project_name}-${var.environment}-sftp-secret-name"
#     Environment = var.environment
#     Project     = var.project_name
#   }
# }

# resource "aws_ssm_parameter" "sftp_path" {
#   name  = "/${var.project_name}/${var.environment}/sftp/path"
#   type  = "String"
#   value = "/home/ec2-user/sftp/transactions"
#   description = "Remote path on SFTP server where transaction files are stored"

#   tags = {
#     Name        = "${var.project_name}-${var.environment}-sftp-path"
#     Environment = var.environment
#     Project     = var.project_name
#   }
# }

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
  db_password_secret_arn   = module.transaction_database.db_password_secret_arn

  # Environment variables for transaction processing
  environment_variables = {
    SFTP_SECRET_NAME       = aws_secretsmanager_secret.sftp_credentials.name
    SFTP_PATH              = var.sftp_path
    DB_ENDPOINT            = module.transaction_database.db_cluster_endpoint
    DB_READER              = module.transaction_database.db_cluster_reader_endpoint
    DB_NAME                = module.transaction_database.db_name
    DB_USERNAME            = var.db_username
    DB_PASSWORD_SECRET_ARN = module.transaction_database.db_password_secret_arn
  }

  # EventBridge schedule configuration
  enable_schedule      = true
  schedule_expression  = "rate(15 minutes)"
  schedule_description = "Trigger transaction processing Lambda every 15 minutes"

  # Lambda configuration
  lambda_runtime     = "python3.11"
  lambda_timeout     = 300  # 5 minutes
  lambda_memory_size = 256
  log_retention_days = 7

  lambda_tags = {
    Purpose = "Process transaction files from SFTP server"
  }

  depends_on = [module.transaction_database, module.sftp_server]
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

  # Environment variables for user management
  environment_variables = {
    COGNITO_USER_POOL_ID     = module.cognito.user_pool_id
    COGNITO_CLIENT_ID        = module.cognito.backend_client_id
    COGNITO_CLIENT_SECRET    = module.cognito.backend_client_secret
    COGNITO_DOMAIN           = module.cognito.cognito_domain_url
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

  depends_on = [module.cognito]
}

data "aws_region" "current" {}

