# -----------------------------------------------------------------------------
# APPLICATION LOAD BALANCER
# The main entry point for traffic into our application layer.
# -----------------------------------------------------------------------------
resource "aws_lb" "main" {
  name                       = "${var.project_name}-alb-${var.environment}"
  internal                   = false
  load_balancer_type         = "application"
  security_groups            = [var.alb_security_group_id]
  subnets                    = var.public_subnet_ids
  drop_invalid_header_fields = true
}

# -----------------------------------------------------------------------------
# TARGET GROUP
# A group of targets (our ECS containers) that the ALB will route traffic to.
# -----------------------------------------------------------------------------
resource "aws_lb_target_group" "main" {
  name        = "${var.project_name}-tg-${var.environment}"
  port        = 80
  protocol    = "HTTP"
  vpc_id      = var.vpc_id
  target_type = "ip"

  health_check {
    enabled             = true
    healthy_threshold   = 2
    unhealthy_threshold = 3
    timeout             = 5
    interval            = 30
    path                = "/health"
    matcher             = "200"
    port                = "traffic-port"
    protocol            = "HTTP"
  }
}

# -----------------------------------------------------------------------------
# LAMBDA TARGET GROUPS (Dynamic)
# Routes API requests to Lambda functions based on path patterns
# -----------------------------------------------------------------------------
resource "aws_lb_target_group" "lambda" {
  for_each    = var.lambda_integrations
  name        = "${each.key}-tg-${var.environment}"
  target_type = "lambda"

  tags = {
    Name        = "${each.key}-tg-${var.environment}"
    Environment = var.environment
    Lambda      = each.key
  }
}

resource "aws_lb_target_group_attachment" "lambda" {
  for_each         = var.lambda_integrations
  target_group_arn = aws_lb_target_group.lambda[each.key].arn
  target_id        = each.value.lambda_arn
  depends_on       = [aws_lambda_permission.alb_invoke_lambda]
}

resource "aws_lambda_permission" "alb_invoke_lambda" {
  for_each      = var.lambda_integrations
  statement_id  = "AllowExecutionFromALB-${each.key}"
  action        = "lambda:InvokeFunction"
  function_name = each.value.lambda_function_name
  principal     = "elasticloadbalancing.amazonaws.com"
  source_arn    = aws_lb_target_group.lambda[each.key].arn
}

# -----------------------------------------------------------------------------
# LISTENERS
# Define rules for how the ALB handles incoming requests.
# -----------------------------------------------------------------------------
resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = 80
  protocol          = "HTTP"

  # Redirect all HTTP traffic to HTTPS for security
  default_action {
    type = "redirect"
    redirect {
      port        = "443"
      protocol    = "HTTPS"
      status_code = "HTTP_301"
    }
  }
}

resource "aws_lb_listener" "https" {
  count = var.acm_certificate_arn != "" ? 1 : 0

  load_balancer_arn = aws_lb.main.arn
  port              = 443
  protocol          = "HTTPS"

  certificate_arn = var.acm_certificate_arn

  # Default action: Authenticate with Cognito first, then forward
  default_action {
    type  = "authenticate-cognito"
    order = 1

    authenticate_cognito {
      user_pool_arn              = var.default_cognito_auth.user_pool_arn
      user_pool_client_id        = var.default_cognito_auth.user_pool_client_id
      user_pool_domain           = var.default_cognito_auth.user_pool_domain
      on_unauthenticated_request = var.default_cognito_auth.on_unauthenticated_request
      scope                      = var.default_cognito_auth.scope
      session_cookie_name        = var.default_cognito_auth.session_cookie_name
      session_timeout            = var.default_cognito_auth.session_timeout
    }
  }

  default_action {
    type             = "forward"
    order            = 2
    target_group_arn = aws_lb_target_group.main.arn
  }
}

# -----------------------------------------------------------------------------
# LISTENER RULES (Path-based routing)
# Route specific paths to Lambda functions dynamically with optional Cognito auth
# -----------------------------------------------------------------------------
resource "aws_lb_listener_rule" "lambda_api" {
  for_each     = var.acm_certificate_arn != "" ? var.lambda_integrations : {}
  listener_arn = aws_lb_listener.https[0].arn
  priority     = each.value.priority

  # If Cognito auth is configured, add authenticate-cognito action first
  dynamic "action" {
    for_each = each.value.cognito_auth != null ? [1] : []
    content {
      type  = "authenticate-cognito"
      order = 1

      authenticate_cognito {
        user_pool_arn              = each.value.cognito_auth.user_pool_arn
        user_pool_client_id        = each.value.cognito_auth.user_pool_client_id
        user_pool_domain           = each.value.cognito_auth.user_pool_domain
        on_unauthenticated_request = each.value.cognito_auth.on_unauthenticated_request
        scope                      = each.value.cognito_auth.scope
        session_cookie_name        = each.value.cognito_auth.session_cookie_name
        session_timeout            = each.value.cognito_auth.session_timeout
      }
    }
  }

  # Forward action (always present, order 2 if auth exists, order 1 if no auth)
  action {
    type             = "forward"
    order            = each.value.cognito_auth != null ? 2 : 1
    target_group_arn = aws_lb_target_group.lambda[each.key].arn
  }

  condition {
    path_pattern {
      values = each.value.path_patterns
    }
  }

  tags = {
    Name        = "${var.project_name}-${each.key}-rule-${var.environment}"
    Environment = var.environment
    Lambda      = each.key
  }
}
