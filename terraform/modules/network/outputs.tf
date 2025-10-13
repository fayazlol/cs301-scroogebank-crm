output "vpc_id" {
  description = "The ID of the VPC."
  value       = aws_vpc.main.id
}

output "public_subnet_ids" {
  description = "A list of IDs of the public subnets."
  value       = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  description = "A list of IDs of the private subnets."
  value       = aws_subnet.private[*].id
}

output "database_subnet_ids" {
  description = "A list of IDs of the database subnets."
  value       = aws_subnet.database[*].id
}

output "alb_security_group_id" {
  description = "The ID of the security group for the Application Load Balancer."
  value       = aws_security_group.alb.id
}

output "ecs_security_group_id" {
  description = "The ID of the security group for the ECS services."
  value       = aws_security_group.ecs.id
}

output "db_security_group_id" {
  description = "The ID of the security group for the Aurora database."
  value       = aws_security_group.db.id
}

output "redis_security_group_id" {
  description = "The ID of the security group for the Redis (ElastiCache) cluster."
  value       = aws_security_group.redis.id
}

