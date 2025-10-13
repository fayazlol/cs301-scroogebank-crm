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

  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.main.arn
  }

  condition {
    path_pattern {
      values = [var.path_pattern]
    }
  }
}