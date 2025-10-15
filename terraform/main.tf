# -----------------------------------------------------------------------------
# ROOT main.tf
# This file orchestrates the deployment of all modules for the Scrooge CRM.
# -----------------------------------------------------------------------------

# -----------------------------------------------------------------------------
# TERRAFORM STATE MANAGEMENT RESOURCES
# -----------------------------------------------------------------------------
module "terraform_state_s3" {
  source      = "./modules/s3"
  bucket_name = "scrooge-crm-g9-tfstate-bucket"
}

module "terraform_state_dynamodb" {
  source     = "./modules/dynamodb"
  table_name = "scrooge-crm-tf-locks"
}

# -----------------------------------------------------------------------------
# NETWORKING LAYER
# -----------------------------------------------------------------------------
module "network" {
  source = "./modules/network"

  project_name       = var.project_name
  environment        = var.environment
  vpc_cidr           = var.vpc_cidr
  availability_zones = var.availability_zones
}

# -----------------------------------------------------------------------------
# DATA LAYER
# -----------------------------------------------------------------------------
module "database" {
  source = "./modules/database"

  db_name                 = var.db_name
  environment             = var.environment
  vpc_id                  = module.network.vpc_id
  database_subnet_ids     = module.network.database_subnet_ids
  db_security_group_id    = module.network.db_security_group_id
  redis_security_group_id = module.network.redis_security_group_id
  db_username             = var.db_username
  db_password             = var.db_password
}

# ------------------------------------------------------------------------------
# SHARED SSL/TLS CERTIFICATES
# ------------------------------------------------------------------------------

# Certificate for CloudFront - MUST be in us-east-1
module "acm_cloudfront" {
  source = "./modules/acm"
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
  project_name = var.project_name
  environment  = var.environment
  domain_name  = var.domain_name
}


# -----------------------------------------------------------------------------
# APPLICATION LOAD BALANCER (ALB)
# -----------------------------------------------------------------------------
module "alb" {
  source = "./modules/alb"

  project_name          = var.project_name
  environment           = var.environment
  vpc_id                = module.network.vpc_id
  public_subnet_ids     = module.network.public_subnet_ids
  alb_security_group_id = module.network.alb_security_group_id
}

# -----------------------------------------------------------------------------
# COMPUTE LAYER (ECS)
# -----------------------------------------------------------------------------
# -----------------------------------------------------------------------------

# ECS (Elastic Container Service) CLUSTER
# A logical grouping for your containerized services.
# -----------------------------------------------------------------------------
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
  alb_listener_arn = module.alb.listener_arn
  path_pattern     = each.value.path_pattern 
  alb_listener_rule_priority = 100 + index(keys(var.microservices), each.key)

  # --- Container & Task Info ---
  container_image = each.value.container_image
  container_port  = each.value.container_port
  task_cpu        = each.value.task_cpu
  task_memory     = each.value.task_memory

  # --- Database Connection Info (passed to the container) ---
  # db_endpoint            = module.database.db_cluster_endpoint
  # db_name                = module.database.db_name
  # db_username            = var.db_master_username
  # db_password_secret_arn = module.database.db_password_secret_arn # Using Secrets Manager
}