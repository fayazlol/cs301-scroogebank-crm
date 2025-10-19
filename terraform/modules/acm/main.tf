terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

resource "aws_acm_certificate" "main" {
  domain_name       = var.domain_name
  validation_method = "DNS"

  tags = {
    Name        = "${var.project_name}-cert-${var.environment}"
    Project     = var.project_name
    Environment = var.environment
  }

  lifecycle {
    create_before_destroy = true
  }
}

# Certificate validation waits for DNS records to be created
resource "aws_acm_certificate_validation" "main" {
  count = length(var.validation_record_fqdns) > 0 ? 1 : 0
  
  certificate_arn         = aws_acm_certificate.main.arn
  validation_record_fqdns = var.validation_record_fqdns

  timeouts {
    create = "10m"
  }
}
