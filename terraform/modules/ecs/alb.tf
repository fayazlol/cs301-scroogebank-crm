# -----------------------------------------------------------------------------
# ALB TARGET GROUP
# A dedicated target group for this microservice. The ALB will forward
# requests to the containers registered in this group.
# -----------------------------------------------------------------------------
resource "aws_lb_target_group" "main" {
  name        = "${var.project_name}-tg-${var.environment}"
  port        = var.container_port
  protocol    = "HTTP"
  vpc_id      = var.vpc_id
  target_type = "ip"

  health_check {
    path = "/health" 
  }
}

# -----------------------------------------------------------------------------
# ALB LISTENER RULE
# This rule tells the ALB: "If the URL path matches /service/*, send the
# traffic to this microservice's target group."
# -----------------------------------------------------------------------------
resource "aws_lb_listener_rule" "main" {
  listener_arn = var.alb_listener_arn
  priority     = var.alb_listener_rule_priority 

  # If Cognito auth is configured, add authenticate-cognito action first
  dynamic "action" {
    for_each = var.cognito_auth != null ? [1] : []
    content {
      type  = "authenticate-cognito"
      order = 1

      authenticate_cognito {
        user_pool_arn              = var.cognito_auth.user_pool_arn
        user_pool_client_id        = var.cognito_auth.user_pool_client_id
        user_pool_domain           = var.cognito_auth.user_pool_domain
        on_unauthenticated_request = var.cognito_auth.on_unauthenticated_request
        scope                      = var.cognito_auth.scope
        session_cookie_name        = var.cognito_auth.session_cookie_name
        session_timeout            = var.cognito_auth.session_timeout
      }
    }
  }

  # Forward action (always present, order 2 if auth exists, order 1 if no auth)
  action {
    type             = "forward"
    order            = var.cognito_auth != null ? 2 : 1
    target_group_arn = aws_lb_target_group.main.arn
  }

  condition {
    path_pattern {
      values = try(tolist(var.path_pattern), [var.path_pattern])
    }
  }
}