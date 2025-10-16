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
# SHARED SSL/TLS CERTIFICATES
# ------------------------------------------------------------------------------

# Certificate for CloudFront - MUST be in us-east-1
module "acm_cloudfront" {
  source = "./modules/acm"
  # This tells Terraform to use the provider alias configured for us-east-1
  providers = {
    aws = aws.us-east-1
  }

  project_name = var.project_name
  environment  = var.environment
  domain_name  = var.domain_name
}

# Certificate for ALB - MUST be in the same region as the ALB (ap-southeast-1)
module "acm_alb" {
  source = "./modules/acm"
  # No provider alias is needed here, so it uses the default provider

  project_name = var.project_name
  environment  = var.environment
  domain_name  = var.domain_name
}

# ------------------------------------------------------------------------------
# DATA & CACHING LAYER
# ------------------------------------------------------------------------------
module "database" {
  source                  = "./modules/database"
  project_name            = var.project_name
  environment             = var.environment
  database_subnet_ids     = module.network.database_subnet_ids
  db_security_group_id    = module.network.db_security_group_id
  redis_security_group_id = module.network.redis_security_group_id
  vpc_id                  = module.network.vpc_id
  db_name                 = var.db_name
  db_username             = var.db_username
  db_password             = var.db_password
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
}

# A single, shared ECS cluster to host all our microservices.
resource "aws_ecs_cluster" "main" {
  name = "${var.project_name}-cluster-${var.environment}"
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

  project_name                   = var.project_name
  environment                    = var.environment
  domain_name                    = var.domain_name
  s3_bucket_regional_domain_name = module.s3.bucket_regional_domain_names["frontend"]
  alb_dns_name                   = module.alb.dns_name
  # Pass the ARN from the global 'acm_cloudfront' module
  acm_certificate_arn            = module.acm_cloudfront.certificate_arn
}

# ------------------------------------------------------------------------------
# MICROSERVICES LAYER
# This block iterates over the 'microservices' map and creates a dedicated
# ECS service and ALB target group for each one.
# ------------------------------------------------------------------------------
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

  # --- Container & Task Info ---
  container_image = each.value.container_image
  container_port  = each.value.container_port
  task_cpu        = each.value.task_cpu
  task_memory     = each.value.task_memory

  # --- Database Connection Info (passed to the container) ---
  db_endpoint            = module.database.db_cluster_endpoint
  db_name                = module.database.db_name
  db_username            = var.db_username
  db_password_secret_arn = module.database.db_password_secret_arn
}

