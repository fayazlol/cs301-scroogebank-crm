output "bucket_regional_domain_names" {
  description = "A map of the regional domain names for each bucket."
  value       = { for k, v in aws_s3_bucket.main : k => v.bucket_regional_domain_name }
}

output "bucket_arns" {
  description = "A map of the ARNs for each bucket."
  value       = { for k, v in aws_s3_bucket.main : k => v.arn }
}

output "bucket_ids" {
  description = "A map of the bucket IDs for each bucket."
  value       = { for k, v in aws_s3_bucket.main : k => v.id }
}
