# -----------------------------------------------------------------------------
# ROUTE 53 HOSTED ZONE
# DNS management for your domain
# -----------------------------------------------------------------------------
resource "aws_route53_zone" "main" {
  name = var.domain_name

  tags = {
    Name        = "${var.project_name}-hosted-zone-${var.environment}"
    Environment = var.environment
    Project     = var.project_name
  }
}

# -----------------------------------------------------------------------------
# CLOUDFRONT ALIAS RECORD
# Points your domain to CloudFront distribution
# -----------------------------------------------------------------------------
resource "aws_route53_record" "cloudfront" {
  zone_id = aws_route53_zone.main.zone_id
  name    = var.domain_name
  type    = "A"

  alias {
    name                   = var.cloudfront_domain_name
    zone_id                = var.cloudfront_hosted_zone_id
    evaluate_target_health = false
  }
}

# -----------------------------------------------------------------------------
# ALB ALIAS RECORD (for direct API access)
# -----------------------------------------------------------------------------
resource "aws_route53_record" "alb" {
  count   = var.create_alb_record ? 1 : 0
  zone_id = aws_route53_zone.main.zone_id
  name    = "api.${var.domain_name}"
  type    = "A"

  alias {
    name                   = var.alb_dns_name
    zone_id                = var.alb_zone_id
    evaluate_target_health = true
  }
}

# -----------------------------------------------------------------------------
# ACM VALIDATION RECORDS
# DNS records to validate ACM certificates
# -----------------------------------------------------------------------------
resource "aws_route53_record" "cert_validation" {
  for_each = {
    for dvo in var.acm_domain_validation_options : dvo.domain_name => {
      name   = dvo.resource_record_name
      record = dvo.resource_record_value
      type   = dvo.resource_record_type
    }
  }

  allow_overwrite = true
  name            = each.value.name
  records         = [each.value.record]
  ttl             = 60
  type            = each.value.type
  zone_id         = aws_route53_zone.main.zone_id
}

# -----------------------------------------------------------------------------
# HEALTH CHECK FOR ALB
# Monitors ALB health
# -----------------------------------------------------------------------------
resource "aws_route53_health_check" "alb" {
  count             = var.create_alb_record ? 1 : 0
  fqdn              = var.alb_dns_name
  port              = 80
  type              = "HTTP"
  resource_path     = "/health"
  failure_threshold = 3
  request_interval  = 30

  tags = {
    Name        = "${var.project_name}-alb-health-check-${var.environment}"
    Environment = var.environment
  }
}
