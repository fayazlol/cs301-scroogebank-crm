variable "db_name" {}
variable "environment" {}
variable "vpc_id" {
  description = "The ID of the VPC where the database resources will be created."
  type        = string
}
variable "database_subnet_ids" { type = list(string) }
variable "db_security_group_id" { type = string }
variable "redis_security_group_id" { type = string }

variable "db_username" {
  description = "The master username for the database."
  type        = string
  default     = "postgres"
}

variable "db_password" {
  description = "Password for the master database user."
  type        = string
  sensitive   = true
} 

