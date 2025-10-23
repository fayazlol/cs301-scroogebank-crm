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
    type = "authenticate-cognito"
    
    authenticate_cognito {
      user_pool_arn       = var.cognito_user_pool_arn
      user_pool_client_id = var.cognito_user_pool_client_id
      user_pool_domain    = var.cognito_user_pool_domain
      
      # Session configuration
      session_cookie_name = "AWSELBAuthSessionCookie"
      session_timeout     = 604800  # 7 days in seconds
      
      # Authentication behavior
      on_unauthenticated_request = "authenticate"
      
      # OAuth scopes
      scope = "openid"
    }
  }

  # Forward action after successful authentication
  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.main.arn
  }
}
