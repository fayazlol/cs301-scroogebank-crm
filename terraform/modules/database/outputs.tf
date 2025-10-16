output "db_cluster_endpoint" {
  description = "The connection endpoint for the RDS cluster."
  value       = aws_rds_cluster.main.endpoint
}

output "db_name" {
  description = "The name of the database."
  value       = aws_rds_cluster.main.database_name
}

