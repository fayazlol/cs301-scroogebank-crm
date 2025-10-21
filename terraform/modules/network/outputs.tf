output "vpc_id" {
  description = "The ID of the VPC."
  value       = aws_vpc.main.id
}

output "vpc_cidr" {
  description = "The CIDR block of the VPC."
  value       = aws_vpc.main.cidr_block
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

output "internet_gateway_id" {
  description = "The ID of the Internet Gateway."
  value       = aws_internet_gateway.main.id
}

output "nat_gateway_ids" {
  description = "A list of IDs of the NAT Gateways."
  value       = aws_nat_gateway.main[*].id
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

output "lambda_security_group_id" {
  description = "The ID of the security group for Lambda functions."
  value       = aws_security_group.lambda.id
}

