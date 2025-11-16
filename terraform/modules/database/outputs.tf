output "db_cluster_arn" {
  description = "The ARN of the RDS cluster."
  value       = aws_rds_cluster.main.arn
}

output "db_cluster_id" {
  description = "The ID of the RDS cluster."
  value       = aws_rds_cluster.main.id
}

output "db_cluster_endpoint" {
  description = "The connection endpoint for the RDS cluster."
  value       = aws_rds_cluster.main.endpoint
}

output "db_cluster_reader_endpoint" {
  description = "The reader endpoint for the RDS cluster (for read-only queries)."
  value       = aws_rds_cluster.main.reader_endpoint
}

output "db_name" {
  description = "The name of the database."
  value       = aws_rds_cluster.main.database_name
}

output "db_port" {
  description = "The port the database is listening on."
  value       = aws_rds_cluster.main.port
}

output "db_password_secret_arn" {
  description = "The ARN of the Secrets Manager secret containing the database password."
  value       = data.aws_secretsmanager_secret.db_password.arn
}

output "redis_endpoint" {
  description = "The primary endpoint for the ElastiCache Redis replication group."
  value       = var.enable_redis ? aws_elasticache_replication_group.redis[0].primary_endpoint_address : null
}

output "redis_port" {
  description = "The port the Redis replication group is listening on."
  value       = var.enable_redis ? aws_elasticache_replication_group.redis[0].port : null
}

