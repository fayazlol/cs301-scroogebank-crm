# -----------------------------------------------------------------------------
# COGNITO USER POOL
# Central directory for user authentication and management
# -----------------------------------------------------------------------------
resource "aws_cognito_user_pool" "main" {
  name = "${var.project_name}-user-pool-${var.environment}"

  # --- User Attributes ---
  alias_attributes         = ["email", "preferred_username"]
  auto_verified_attributes = ["email"]

  # --- Password Policy ---
  password_policy {
    minimum_length                   = 8
    require_lowercase                = true
    require_uppercase                = true
    require_numbers                  = true
    require_symbols                  = true
    temporary_password_validity_days = 7
  }

  # --- Account Recovery ---
  account_recovery_setting {
    recovery_mechanism {
      name     = "verified_email"
      priority = 1
    }
  }

  # --- User Schema ---
  schema {
    name                = "email"
    attribute_data_type = "String"
    required            = true
    mutable             = true

    string_attribute_constraints {
      min_length = 1
      max_length = 256
    }
  }

  schema {
    name                = "family_name"
    attribute_data_type = "String"
    required            = true
    mutable             = true

    string_attribute_constraints {
      min_length = 1
      max_length = 256
    }
  }

  schema {
    name                = "given_name"
    attribute_data_type = "String"
    required            = true
    mutable             = true

    string_attribute_constraints {
      min_length = 1
      max_length = 256
    }
  }

  schema {
    name                = "preferred_username"
    attribute_data_type = "String"
    required            = false
    mutable             = true

    string_attribute_constraints {
      min_length = 1
      max_length = 128
    }
  }

  # --- MFA Configuration ---
  mfa_configuration = "OPTIONAL"

  software_token_mfa_configuration {
    enabled = true
  }

  # --- Email Configuration ---
  email_configuration {
    email_sending_account = "COGNITO_DEFAULT"
  }

  # lifecycle {
  #   prevent_destroy = true
  # }

  # --- User Pool Tags ---
  tags = {
    Name        = "${var.project_name}-user-pool-${var.environment}"
    Environment = var.environment
    Project     = var.project_name
  }
}

# -----------------------------------------------------------------------------
# COGNITO USER POOL DOMAIN
# Custom domain for the hosted UI
# -----------------------------------------------------------------------------
resource "aws_cognito_user_pool_domain" "main" {
  domain       = "${var.project_name}-${var.environment}-auth"
  user_pool_id = aws_cognito_user_pool.main.id
}

# -----------------------------------------------------------------------------
# COGNITO USER POOL CLIENT (Frontend Web App)
# Application client for the React frontend
# -----------------------------------------------------------------------------
resource "aws_cognito_user_pool_client" "frontend" {
  name         = "${var.project_name}-frontend-client-${var.environment}"
  user_pool_id = aws_cognito_user_pool.main.id

  # --- OAuth Configuration ---
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code", "implicit"]
  allowed_oauth_scopes = [
    "email",
    "openid",
    "profile",
    "aws.cognito.signin.user.admin",
    "${var.project_name}-api/read",
    "${var.project_name}-api/write",
    "${var.project_name}-api/admin"
  ]

  # --- Callback URLs ---
  callback_urls = var.frontend_callback_urls
  logout_urls   = var.frontend_logout_urls

  # --- Token Configuration ---
  id_token_validity      = 60  # minutes
  access_token_validity  = 60  # minutes
  refresh_token_validity = 30  # days

  token_validity_units {
    id_token      = "minutes"
    access_token  = "minutes"
    refresh_token = "days"
  }

  # --- Enable token revocation ---
  enable_token_revocation = true

  # --- Prevent user existence errors ---
  prevent_user_existence_errors = "ENABLED"

  # --- Supported Identity Providers ---
  supported_identity_providers = ["COGNITO"]

  # --- Explicit Auth Flows ---
  explicit_auth_flows = [
    "ALLOW_REFRESH_TOKEN_AUTH",
    "ALLOW_USER_SRP_AUTH",
    "ALLOW_USER_PASSWORD_AUTH"
  ]

  # --- Read/Write Attributes ---
  read_attributes = [
    "email",
    "email_verified",
    "family_name", 
    "given_name",
    "preferred_username"
  ]

  write_attributes = [
    "email",
    "family_name",
    "given_name", 
    "preferred_username"
  ]

  depends_on = [aws_cognito_resource_server.api]
}

# -----------------------------------------------------------------------------
# COGNITO USER POOL CLIENT (Backend API Validation)
# Configuration for backend services to validate JWT tokens from frontend
# -----------------------------------------------------------------------------
resource "aws_cognito_user_pool_client" "backend_api" {
  name         = "${var.project_name}-backend-api-client-${var.environment}"
  user_pool_id = aws_cognito_user_pool.main.id

  # --- Simple client for JWT validation  ---
  generate_secret = false
  
  # --- Token Configuration ---
  access_token_validity = 60  # minutes
  id_token_validity     = 60  # minutes

  token_validity_units {
    access_token = "minutes"
    id_token     = "minutes"
  }

  # --- Basic auth flows (backend validates tokens, doesn't generate them) ---
  explicit_auth_flows = [
    "ALLOW_USER_SRP_AUTH",
    "ALLOW_REFRESH_TOKEN_AUTH"
  ]

  # --- Read attributes that backend needs ---
  read_attributes = [
    "email",
    "family_name",
    "given_name", 
    "preferred_username"
  ]

  # lifecycle {
  #   prevent_destroy = true
  # }
}

# -----------------------------------------------------------------------------
# COGNITO IDENTITY POOL
# Provides AWS credentials for authenticated and unauthenticated users
# -----------------------------------------------------------------------------
resource "aws_cognito_identity_pool" "main" {
  identity_pool_name               = "${var.project_name}_identity_pool_${var.environment}"
  allow_unauthenticated_identities = false
  allow_classic_flow               = false

  cognito_identity_providers {
    client_id               = aws_cognito_user_pool_client.frontend.id
    provider_name           = aws_cognito_user_pool.main.endpoint
    server_side_token_check = false
  }

  tags = {
    Name        = "${var.project_name}-identity-pool-${var.environment}"
    Environment = var.environment
    Project     = var.project_name
  }
}

# -----------------------------------------------------------------------------
# COGNITO USER GROUPS
# Pre-defined groups for role-based access control
# -----------------------------------------------------------------------------
resource "aws_cognito_user_group" "admin" {
  name         = "Admin"
  user_pool_id = aws_cognito_user_pool.main.id
  description  = "Administrator group with full access"
  precedence   = 1
  role_arn     = aws_iam_role.cognito_admin_group.arn
}

resource "aws_cognito_user_group" "agent" {
  name         = "Agent"
  user_pool_id = aws_cognito_user_pool.main.id
  description  = "Agent group with limited access"
  precedence   = 2
  role_arn     = aws_iam_role.cognito_agent_group.arn
}

# -----------------------------------------------------------------------------
# COGNITO RESOURCE SERVERS (for API authorization)
# -----------------------------------------------------------------------------
resource "aws_cognito_resource_server" "api" {
  identifier   = "${var.project_name}-api"
  name         = "${var.project_name}-api-${var.environment}"
  user_pool_id = aws_cognito_user_pool.main.id

  scope {
    scope_name        = "read"
    scope_description = "Read access to API"
  }

  scope {
    scope_name        = "write"
    scope_description = "Write access to API"
  }

  scope {
    scope_name        = "admin"
    scope_description = "Admin access to API"
  }
}
