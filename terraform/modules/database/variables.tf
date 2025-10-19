variable "project_name" {
  description = "The name of the project."
  type        = string
}

variable "environment" {
  description = "The deployment environment."
  type        = string
}

variable "vpc_id" {
  description = "The ID of the VPC to deploy the database into."
  type        = string
}

variable "database_subnet_ids" {
  description = "A list of subnet IDs for the database."
  type        = list(string)
}

variable "db_security_group_id" {
  description = "The ID of the security group for the Aurora database."
  type        = string
}

variable "redis_security_group_id" {
  description = "The ID of the security group for the Redis cluster."
  type        = string
}

variable "db_username" {
  description = "The master username for the RDS database."
  type        = string
}

variable "db_password" {
  description = "The master password for the RDS database."
  type        = string
  sensitive   = true
}

variable "db_name"{
  description = "The name given to the database."
  type        = string
}