variable "project_name" {
  description = "Name of the project"
  type        = string
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
}

variable "vpc_id" {
  description = "ID of the VPC"
  type        = string
}

variable "private_subnet_ids" {
  description = "List of private subnet IDs"
  type        = list(string)
}

variable "key_pair_name" {
  description = "Name of the EC2 key pair for SSH access"
  type        = string
  default     = ""
}

variable "instance_type" {
  description = "EC2 instance type for SFTP server"
  type        = string
  default     = "t3.micro"
}

variable "allowed_cidr_blocks" {
  description = "CIDR blocks allowed to access SFTP server"
  type        = list(string)
  default     = ["10.0.0.0/16"] # VPC CIDR by default
}

variable "sftp_port" {
  description = "Port for SFTP access"
  type        = number
  default     = 22
}