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
# LAMBDA TARGET GROUPS (Dynamic)
# Routes API requests to Lambda functions based on path patterns
# -----------------------------------------------------------------------------
resource "aws_lb_target_group" "lambda" {
  for_each    = var.lambda_integrations
  name        = "${each.key}-tg-${var.environment}"
  target_type = "lambda"
  
  lambda_multi_value_headers_enabled = true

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
# Route specific paths to Lambda functions dynamically
# -----------------------------------------------------------------------------
resource "aws_lb_listener_rule" "lambda_api" {
  for_each     = var.acm_certificate_arn != "" ? var.lambda_integrations : {}
  listener_arn = aws_lb_listener.https[0].arn
  priority     = each.value.priority

  action {
    type             = "forward"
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
