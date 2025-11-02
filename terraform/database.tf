# ------------------------------------------------------------------------------
# DATA & CACHING LAYER
# Loop-based database instantiation for each microservice
# Using for_each to eliminate code duplication and make adding services trivial
# ------------------------------------------------------------------------------

module "databases" {
  source   = "./modules/database"
  for_each = var.databases

  # Shared configuration
  project_name            = var.project_name
  environment             = var.environment
  database_subnet_ids     = module.network.database_subnet_ids
  db_security_group_id    = module.network.db_security_group_id
  redis_security_group_id = module.network.redis_security_group_id
  vpc_id                  = module.network.vpc_id
  db_username             = var.db_username
  db_password             = var.db_password

  # Service-specific configuration from map
  service_name        = each.key
  db_name             = each.value.db_name
  enable_redis        = each.value.enable_redis
  enable_read_replica = each.value.enable_read_replica
}