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
    path = "/health" 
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

# resource "aws_lb_listener" "https" {
#   load_balancer_arn = aws_lb.main.arn
#   port              = 443
#   protocol          = "HTTPS"

#   #to add---
#   #Need to add ceritication in Cert manager and provide the arn here for https
#   # certificate_arn   = var.acm_certificate_arn

#   # Return fixed response for now
#   default_action {
#     type             = "forward"
#     target_group_arn = aws_lb_target_group.main.arn
#   }
# }
