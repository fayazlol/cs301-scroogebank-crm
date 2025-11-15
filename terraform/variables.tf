variable "aws_region" {
  description = "The AWS region to deploy resources in."
  type        = string
}

variable "project_name" {
  description = "The name of the project."
  type        = string
}

variable "db_name" {
  description = "The name of the db."
  type        = string
}

variable "vpc_cidr" {
  description = "The CIDR block for the VPC."
  type        = string
}

variable "availability_zones" {
  description = "A list of availability zones to deploy into."
  type        = list(string)
}

variable "environment" {
  description = "The deployment environment (e.g., dev, staging, prod)."
  type        = string
}

# --- Database Variables ---
variable "db_username" {
  description = "The master username for the RDS Aurora database."
  type        = string
}

variable "db_password" {
  description = "The master password for the RDS Aurora database. "
  type        = string
  sensitive   = true
}

# Database configuration for each microservice
variable "databases" {
  description = "Map of databases to create, one per microservice"
  type = map(object({
    db_name             = string
    enable_redis        = bool
    enable_read_replica = bool
  }))
  default = {
    user = {
      db_name             = "userservice"
      enable_redis        = true
      enable_read_replica = true
    }
    client = {
      db_name             = "clientservice"
      enable_redis        = true
      enable_read_replica = true
    }
    transaction = {
      db_name             = "transactionservice"
      enable_redis        = false
      enable_read_replica = true
    }
  }
}

variable "domain_name" {
  description = "The custom domain name for the application (e.g., crm.yourdomain.com)."
  type        = string
}

# --- Cognito Variables ---
variable "cognito_callback_urls" {
  description = "List of allowed callback URLs for Cognito authentication"
  type        = list(string)
  default     = []
}

variable "cognito_logout_urls" {
  description = "List of allowed logout URLs for Cognito authentication"
  type        = list(string)
  default     = []
}

variable "flask_secret_key" {
  description = "Secret key for Flask session encryption in user-auth Lambda. Must be a secure random string."
  type        = string
  sensitive   = true
}

variable "root_admin_id" {
  description = "Cognito sub (User ID) of the Root Admin user. This is the immutable identifier for the RootAdmin account."
  type        = string
  sensitive   = true
}

# SFTP Lambda configuration
variable "sftp_secret_name" {
  description = "Name of the Secrets Manager secret that contains SFTP credentials (optional)."
  type        = string
  default     = ""
}

variable "sftp_path" {
  description = "Remote path on the SFTP server where transaction files are stored"
  type        = string
}

# --- ECS / Compute Variables ---
variable "task_cpu" {
  description = "The amount of CPU (in CPU units) to allocate to the ECS task."
  type        = number
}

variable "task_memory" {
  description = "The amount of memory (in MiB) to allocate to the ECS task."
  type        = number
}

# ------------------------------------------------------------------------------
# MICROSERVICES DEFINITION MAP
# This map defines all the microservices to be deployed. Terraform will
# loop over this map to create the necessary resources for each service.
# ------------------------------------------------------------------------------
variable "microservices" {
  description = "A map of microservices to deploy, with their specific configurations."
  type = map(object({
    path_pattern    = any # Can be string or list(string)
    container_port  = number
    container_image = string
    task_cpu        = string
    task_memory     = string
    priority        = number
  }))
  default = {
    "client" = {
      path_pattern    = ["/api/clients", "/api/clients/*"]
      container_port  = 8080
      container_image = "148484133023.dkr.ecr.ap-southeast-1.amazonaws.com/scrooge-crm-app-dev/client-app:latest"
      task_cpu        = "256"
      task_memory     = "512"
      priority        = 87
    },
    "account" = {
      path_pattern    = ["/api/accounts", "/api/accounts/*"]
      container_port  = 8081
      container_image = "148484133023.dkr.ecr.ap-southeast-1.amazonaws.com/scrooge-crm-app-dev/account-app:latest"
      task_cpu        = "256"
      task_memory     = "512"
      priority        = 88
    }
  }
}