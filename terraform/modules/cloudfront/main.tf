resource "aws_cloudfront_distribution" "main" {
  enabled             = true
  is_ipv6_enabled     = true
  comment             = "${var.project_name} Distribution"
  default_root_object = "index.html"

  # --- S3 Origin (for the frontend website) ---
  origin {
    domain_name = var.s3_bucket_regional_domain_name
    origin_id   = "S3-${var.project_name}-frontend"
  }

  # --- ALB Origin (for backend API calls) ---
  origin {
    domain_name = var.alb_dns_name
    origin_id   = "ALB-${var.project_name}-backend"
    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "http-only" # Since our ALB is HTTP for now
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }

  # --- Default Behavior (serves the frontend from S3) ---
  default_cache_behavior {
    allowed_methods  = ["GET", "HEAD", "OPTIONS"]
    cached_methods   = ["GET", "HEAD", "OPTIONS"]
    target_origin_id = "S3-${var.project_name}-frontend"

    viewer_protocol_policy = "redirect-to-https"
    compress               = true
    
    forwarded_values {
      query_string = false
      cookies {
        forward = "none"
      }
    }

    min_ttl     = 0
    default_ttl = 3600
    max_ttl     = 86400
  }

  # --- API Behavior (forwards /api/* requests to the ALB) ---
  ordered_cache_behavior {
    path_pattern     = "/api/*" # Any request to /api/* will go to the ALB
    allowed_methods  = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
    cached_methods   = ["GET", "HEAD", "OPTIONS"]
    target_origin_id = "ALB-${var.project_name}-backend"

    viewer_protocol_policy = "redirect-to-https"
    compress               = true
    
    # Forward all headers, cookies, and query strings for API calls
    forwarded_values {
      query_string = true
      cookies {
        forward = "all"
      }
      headers = ["*"]
    }

    min_ttl     = 0
    default_ttl = 0
    max_ttl     = 0
  }

  # --- WAF and Certificate Configuration ---
  web_acl_id = aws_wafv2_web_acl.main.arn
  # aliases    = [var.domain_name]  # Commented out until DNS is configured
  viewer_certificate {
    cloudfront_default_certificate = true
    # acm_certificate_arn = var.acm_certificate_arn  # Uncomment after DNS validation
    # ssl_support_method  = "sni-only"
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }
}