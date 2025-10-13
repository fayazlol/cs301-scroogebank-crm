# -----------------------------------------------------------------------------
# S3 BUCKET
# Creates the primary S3 bucket resource.
# -----------------------------------------------------------------------------
resource "aws_s3_bucket" "main" {
  bucket = var.bucket_name

  # lifecycle {
  #   prevent_destroy = true
  # }
}

# -----------------------------------------------------------------------------
# BUCKET VERSIONING
# Enables versioning to keep a history of state files for recovery.
# -----------------------------------------------------------------------------
resource "aws_s3_bucket_versioning" "main" {
  bucket = aws_s3_bucket.main.id
  versioning_configuration {
    status = "Enabled"
  }
}

# -----------------------------------------------------------------------------
# BUCKET ENCRYPTION
# Enforces server-side encryption for all objects stored in the bucket.
# -----------------------------------------------------------------------------
resource "aws_s3_bucket_server_side_encryption_configuration" "main" {
  bucket = aws_s3_bucket.main.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# -----------------------------------------------------------------------------
# PUBLIC ACCESS BLOCK
# Ensures the state bucket is always private and never exposed to the internet.
# -----------------------------------------------------------------------------
resource "aws_s3_bucket_public_access_block" "main" {
  bucket                  = aws_s3_bucket.main.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}