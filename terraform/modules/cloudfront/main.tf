# -----------------------------------------------------------------------------
# CLOUDFRONT FUNCTION FOR SPA ROUTING
# Appends /index.html to directory paths for proper SPA routing
# -----------------------------------------------------------------------------
resource "aws_cloudfront_function" "spa_rewrite" {
  name    = "${var.project_name}-spa-rewrite-${var.environment}"
  runtime = "cloudfront-js-1.0"
  comment = "Rewrite requests to support SPA routing"
  publish = true
  code    = <<-EOT
function handler(event) {
    var request = event.request;
    var uri = request.uri;
    

    if (uri.startsWith('/api') || uri.startsWith('/login') || uri.startsWith('/logout') || uri.startsWith('/authorize') || uri.startsWith('/oauth2')) {
        return request;
    }
    
    // If URI has a file extension, serve it as-is
    if (uri.includes('.')) {
        return request;
    }
    
    // For directory paths (ending with /), append index.html
    if (uri.endsWith('/')) {
        request.uri += 'index.html';
    } else {
        // For all other paths without extension, append .html
        request.uri += '.html';
    }
    
    return request;
}
EOT
}

# -----------------------------------------------------------------------------
# ORIGIN ACCESS CONTROL (OAC)
# Allows CloudFront to securely access private S3 bucket
# -----------------------------------------------------------------------------
resource "aws_cloudfront_origin_access_control" "s3_oac" {
  name                              = "${var.project_name}-s3-oac-${var.environment}"
  description                       = "OAC for S3 frontend bucket"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_cloudfront_distribution" "main" {
  enabled             = true
  is_ipv6_enabled     = true
  comment             = "${var.project_name} Distribution"
  default_root_object = "index.html"

  # --- S3 Origin (for the frontend website) ---
  origin {
    domain_name              = var.s3_bucket_regional_domain_name
    origin_id                = "S3-${var.project_name}-frontend"
    origin_access_control_id = aws_cloudfront_origin_access_control.s3_oac.id
  }

  # --- ALB Origin (for backend API calls) ---
  origin {
    domain_name = var.alb_dns_name
    origin_id   = "ALB-${var.project_name}-backend"
    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "https-only"  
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
    
    # Attach CloudFront Function for SPA routing
    function_association {
      event_type   = "viewer-request"
      function_arn = aws_cloudfront_function.spa_rewrite.arn
    }
    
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

  # --- Auth Behavior: /login* ---
  ordered_cache_behavior {
    path_pattern     = "login*"
    allowed_methods  = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
    cached_methods   = ["GET", "HEAD", "OPTIONS"]
    target_origin_id = "ALB-${var.project_name}-backend"

    viewer_protocol_policy = "redirect-to-https"
    compress               = true
    origin_request_policy_id = "33f36d7e-f396-46d9-90e0-52428a34d9dc"  # AllViewerAndCloudFrontHeaders-2022-06
    cache_policy_id          = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad"  # CachingDisabled

    min_ttl     = 0
    default_ttl = 0
    max_ttl     = 0
  }

  # --- Auth Behavior: /logout* ---
  ordered_cache_behavior {
    path_pattern     = "logout*"
    allowed_methods  = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
    cached_methods   = ["GET", "HEAD", "OPTIONS"]
    target_origin_id = "ALB-${var.project_name}-backend"

    viewer_protocol_policy = "redirect-to-https"
    compress               = true
    
    origin_request_policy_id = "33f36d7e-f396-46d9-90e0-52428a34d9dc"  # AllViewerAndCloudFrontHeaders-2022-06
    cache_policy_id          = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad"  # CachingDisabled

    min_ttl     = 0
    default_ttl = 0
    max_ttl     = 0
  }

  # --- Auth Behavior: /authorize* ---
  ordered_cache_behavior {
    path_pattern     = "authorize*"
    allowed_methods  = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
    cached_methods   = ["GET", "HEAD", "OPTIONS"]
    target_origin_id = "ALB-${var.project_name}-backend"

    viewer_protocol_policy = "redirect-to-https"
    compress               = true
    
    origin_request_policy_id = "33f36d7e-f396-46d9-90e0-52428a34d9dc"  # AllViewerAndCloudFrontHeaders-2022-06
    cache_policy_id          = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad"  # CachingDisabled

    min_ttl     = 0
    default_ttl = 0
    max_ttl     = 0
  }

  # --- Auth Behavior: /oauth2/* ---
  ordered_cache_behavior {
    path_pattern     = "oauth2/*"
    allowed_methods  = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
    cached_methods   = ["GET", "HEAD", "OPTIONS"]
    target_origin_id = "ALB-${var.project_name}-backend"

    viewer_protocol_policy = "redirect-to-https"
    compress               = true

    origin_request_policy_id = "33f36d7e-f396-46d9-90e0-52428a34d9dc"  # AllViewerAndCloudFrontHeaders-2022-06
    cache_policy_id          = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad"  # CachingDisabled

    min_ttl     = 0
    default_ttl = 0
    max_ttl     = 0
  }

  # --- Auth Behavior: /api/auth/status* ---
  ordered_cache_behavior {
    path_pattern     = "api/auth/status*"
    allowed_methods  = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
    cached_methods   = ["GET", "HEAD", "OPTIONS"]
    target_origin_id = "ALB-${var.project_name}-backend"

    viewer_protocol_policy = "redirect-to-https"
    compress               = true
    
    # Use managed origin request policy to forward all viewer headers and CloudFront headers
    origin_request_policy_id = "33f36d7e-f396-46d9-90e0-52428a34d9dc"  # AllViewerAndCloudFrontHeaders-2022-06
    cache_policy_id          = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad"  # CachingDisabled

    min_ttl     = 0
    default_ttl = 0
    max_ttl     = 0
  }

  # --- API Behavior (forwards /api/* requests to the ALB) ---
  ordered_cache_behavior {
    path_pattern     = "api/*" # Any request to /api/* will go to the ALB
    allowed_methods  = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
    cached_methods   = ["GET", "HEAD", "OPTIONS"]
    target_origin_id = "ALB-${var.project_name}-backend"

    viewer_protocol_policy = "redirect-to-https"
    compress               = true
    
    # Use managed origin request policy to forward all viewer headers and CloudFront headers
    origin_request_policy_id = "33f36d7e-f396-46d9-90e0-52428a34d9dc"  # AllViewerAndCloudFrontHeaders-2022-06
    cache_policy_id          = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad"  # CachingDisabled

    min_ttl     = 0
    default_ttl = 0
    max_ttl     = 0
  }

  # --- WAF and Certificate Configuration ---
  web_acl_id = aws_wafv2_web_acl.main.arn
  aliases    = [var.domain_name]
  
  viewer_certificate {
    acm_certificate_arn      = var.acm_certificate_arn
    ssl_support_method       = "sni-only"
    minimum_protocol_version = "TLSv1.2_2021"
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

}