# -----------------------------------------------------------------------------
# S3 BUCKET
# Creates the primary S3 bucket resource.
# -----------------------------------------------------------------------------
resource "aws_s3_bucket" "main" {
  for_each = var.buckets
  bucket   = each.value.name

  lifecycle {
    prevent_destroy = true
  }

  tags = {
    Name        = each.value.name
    IsWebsite   = tostring(each.value.is_website)
  }
}

resource "aws_s3_bucket_website_configuration" "website" {
  for_each = { for k, v in var.buckets : k => v if v.is_website }
  bucket   = aws_s3_bucket.main[each.key].id

  index_document {
    suffix = "index.html"
  }
  error_document {
    key = "index.html" # Redirect all errors to the root for SPAs
  }
}

resource "aws_s3_bucket_policy" "website_policy" {
  for_each   = { for k, v in var.buckets : k => v if v.is_website }
  bucket     = aws_s3_bucket.main[each.key].id
  depends_on = [aws_s3_bucket_public_access_block.website]

  policy = jsonencode({
    Version = "2012-10-17",
    Statement = [{
      Sid       = "PublicReadGetObject",
      Effect    = "Allow",
      Principal = "*",
      Action    = "s3:GetObject",
      Resource  = "${aws_s3_bucket.main[each.key].arn}/*"
    }]
  })
}

resource "aws_s3_bucket_public_access_block" "website" {
  for_each                = { for k, v in var.buckets : k => v if v.is_website }
  bucket                  = aws_s3_bucket.main[each.key].id
  block_public_acls       = false
  block_public_policy     = false
  ignore_public_acls      = false
  restrict_public_buckets = false
}

resource "aws_s3_bucket_public_access_block" "private" {
  for_each                = { for k, v in var.buckets : k => v if !v.is_website }
  bucket                  = aws_s3_bucket.main[each.key].id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "main" {
  for_each = var.buckets
  bucket   = aws_s3_bucket.main[each.key].id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "main" {
  for_each = var.buckets
  bucket   = aws_s3_bucket.main[each.key].id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}