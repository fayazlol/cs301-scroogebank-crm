output "bucket_regional_domain_names" {
  description = "A map of the regional domain names for each bucket."
  value       = { for k, v in aws_s3_bucket.main : k => v.bucket_regional_domain_name }
}
