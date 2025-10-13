output "db_cluster_endpoint" {
  description = "The endpoint for the Aurora cluster."
  value       = aws_rds_cluster.main.endpoint
}

output "db_cluster_name" {
  description = "The name of the database within the cluster."
  value       = aws_rds_cluster.main.database_name
}

output "db_cluster_username" {
  description = "The master username for the database."
  value       = aws_rds_cluster.main.master_username
}

output "redis_primary_endpoint" {
  description = "The endpoint for the Redis primary node."
  value       = aws_elasticache_cluster.redis.cache_nodes[0].address
}

