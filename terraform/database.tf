# ------------------------------------------------------------------------------
# DATA & CACHING LAYER
# Three separate databases for each microservice
# ------------------------------------------------------------------------------

# User Service Database (with Redis cache)
# module "user_database" {
#   source                  = "./modules/database"
#   project_name            = var.project_name
#   environment             = var.environment
#   database_subnet_ids     = module.network.database_subnet_ids
#   db_security_group_id    = module.network.db_security_group_id
#   redis_security_group_id = module.network.redis_security_group_id
#   vpc_id                  = module.network.vpc_id
  
#   service_name            = "user"
#   db_name                 = "userservice"
#   db_username             = var.db_username
#   db_password             = var.db_password
#   enable_redis            = true
#   enable_read_replica     = true
# }

# # Client Service Database (with Redis cache)
# module "client_database" {
#   source                  = "./modules/database"
#   project_name            = var.project_name
#   environment             = var.environment
#   database_subnet_ids     = module.network.database_subnet_ids
#   db_security_group_id    = module.network.db_security_group_id
#   redis_security_group_id = module.network.redis_security_group_id
#   vpc_id                  = module.network.vpc_id
  
#   service_name            = "client"
#   db_name                 = "clientservice"
#   db_username             = var.db_username
#   db_password             = var.db_password
#   enable_redis            = true
#   enable_read_replica     = true
# }

# Transaction Service Database (read replica only, no cache)
module "transaction_database" {
  source                  = "./modules/database"
  project_name            = var.project_name
  environment             = var.environment
  database_subnet_ids     = module.network.database_subnet_ids
  db_security_group_id    = module.network.db_security_group_id
  redis_security_group_id = module.network.redis_security_group_id
  vpc_id                  = module.network.vpc_id
  
  service_name            = "transaction"
  db_name                 = "transactionservice"
  db_username             = var.db_username
  db_password             = var.db_password
  enable_redis            = false  # No ElastiCache for transaction service
  enable_read_replica     = true
}