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
  
  # Default Cognito auth for HTTPS listener default action
  default_cognito_auth = {
    user_pool_arn              = module.cognito.user_pool_arn
    user_pool_client_id        = module.cognito.user_pool_client_id
    user_pool_domain           = module.cognito.user_pool_domain
    on_unauthenticated_request = "authenticate"
    scope                      = "openid profile"
    session_cookie_name        = "AWSELBAuthSessionCookie"
    session_timeout            = 3600
  }
  
  lambda_integrations = {
    user-auth-status = {
      lambda_arn           = module.user_auth_lambda.lambda_function_arn
      lambda_function_name = module.user_auth_lambda.lambda_function_name
      path_patterns        = ["/oauth2/idpresponse*", "/api/auth/status*"]
      priority             = 89
      cognito_auth         = null 
    }
    user-auth = {
      lambda_arn           = module.user_auth_lambda.lambda_function_arn
      lambda_function_name = module.user_auth_lambda.lambda_function_name
      path_patterns        = ["/authorize", "/auth/*", "/login*", "/logout*"]
      priority             = 90
      cognito_auth = {
        user_pool_arn              = module.cognito.user_pool_arn
        user_pool_client_id        = module.cognito.user_pool_client_id
        user_pool_domain           = module.cognito.user_pool_domain
        on_unauthenticated_request = "authenticate"
        scope                      = "openid profile"
        session_cookie_name        = "AWSELBAuthSessionCookie"
        session_timeout            = 3600
      }
    }
    assistant-chatbot = {
      lambda_arn           = module.assistant_lambda.lambda_function_arn
      lambda_function_name = module.assistant_lambda.lambda_function_name
      path_patterns        = ["/api/assistant/*", "/api/assistant"]
      priority             = 95
      cognito_auth = {
        user_pool_arn              = module.cognito.user_pool_arn
        user_pool_client_id        = module.cognito.user_pool_client_id
        user_pool_domain           = module.cognito.user_pool_domain
        on_unauthenticated_request = "authenticate"
        scope                      = "openid profile"
        session_cookie_name        = "AWSELBAuthSessionCookie"
        session_timeout            = 3600
      }
    }
    user-processor = {
      lambda_arn           = module.user_lambda.lambda_function_arn
      lambda_function_name = module.user_lambda.lambda_function_name
      path_patterns        = ["/api/users", "/api/users/*"]
      priority             = 100
      cognito_auth = {
        user_pool_arn              = module.cognito.user_pool_arn
        user_pool_client_id        = module.cognito.user_pool_client_id
        user_pool_domain           = module.cognito.user_pool_domain
        on_unauthenticated_request = "authenticate"
        scope                      = "openid profile"
        session_cookie_name        = "AWSELBAuthSessionCookie"
        session_timeout            = 3600
      }
    }
    transaction-processor = {
      lambda_arn           = module.transaction_lambda.lambda_function_arn
      lambda_function_name = module.transaction_lambda.lambda_function_name
      path_patterns        = ["/api/transactions", "/api/transactions/*"]
      priority             = 101
      cognito_auth = {
        user_pool_arn              = module.cognito.user_pool_arn
        user_pool_client_id        = module.cognito.user_pool_client_id
        user_pool_domain           = module.cognito.user_pool_domain
        on_unauthenticated_request = "authenticate"
        scope                      = "openid profile"
        session_cookie_name        = "AWSELBAuthSessionCookie"
        session_timeout            = 3600
      }
    }
    log-processor = {
      lambda_arn           = module.log_lambda.lambda_function_arn
      lambda_function_name = module.log_lambda.lambda_function_name
      path_patterns        = ["/api/logs", "/api/logs/*"]
      priority             = 102
      cognito_auth = {
        user_pool_arn              = module.cognito.user_pool_arn
        user_pool_client_id        = module.cognito.user_pool_client_id
        user_pool_domain           = module.cognito.user_pool_domain
        on_unauthenticated_request = "authenticate"
        scope                      = "openid profile"
        session_cookie_name        = "AWSELBAuthSessionCookie"
        session_timeout            = 3600  
      }
    }
  }

  depends_on = [module.user_lambda, module.user_auth_lambda, module.transaction_lambda, module.assistant_lambda, module.log_lambda]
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
  domain_name             = var.domain_name
  frontend_callback_urls  = var.cognito_callback_urls
  frontend_logout_urls    = var.cognito_logout_urls
  documents_bucket_arn    = module.s3.bucket_arns["documents"]
}

# ------------------------------------------------------------------------------
# EMAIL SERVICE (SES)
# Amazon Simple Email Service for sending verification emails
# ------------------------------------------------------------------------------
module "ses" {
  source = "./modules/ses"

  project_name          = var.project_name
  environment           = var.environment
  domain_name           = var.domain_name
  from_email            = "noreply@${var.domain_name}"
  route53_zone_id       = aws_route53_zone.main.zone_id
  create_configuration_set = true

  tags = {
    Service = "Email"
  }
}

# ------------------------------------------------------------------------------
# EMAIL QUEUE (SQS)
# Queue for decoupled email sending pattern
# ------------------------------------------------------------------------------
module "email_queue" {
  source = "./modules/sqs"

  project_name = var.project_name
  environment  = var.environment
  queue_name   = "${var.project_name}-email-queue-${var.environment}"

  # Queue configuration for email sending
  visibility_timeout_seconds = 300   # 5 minutes (Lambda timeout + buffer)
  message_retention_seconds  = 345600 # 4 days
  receive_wait_time_seconds  = 10    # Long polling enabled
  max_message_size           = 262144 # 256 KB

  # Dead letter queue for failed email sends
  enable_dlq                    = true
  max_receive_count             = 3
  dlq_message_retention_seconds = 1209600 # 14 days

  enable_encryption = true

  create_queue_policy = true
  allowed_sender_arns = [
    module.ecs_services["client"].task_role_arn,
    module.ecs_services["account"].task_role_arn,
  ]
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
# S3 BUCKET POLICY FOR CLOUDFRONT ACCESS
# Applied separately to avoid circular dependency (CloudFront needs S3, S3 policy needs CloudFront ARN)
# ------------------------------------------------------------------------------
resource "aws_s3_bucket_policy" "cloudfront_access" {
  bucket = module.s3.bucket_ids["frontend"]

  policy = jsonencode({
    Version = "2012-10-17",
    Statement = [{
      Sid       = "AllowCloudFrontServicePrincipal",
      Effect    = "Allow",
      Principal = {
        Service = "cloudfront.amazonaws.com"
      },
      Action    = "s3:GetObject",
      Resource  = "${module.s3.bucket_arns["frontend"]}/*",
      Condition = {
        StringEquals = {
          "AWS:SourceArn" = module.cloudfront.distribution_arn
        }
      }
    }]
  })

  depends_on = [
    module.cloudfront,
    module.s3
  ]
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

data "aws_region" "current" {}