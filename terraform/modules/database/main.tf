# -----------------------------------------------------------------------------
# DATABASE SUBNET GROUP
# Defines which subnets the RDS and ElastiCache clusters can be placed in.
# -----------------------------------------------------------------------------
resource "aws_db_subnet_group" "main" {
  name       = "${var.db_name}-db-sng-${var.environment}"
  subnet_ids = var.database_subnet_ids
}

# -----------------------------------------------------------------------------
# ELASTICACHE SUBNET GROUP
# Defines which subnets the ElastiCache Redis cluster can be placed in.
# Similar to an RDS subnet group, this is for  in-memory cache cluster.
# -----------------------------------------------------------------------------
resource "aws_elasticache_subnet_group" "redis" {
  name       = "${var.db_name}-redis-sng-${var.environment}"
  subnet_ids = var.database_subnet_ids # Often share the same subnets as RDS
}

# -----------------------------------------------------------------------------
# AWS SECRETS MANAGER
# Creates a secret to securely store and manage the database password.
# -----------------------------------------------------------------------------
resource "aws_secretsmanager_secret" "db_password" {
  name = "${var.project_name}-db-password-${var.environment}"
}

resource "aws_secretsmanager_secret_version" "db_password" {
  secret_id     = aws_secretsmanager_secret.db_password.id
  secret_string = var.db_password
}

# -----------------------------------------------------------------------------
# AURORA POSTGRESQL CLUSTER (MULTI-AZ)
# This resource defines the overall Aurora cluster, managing the shared storage,
# database name, credentials, and the single endpoint for your application to connect to.
# -----------------------------------------------------------------------------
resource "aws_rds_cluster" "main" {
  cluster_identifier      = "${var.db_name}-aurora-cluster-${var.environment}"
  engine                  = "aurora-postgresql"
  engine_version          = "15.5"
  database_name           = "${var.db_name}db"
  master_username         = var.db_username
  master_password         = var.db_password
  db_subnet_group_name    = aws_db_subnet_group.main.name
  vpc_security_group_ids  = [var.db_security_group_id]
  skip_final_snapshot     = true # Should be 'false' in production

  # --- To add ---
  # 1. ACKUPS: For disaster recovery.
  # backup_retention_period = 7
  # final_snapshot_identifier = "${var.db_name}-final-snapshot"
  #
  # 2. DELETION PROTECTION: To prevent accidental deletion in production.
  # deletion_protection = true
}

# -----------------------------------------------------------------------------
# AURORA CLUSTER INSTANCES
# These are the actual database servers (compute and memory) that process queries.
# -----------------------------------------------------------------------------
resource "aws_rds_cluster_instance" "main" {
  count                = 2 # For Multi-AZ High Availability
  identifier           = "${var.db_name}-aurora-instance-${count.index}"
  cluster_identifier   = aws_rds_cluster.main.id
  instance_class       = "db.t3.medium" 
  engine               = aws_rds_cluster.main.engine
  engine_version       = aws_rds_cluster.main.engine_version
  publicly_accessible  = false
}

# -----------------------------------------------------------------------------
# ELASTICACHE REDIS CLUSTER
# This resource creates a managed Redis cluster for in-memory caching,
# which helps improve application performance by reducing database load.
# -----------------------------------------------------------------------------
resource "aws_elasticache_cluster" "redis" {
  cluster_id           = "${var.db_name}-redis-${var.environment}"
  engine               = "redis"
  node_type            = "cache.t3.small" 
  num_cache_nodes      = 1
  parameter_group_name = "default.redis7"
  engine_version       = "7.0"
  port                 = 6379
  subnet_group_name    = aws_elasticache_subnet_group.redis.name
  security_group_ids   = [var.redis_security_group_id]
}

