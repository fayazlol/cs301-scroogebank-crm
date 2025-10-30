# # -----------------------------------------------------------------------------
# # DATABASE SUBNET GROUP
# # Defines which subnets the RDS and ElastiCache clusters can be placed in.
# # -----------------------------------------------------------------------------
# resource "aws_db_subnet_group" "main" {
#   name       = "${var.project_name}-${var.service_name}-db-sng-${var.environment}"
#   subnet_ids = var.database_subnet_ids
# }

# # -----------------------------------------------------------------------------
# # ELASTICACHE SUBNET GROUP (conditional)
# # Defines which subnets the ElastiCache Redis cluster can be placed in.
# # Only created if Redis is enabled for this service.
# # -----------------------------------------------------------------------------
# resource "aws_elasticache_subnet_group" "redis" {
#   count      = var.enable_redis ? 1 : 0
#   name       = "${var.project_name}-${var.service_name}-redis-sng-${var.environment}"
#   subnet_ids = var.database_subnet_ids # Often share the same subnets as RDS
# }

# # -----------------------------------------------------------------------------
# # AWS SECRETS MANAGER
# # All database services share the same password secret
# # The secret is stored as JSON with multiple fields (username, password, host, etc.)
# # -----------------------------------------------------------------------------
# data "aws_secretsmanager_secret" "db_password" {
#   name = "${var.project_name}dbpassword-${var.environment}"
# }

# data "aws_secretsmanager_secret_version" "db_password" {
#   secret_id = data.aws_secretsmanager_secret.db_password.id
# }

# locals {
#   db_secret = jsondecode(data.aws_secretsmanager_secret_version.db_password.secret_string)
# }

# # -----------------------------------------------------------------------------
# # AURORA POSTGRESQL CLUSTER (MULTI-AZ)
# # This resource defines the overall Aurora cluster, managing the shared storage,
# # database name, credentials, and the single endpoint for your application to connect to.
# # -----------------------------------------------------------------------------
# resource "aws_rds_cluster" "main" {
#   cluster_identifier      = "${var.project_name}-${var.service_name}-aurora-cluster-${var.environment}"
#   engine                  = "aurora-postgresql"
#   engine_version          = "15.5"
#   database_name           = "${var.db_name}db"
#   master_username         = var.db_username
#   master_password         = local.db_secret.password 
#   db_subnet_group_name    = aws_db_subnet_group.main.name
#   vpc_security_group_ids  = [var.db_security_group_id]
#   skip_final_snapshot     = true
#   deletion_protection     = true
#   enable_http_endpoint    = false

#   # lifecycle {
#   #   prevent_destroy = true
#   # }

#   tags = {
#     Name        = "${var.project_name}-${var.service_name}-aurora-cluster-${var.environment}"
#     Service     = var.service_name
#     Environment = var.environment
#   }
# }

# # -----------------------------------------------------------------------------
# # AURORA CLUSTER INSTANCES
# # These are the actual database servers (compute and memory) that process queries.
# # Primary instance + optional read replica based on enable_read_replica flag
# # -----------------------------------------------------------------------------
# resource "aws_rds_cluster_instance" "primary" {
#   identifier           = "${var.project_name}-${var.service_name}-aurora-primary-${var.environment}"
#   cluster_identifier   = aws_rds_cluster.main.id
#   instance_class       = "db.t3.medium" 
#   engine               = aws_rds_cluster.main.engine
#   engine_version       = aws_rds_cluster.main.engine_version
#   publicly_accessible  = false

#   tags = {
#     Name        = "${var.project_name}-${var.service_name}-aurora-primary-${var.environment}"
#     Service     = var.service_name
#     Environment = var.environment
#     Role        = "primary"
#   }
# }

# # Read replica (conditional)
# resource "aws_rds_cluster_instance" "replica" {
#   count                = var.enable_read_replica ? 1 : 0
#   identifier           = "${var.project_name}-${var.service_name}-aurora-replica-${var.environment}"
#   cluster_identifier   = aws_rds_cluster.main.id
#   instance_class       = "db.t3.medium" 
#   engine               = aws_rds_cluster.main.engine
#   engine_version       = aws_rds_cluster.main.engine_version
#   publicly_accessible  = false

#   tags = {
#     Name        = "${var.project_name}-${var.service_name}-aurora-replica-${var.environment}"
#     Service     = var.service_name
#     Environment = var.environment
#     Role        = "replica"
#   }
# }

# # -----------------------------------------------------------------------------
# # ELASTICACHE REDIS CLUSTER (conditional)
# # This resource creates a managed Redis cluster for in-memory caching,
# # which helps improve application performance by reducing database load.
# # Only created if Redis is enabled for this service.
# # -----------------------------------------------------------------------------
# resource "aws_elasticache_cluster" "redis" {
#   count                = var.enable_redis ? 1 : 0
#   cluster_id           = "${var.project_name}-${var.service_name}-redis-${var.environment}"
#   engine               = "redis"
#   node_type            = "cache.t2.micro" 
#   num_cache_nodes      = 1
#   parameter_group_name = "default.redis7"
#   engine_version       = "7.0"
#   port                 = 6379
#   subnet_group_name    = aws_elasticache_subnet_group.redis[0].name
#   security_group_ids   = [var.redis_security_group_id]

#   tags = {
#     Name        = "${var.project_name}-${var.service_name}-redis-${var.environment}"
#     Service     = var.service_name
#     Environment = var.environment
#   }
# }

