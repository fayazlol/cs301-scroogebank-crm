# -----------------------------------------------------------------------------
# APPLICATION LOAD BALANCER
# The main entry point for traffic into our application layer.
# -----------------------------------------------------------------------------
resource "aws_lb" "main" {
  name               = "${var.project_name}-alb-${var.environment}"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [var.alb_security_group_id]
  subnets            = var.public_subnet_ids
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
# LAMBDA TARGET GROUP (for User Management)
# Routes /api/users/* requests to the user Lambda function
# -----------------------------------------------------------------------------
resource "aws_lb_target_group" "user_lambda" {
  count       = var.user_lambda_arn != "" ? 1 : 0
  name        = "${var.project_name}-user-lambda-tg-${var.environment}"
  target_type = "lambda"

}

resource "aws_lb_target_group_attachment" "user_lambda" {
  count            = var.user_lambda_arn != "" ? 1 : 0
  target_group_arn = aws_lb_target_group.user_lambda[0].arn
  target_id        = var.user_lambda_arn
  depends_on       = [aws_lambda_permission.alb_invoke_user_lambda]
}

resource "aws_lambda_permission" "alb_invoke_user_lambda" {
  count         = var.user_lambda_arn != "" ? 1 : 0
  statement_id  = "AllowExecutionFromALB"
  action        = "lambda:InvokeFunction"
  function_name = var.user_lambda_function_name
  principal     = "elasticloadbalancing.amazonaws.com"
  source_arn    = aws_lb_target_group.user_lambda[0].arn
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
    type = "fixed-response"
    fixed_response {
      content_type = "text/plain"
      message_body = "Not Found"
      status_code  = "404"
    }
  }
}

resource "aws_lb_listener" "https" {
  count = var.acm_certificate_arn != "" ? 1 : 0
  
  load_balancer_arn = aws_lb.main.arn
  port              = 443
  protocol          = "HTTPS"

  certificate_arn   = var.acm_certificate_arn

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.main.arn
  }
}

# -----------------------------------------------------------------------------
# LISTENER RULES (Path-based routing)
# Route specific paths to different target groups
# -----------------------------------------------------------------------------
resource "aws_lb_listener_rule" "user_api" {
  count        = var.user_lambda_arn != "" && var.acm_certificate_arn != "" ? 1 : 0
  listener_arn = aws_lb_listener.https[0].arn
  priority     = 100

  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.user_lambda[0].arn
  }

  condition {
    path_pattern {
      values = ["/api/users", "/api/users/*"]
    }
  }
}
